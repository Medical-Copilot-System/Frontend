import streamlit as st
import sys, os
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, MODULE_ROOT)
from db_connection import get_db

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.main{background:#020617;} section[data-testid="stSidebar"]{background:#0f172a;}
h1,h2,h3,h4{color:#f1f5f9;}
</style>""", unsafe_allow_html=True)

st.title("👥 Patient Cohorts")
st.caption("Real data from MongoDB Atlas · collection: `patient_cohort`")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# Real schema: cohort_name, criteria_hash, patient_ids, generated_at, expires_at
cohorts = list(db["patient_cohort"].find())

if not cohorts:
    st.info("No cohorts found.")
    st.stop()

for c in cohorts:
    patient_ids = c.get("patient_ids",[])
    gen  = c.get("generated_at","–")
    exp  = c.get("expires_at","–")
    if hasattr(gen,"strftime"): gen = gen.strftime("%Y-%m-%d %H:%M")
    if hasattr(exp,"strftime"): exp = exp.strftime("%Y-%m-%d %H:%M")

    col1, col2 = st.columns([4,1])
    with col1:
        st.markdown(f"## 🗂 {c.get('cohort_name','–')}")
    with col2:
        st.markdown(f"""
        <div style="background:#134e4a;color:#5eead4;padding:8px 14px;border-radius:8px;
                    text-align:center;font-weight:700;margin-top:8px;">
            {len(patient_ids)} patients
        </div>""", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Criteria Hash:** `{c.get('criteria_hash','–')}`")
    c2.markdown(f"**Generated:** `{gen}`")
    c3.markdown(f"**Expires:** `{exp}`")

    st.markdown("**Patients in cohort:**")
    if patient_ids:
        pcols = st.columns(min(len(patient_ids),4))
        for idx, pid in enumerate(patient_ids):
            pcols[idx % 4].markdown(f"""
            <div style="background:#0f172a;border:1px solid #334155;border-radius:8px;
                        padding:8px 12px;margin:4px 0;color:#e2e8f0;text-align:center;">
                <b>{pid}</b>
            </div>""", unsafe_allow_html=True)
    else:
        st.info("No patients assigned.")
    st.divider()
