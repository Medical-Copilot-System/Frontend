import streamlit as st
import sys, os
MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, MODULE_ROOT)
from db_connection import get_db
import pandas as pd
import plotly.express as px

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.main{background:#020617;}
section[data-testid="stSidebar"]{background:#0f172a;color:#e2e8f0;}
.kcard{background:#1e293b;padding:22px 20px;border-radius:14px;border:1px solid #334155;
       box-shadow:0 4px 12px rgba(0,0,0,.4);color:#e2e8f0;transition:.3s;margin-bottom:6px;}
.kcard:hover{transform:translateY(-3px);box-shadow:0 8px 25px rgba(0,0,0,.6);}
.kmetric{font-size:32px;font-weight:700;color:#f8fafc;}
.klabel{font-size:12px;color:#94a3b8;margin-top:4px;}
h1,h2,h3,h4{color:#f1f5f9;}
</style>""", unsafe_allow_html=True)

st.title("🏥 Clinical Dashboard")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas. Check your credentials.")
    st.stop()

# ── Fetch from real Atlas collections ──
lab_results     = list(db["lab_test_result"].find())
abnormal        = list(db["abnormal_pattern"].find())
cohorts         = list(db["patient_cohort"].find())
trend_patterns  = list(db["trend pattern"].find())
lab_queries     = list(db["lab_queries"].find())

# Unique patients from lab results
patient_ids = list({r.get("patient_id") for r in lab_results if r.get("patient_id")})

# ── Overview cards ──
st.markdown("### 📊 Overview")

def kcard(col, label, value, colour="#38bdf8"):
    col.markdown(f"""
    <div class="kcard">
        <div class="kmetric" style="color:{colour}">{value}</div>
        <div class="klabel">{label}</div>
    </div>""", unsafe_allow_html=True)

c1,c2,c3,c4,c5 = st.columns(5)
kcard(c1, "Unique Patients",    len(patient_ids),    "#38bdf8")
kcard(c2, "Lab Results",        len(lab_results),    "#a78bfa")
kcard(c3, "Abnormal Cases",     len(abnormal),       "#fb923c")
kcard(c4, "Patient Cohorts",    len(cohorts),        "#34d399")
kcard(c5, "Trend Patterns",     len(trend_patterns), "#f472b6")

# ── Critical alert banner ──
critical = [a for a in abnormal if a.get("severity") == "Critical"]
high     = [a for a in abnormal if a.get("severity") == "High"]
if critical or high:
    st.markdown(f"""
    <div style="background:#7f1d1d;color:#fecaca;padding:15px 20px;border-radius:10px;
                margin:12px 0;font-weight:600;">
        🚨 {len(critical)} Critical &nbsp;|&nbsp; ⚠️ {len(high)} High severity alerts detected
    </div>""", unsafe_allow_html=True)
else:
    st.success("✅ No critical alerts at this time.")

st.divider()

# ── Charts ──
CHART_STYLE = dict(plot_bgcolor="#0f172a", paper_bgcolor="#0f172a", font_color="#e2e8f0")
colA, colB = st.columns(2)

with colA:
    st.markdown("#### 🧪 Lab Tests by Type")
    if lab_results:
        df = pd.DataFrame(lab_results)
        if "test_name" in df.columns:
            counts = df["test_name"].value_counts().reset_index()
            counts.columns = ["Test","Count"]
            fig = px.bar(counts, x="Test", y="Count",
                         color="Test", color_discrete_sequence=px.colors.qualitative.Bold)
            fig.update_layout(**CHART_STYLE)
            st.plotly_chart(fig, use_container_width=True)

with colB:
    st.markdown("#### 🚨 Severity Distribution")
    if abnormal:
        df_ab = pd.DataFrame(abnormal)
        if "severity" in df_ab.columns:
            sev = df_ab["severity"].value_counts().reset_index()
            sev.columns = ["Severity","Count"]
            colour_map = {"Critical":"#ef4444","High":"#f97316","Medium":"#eab308","Low":"#22c55e"}
            fig2 = px.pie(sev, names="Severity", values="Count",
                          color="Severity", color_discrete_map=colour_map)
            fig2.update_layout(**CHART_STYLE)
            st.plotly_chart(fig2, use_container_width=True)

# ── Recent abnormal records ──
st.markdown("#### 📋 Recent Abnormal Detections")
sev_colour = {"Critical":"#ef4444","High":"#f97316","Medium":"#eab308","Low":"#22c55e"}
sev_order  = {"Critical":0,"High":1,"Medium":2,"Low":3}
sorted_ab  = sorted(abnormal, key=lambda x: sev_order.get(x.get("severity"), 99))

# Build result lookup from lab_test_result by patient for display
result_by_patient = {}
for r in lab_results:
    pid = r.get("patient_id")
    if pid:
        result_by_patient.setdefault(pid, []).append(r)

for a in sorted_ab[:6]:
    pid    = a.get("patient_id","–")
    sev    = a.get("severity","?")
    col    = sev_colour.get(sev, "#94a3b8")
    # Get most recent test name for this patient
    tests  = result_by_patient.get(pid, [])
    test_n = tests[-1].get("test_name","–") if tests else "–"
    val    = a.get("observed_value","–")
    det    = a.get("detected_at","")
    if hasattr(det, "strftime"): det = det.strftime("%Y-%m-%d %H:%M")
    st.markdown(f"""
    <div class="kcard" style="margin:6px 0;">
        <b>Patient {pid}</b>
        &nbsp;·&nbsp; {test_n}
        &nbsp;·&nbsp; Value: <b>{val}</b>
        &nbsp;&nbsp;<span style="color:{col};font-weight:700">{sev}</span>
        <span style="float:right;color:#64748b;font-size:12px">{det}</span>
    </div>""", unsafe_allow_html=True)
