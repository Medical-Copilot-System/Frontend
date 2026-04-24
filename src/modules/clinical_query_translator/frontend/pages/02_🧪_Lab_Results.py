import streamlit as st
import sys, os, pandas as pd
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, MODULE_ROOT)
from db_connection import get_db

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.main{background:#020617;} section[data-testid="stSidebar"]{background:#0f172a;}
h1,h2,h3,h4{color:#f1f5f9;}
</style>""", unsafe_allow_html=True)

st.title("🧪 Lab Test Results")
st.caption("Real data from MongoDB Atlas · collection: `lab_test_result`")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# ── Load once into session_state (persists across reruns on same page) ──
if "lab_results_df" not in st.session_state:
    with st.spinner("Loading lab results from Atlas…"):
        docs = list(db["lab_test_result"].find({}, {"_id":0}))
        df = pd.DataFrame(docs)
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
            df["timestamp"] = df["timestamp"].dt.strftime("%Y-%m-%d")
        st.session_state["lab_results_df"] = df

df = st.session_state["lab_results_df"]

# ── Filters ──
all_codes = ["All"] + sorted(df["test_code"].dropna().unique().tolist()) if "test_code" in df.columns else ["All"]

c1, c2, c3 = st.columns(3)
with c1:
    search_pid = st.text_input("🔍 Patient ID", placeholder="e.g. P-001", key="lr_pid")
with c2:
    code_filter = st.selectbox("Test Code", all_codes, key="lr_code")
with c3:
    ab_filter = st.selectbox("Status", ["All","Abnormal","Normal"], key="lr_ab")

# ── Apply filters (all in-memory — instant) ──
filtered = df.copy()
if search_pid and "patient_id" in filtered.columns:
    filtered = filtered[filtered["patient_id"].str.contains(search_pid, case=False, na=False)]
if code_filter != "All" and "test_code" in filtered.columns:
    filtered = filtered[filtered["test_code"] == code_filter]
if ab_filter == "Abnormal" and "is_abnormal" in filtered.columns:
    filtered = filtered[filtered["is_abnormal"] == True]
elif ab_filter == "Normal" and "is_abnormal" in filtered.columns:
    filtered = filtered[filtered["is_abnormal"] != True]

if "timestamp" in filtered.columns:
    filtered = filtered.sort_values("timestamp", ascending=False)

st.markdown(f"Showing **{len(filtered)}** of **{len(df)}** records")

# ── Display as dataframe (handles thousands of rows natively) ──
display_cols = [c for c in ["patient_id","test_code","value","unit","timestamp","is_abnormal"] if c in filtered.columns]
st.dataframe(
    filtered[display_cols].rename(columns={
        "patient_id":"Patient ID", "test_code":"Test", "value":"Value",
        "unit":"Unit", "timestamp":"Date", "is_abnormal":"Abnormal"
    }),
    use_container_width=True,
    height=500,
)

if st.button("🔄 Refresh data from Atlas"):
    del st.session_state["lab_results_df"]
    st.rerun()
