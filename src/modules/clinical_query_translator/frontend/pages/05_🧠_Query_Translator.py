import streamlit as st
import sys, os, time, json, pandas as pd
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKEND     = os.path.join(MODULE_ROOT, "backend")
sys.path.insert(0, MODULE_ROOT)
sys.path.insert(0, BACKEND)
from db_connection import get_db
try:
    from query_parser import QueryParser
    from mongo_query_generator import MongoQueryGenerator
    ADVANCED_ENGINE = True
except Exception:
    ADVANCED_ENGINE = False

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.main{background:#020617;} section[data-testid="stSidebar"]{background:#0f172a;}
h1,h2,h3,h4{color:#f1f5f9;}
.stButton>button{background:#0f766e;color:#fff;border-radius:8px;border:none;}
</style>""", unsafe_allow_html=True)

st.title("🧠 Clinical Query Translator")
st.caption("Build and execute MongoDB queries against your Atlas `lab_test_result` collection")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# ── Load test codes and queries once per session ──
if "qt_meta" not in st.session_state:
    with st.spinner("Loading metadata…"):
        lab  = list(db["lab_test_result"].find({}, {"_id":0,"test_code":1}))
        hist = list(db["lab_queries"].find({}, {"_id":0}).sort("created_at",-1).limit(30))
        codes = sorted({r.get("test_code","") for r in lab if r.get("test_code")})
        st.session_state["qt_meta"] = {"codes": codes, "history": hist}

meta = st.session_state["qt_meta"]
all_test_codes = meta["codes"]
lab_queries    = meta["history"]

tab_simple, tab_advanced, tab_history = st.tabs(["💬 Query Builder", "⚙️ Advanced Pipeline", "📜 Query History"])

# ── TAB 1 ──────────────────────────────────────────────────────────
with tab_simple:
    st.markdown("Select a test code and threshold, then execute against Atlas:")

    cb1, cb2, cb3 = st.columns(3)
    with cb1:
        selected_code = st.selectbox("Test Code", all_test_codes or ["GLU","HBA1C","CREATININE","WBC","HGB","PLT"], key="qt_code")
    with cb2:
        operator = st.selectbox("Operator", [">","<",">=","<="], key="qt_op")
    with cb3:
        threshold = st.number_input("Threshold Value", value=140, key="qt_thresh")

    if st.button("🔍 Execute Query", type="primary", key="qt_run"):
        op_map = {">":"$gt","<":"$lt",">=":"$gte","<=":"$lte"}
        query  = {"test_code": selected_code, "value": {op_map[operator]: threshold}}

        start   = time.time()
        results = list(db["lab_test_result"].find(query, {"_id":0}))
        ms      = int((time.time()-start)*1000)

        st.success(f"✅ Found **{len(results)}** records in {ms} ms")
        st.code(f'db.lab_test_result.find({json.dumps(query, indent=2)})', language="javascript")

        if results:
            df_r = pd.DataFrame(results)
            if "timestamp" in df_r.columns:
                df_r["timestamp"] = pd.to_datetime(df_r["timestamp"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d")
            show_cols = [c for c in ["patient_id","test_code","value","unit","timestamp","is_abnormal"] if c in df_r.columns]
            st.dataframe(df_r[show_cols], use_container_width=True, height=350)

    # Summary by test code
    st.divider()
    st.markdown("**📋 Available Test Codes in your database:**")
    if all_test_codes:
        st.write(" · ".join([f"`{c}`" for c in all_test_codes]))

# ── TAB 2 ──────────────────────────────────────────────────────────
with tab_advanced:
    if not ADVANCED_ENGINE:
        st.warning("Advanced engine unavailable — backend modules not found.")
    else:
        st.info("Builds MongoDB aggregation pipelines using the backend query engine.")
        query_type = st.selectbox("Query Type", ["value","trend","pattern","combination"], key="adv_type")
        adv_code   = st.selectbox("Test Code", all_test_codes or ["GLU"], key="adv_code")
        conditions = []
        if query_type == "value":
            op  = st.selectbox("Op", [">","<",">=","<="], key="adv_op")
            val = st.number_input("Value", value=140, key="adv_val")
            conditions.append({"type":"value","test_code":adv_code,"operator":op,"value":val})
        elif query_type == "trend":
            tt  = st.selectbox("Trend", ["continuous_increase","rate_of_change","moving_average"], key="adv_trend")
            win = st.number_input("Window", min_value=1, value=3, key="adv_win")
            conditions.append({"type":"trend","test_code":adv_code,"trend_type":tt,"window":win})
        elif query_type == "pattern":
            pt = st.selectbox("Pattern", ["critical_spike","continuous_increase","continuous_decrease"], key="adv_pat")
            conditions.append({"type":"pattern","test_code":adv_code,"pattern_type":pt})
        elif query_type == "combination":
            st.caption("Pre-defined: HBA1C > 6.5 AND GLU continuous_increase over 3 tests")
            conditions = [
                {"type":"value","test_code":"HBA1C","operator":">","value":6.5},
                {"type":"trend","test_code":"GLU","trend_type":"continuous_increase","window":3},
            ]
        if st.button("▶️ Execute Pipeline", type="primary", key="adv_run"):
            with st.spinner("Running pipeline…"):
                try:
                    start    = time.time()
                    ast      = QueryParser.parse({"query_type": query_type, "conditions": conditions})
                    pipeline = MongoQueryGenerator.generate_pipeline(ast)
                    results  = list(db["lab_test_result"].aggregate(pipeline))
                    ms       = int((time.time()-start)*1000)
                    st.success(f"✅ {len(results)} records in {ms} ms")
                    st.json(pipeline)
                    if results:
                        st.dataframe(pd.DataFrame(results).drop(columns=["_id"], errors="ignore"), use_container_width=True)
                except Exception as e:
                    st.error(f"Error: {e}")

# ── TAB 3 ──────────────────────────────────────────────────────────
with tab_history:
    st.markdown("Recent queries from `lab_queries` collection:")
    if lab_queries:
        for q in lab_queries:
            ts = q.get("created_at","–")
            if hasattr(ts,"strftime"): ts = ts.strftime("%Y-%m-%d %H:%M")
            with st.expander(f"🕐 {ts} · {q.get('result_count',0)} results · {q.get('execution_time_ms',0)} ms"):
                st.json(q.get("raw_query",{}))
    else:
        st.info("No query history found.")

    if st.button("🔄 Refresh history"):
        del st.session_state["qt_meta"]
        st.rerun()
