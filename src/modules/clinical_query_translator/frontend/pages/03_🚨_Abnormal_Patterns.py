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
.sev-card{border-radius:12px;padding:16px 20px;text-align:center;font-weight:700;font-size:20px;}
</style>""", unsafe_allow_html=True)

st.title("🚨 Abnormal Patterns")
st.caption("Detected abnormal lab value patterns · collection: `abnormal_pattern`")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# ── Load once per session ──
if "abnormal_df" not in st.session_state:
    with st.spinner("Loading abnormal patterns from Atlas…"):
        docs = list(db["abnormal_pattern"].find({}, {"_id":0}))
        df = pd.DataFrame(docs)
        if "detected_at" in df.columns:
            df["detected_at"] = pd.to_datetime(df["detected_at"], utc=True, errors="coerce")
            df["detected_at"] = df["detected_at"].dt.strftime("%Y-%m-%d %H:%M")
        st.session_state["abnormal_df"] = df

df = st.session_state["abnormal_df"]

# ── Severity Summary (always full count) ──
st.markdown("### Severity Summary")
sev_colours = {"Critical":("#7f1d1d","#fecaca"),"High":("#7c2d12","#fed7aa"),
               "Medium":("#713f12","#fef08a"),"Low":("#14532d","#bbf7d0")}
cols = st.columns(4)
for i, sev in enumerate(["Critical","High","Medium","Low"]):
    count = int((df["severity"] == sev).sum()) if "severity" in df.columns else 0
    bg, fg = sev_colours[sev]
    cols[i].markdown(f"""
    <div class="sev-card" style="background:{bg};color:{fg}">
        {count}<br><span style="font-size:13px">{sev}</span>
    </div>""", unsafe_allow_html=True)

st.divider()

# ── Filters ──
severities = sorted(df["severity"].dropna().unique().tolist()) if "severity" in df.columns else []
test_codes = sorted(df["test_code"].dropna().unique().tolist()) if "test_code" in df.columns else []

c1, c2, c3 = st.columns(3)
with c1:
    search_pid  = st.text_input("🔍 Filter by Patient ID", placeholder="e.g. P-001", key="ap_pid")
with c2:
    sev_filter  = st.selectbox("Severity", ["All"] + severities, key="ap_sev")
with c3:
    code_filter = st.selectbox("Test Code", ["All"] + test_codes, key="ap_code")

# ── Apply filters (all in-memory — instant) ──
filtered = df.copy()
if search_pid and "patient_id" in filtered.columns:
    filtered = filtered[filtered["patient_id"].str.contains(search_pid, case=False, na=False)]
if sev_filter != "All" and "severity" in filtered.columns:
    filtered = filtered[filtered["severity"] == sev_filter]
if code_filter != "All" and "test_code" in filtered.columns:
    filtered = filtered[filtered["test_code"] == code_filter]

# Sort by severity
sev_order = {"Critical":0,"High":1,"Medium":2,"Low":3}
if "severity" in filtered.columns:
    filtered = filtered.copy()
    filtered["_sev_rank"] = filtered["severity"].map(sev_order).fillna(99)
    filtered = filtered.sort_values("_sev_rank").drop(columns=["_sev_rank"])

st.markdown(f"Showing **{len(filtered)}** of **{len(df)}** records")

# ── Display as dataframe ──
display_cols = [c for c in ["detection_id","patient_id","test_code","observed_value","severity","detected_at"] if c in filtered.columns]
st.dataframe(
    filtered[display_cols].rename(columns={
        "detection_id":"ID","patient_id":"Patient","test_code":"Test",
        "observed_value":"Value","severity":"Severity","detected_at":"Detected At"
    }),
    use_container_width=True,
    height=500,
)

if st.button("🔄 Refresh data from Atlas"):
    del st.session_state["abnormal_df"]
    st.rerun()
