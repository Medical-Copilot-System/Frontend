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

st.title("👤 Patients")
st.caption("Derived from `lab_test_result` and `abnormal_pattern` collections")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# ── Load once per session ──
if "patients_data" not in st.session_state:
    with st.spinner("Loading patient data from Atlas…"):
        lab  = list(db["lab_test_result"].find({}, {"_id":0}))
        abns = list(db["abnormal_pattern"].find({}, {"_id":0}))
        st.session_state["patients_data"] = (lab, abns)

lab_results, abnormal_patterns = st.session_state["patients_data"]

# Group by patient
patient_data = {}
for r in lab_results:
    pid = r.get("patient_id","–")
    patient_data.setdefault(pid, {"count":0, "last_code":"–", "last_val":"–", "alerts":0, "critical":False})
    patient_data[pid]["count"] += 1
    patient_data[pid]["last_code"] = r.get("test_code","–")
    patient_data[pid]["last_val"]  = r.get("value","–")
for a in abnormal_patterns:
    pid = a.get("patient_id","–")
    if pid in patient_data:
        patient_data[pid]["alerts"] += 1
        if a.get("severity") == "Critical":
            patient_data[pid]["critical"] = True

# Build display DataFrame
rows = []
for pid, d in patient_data.items():
    rows.append({
        "Patient ID":   pid,
        "Last Test":    d["last_code"],
        "Last Value":   d["last_val"],
        "Total Tests":  d["count"],
        "Alerts":       d["alerts"],
        "Has Critical": "⚠️ Yes" if d["critical"] else "–",
    })
df = pd.DataFrame(rows).sort_values("Patient ID")

# ── Filters ──
c1, c2 = st.columns([2,1])
with c1:
    search = st.text_input("🔍 Search by Patient ID", placeholder="e.g. P-001 or 01", key="pat_search")
with c2:
    alerts_only = st.checkbox("⚠️ Only patients with alerts", key="pat_alerts")

# Apply filters (in-memory — instant)
filtered = df.copy()
if search:
    filtered = filtered[filtered["Patient ID"].str.contains(search, case=False, na=False)]
if alerts_only:
    filtered = filtered[filtered["Alerts"] > 0]

st.markdown(f"Showing **{len(filtered)}** of **{len(df)}** patients")

st.dataframe(filtered, use_container_width=True, height=520)

if st.button("🔄 Refresh data from Atlas"):
    del st.session_state["patients_data"]
    st.rerun()
