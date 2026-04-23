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
.sc{background:#1e293b;padding:20px;border-radius:12px;border:1px solid #334155;margin-bottom:16px;color:#e2e8f0;}
</style>""", unsafe_allow_html=True)

st.title("🧩 SQL / MongoDB Showcase")
st.caption("Triggers, stored procedures, and views — Module C14")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

tab1, tab2, tab3 = st.tabs(["⚡ Triggers", "🗄️ Stored Procedures", "👁️ Views"])

TRIGGER_DOCS = [
    {
        "name": "detect_abnormal_pattern",
        "description": "Fires after a lab result is inserted. Checks if the new value exceeds the defined threshold and inserts a record into abnormal_pattern if so.",
        "sql": "-- MongoDB trigger equivalent (Python application logic)\nif new_result['value'] > threshold:\n    db.abnormal_pattern.insert_one({\n        'detection_id': generate_id(),\n        'patient_id': new_result['patient_id'],\n        'pattern_id': matched_pattern['pattern_id'],\n        'severity': classify_severity(new_result['value']),\n        'observed_value': new_result['value'],\n        'detected_at': datetime.utcnow()\n    })"
    },
    {
        "name": "trg_update_cohort",
        "description": "Fires when an abnormal pattern is inserted. Adds the patient to the appropriate patient_cohort based on the criteria hash.",
        "sql": "-- MongoDB trigger equivalent (Python application logic)\nfor cohort in db.patient_cohort.find({'criteria_hash': matched_hash}):\n    if patient_id not in cohort.get('patient_ids', []):\n        db.patient_cohort.update_one(\n            {'criteria_hash': matched_hash},\n            {'$addToSet': {'patient_ids': patient_id}}\n        )"
    }
]

PROCEDURE_DOCS = [
    {
        "name": "get_high_risk_patients",
        "description": "Returns all patients who have Critical or High severity abnormal patterns, joined with their latest lab test results.",
        "sql": "-- MongoDB Aggregation Pipeline\ndb.abnormal_pattern.aggregate([\n  { '$match': { 'severity': { '$in': ['Critical', 'High'] } } },\n  { '$lookup': {\n      'from': 'lab_test_result',\n      'localField': 'patient_id',\n      'foreignField': 'patient_id',\n      'as': 'lab_data'\n  }},\n  { '$project': {\n      'patient_id': 1,\n      'severity': 1,\n      'observed_value': 1,\n      'detected_at': 1,\n      'latest_test': { '$last': '$lab_data' }\n  }}\n])"
    }
]

VIEW_DOCS = [
    {
        "name": "abnormal_patients_view",
        "description": "A read-only aggregated view joining abnormal_pattern and lab_test_result collections, showing combined patient risk information.",
        "sql": "-- MongoDB View Definition\ndb.createView(\n  'abnormal_patients_view',\n  'abnormal_pattern',\n  [\n    { '$lookup': {\n        'from': 'lab_test_result',\n        'localField': 'patient_id',\n        'foreignField': 'patient_id',\n        'as': 'result_info'\n    }},\n    { '$unwind': {\n        'path': '$result_info',\n        'preserveNullAndEmptyArrays': true\n    }},\n    { '$project': {\n        'patient_id': 1,\n        'test_name': '$result_info.test_name',\n        'value': '$result_info.value',\n        'unit': '$result_info.unit',\n        'severity': 1,\n        'observed_value': 1,\n        'detected_at': 1\n    }}\n  ]\n)"
    }
]

with tab1:
    for t in TRIGGER_DOCS:
        st.markdown(f"""
        <div class="sc">
            <h3 style="color:#38bdf8;margin:0 0 6px">⚡ {t['name']}</h3>
            <p style="color:#94a3b8;margin:0 0 12px">{t['description']}</p>
        </div>""", unsafe_allow_html=True)
        st.code(t["sql"], language="python")

with tab2:
    for p in PROCEDURE_DOCS:
        st.markdown(f"""
        <div class="sc">
            <h3 style="color:#a78bfa;margin:0 0 6px">🗄️ {p['name']}</h3>
            <p style="color:#94a3b8;margin:0 0 12px">{p['description']}</p>
        </div>""", unsafe_allow_html=True)
        st.code(p["sql"], language="javascript")

with tab3:
    for v in VIEW_DOCS:
        st.markdown(f"""
        <div class="sc">
            <h3 style="color:#34d399;margin:0 0 6px">👁️ {v['name']}</h3>
            <p style="color:#94a3b8;margin:0 0 12px">{v['description']}</p>
        </div>""", unsafe_allow_html=True)
        st.code(v["sql"], language="javascript")
