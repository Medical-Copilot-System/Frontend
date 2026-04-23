import streamlit as st

# This is the main entry point for the Clinical Query Translator multi-page app.
# Run with: streamlit run app.py
# All pages are in the pages/ subfolder and appear automatically in the Streamlit sidebar.

st.set_page_config(
    page_title="Clinical Query Translator",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html,body,[class*="css"]{font-family:'Inter',sans-serif;}
.main{background:#020617;}
section[data-testid="stSidebar"]{background:#0f172a;color:#e2e8f0;}
h1,h2,h3,h4{color:#f1f5f9;}
</style>""", unsafe_allow_html=True)

st.title("🧪 Clinical Query Translator")
st.markdown("""
Welcome to the **Clinical Query Translator Dashboard**.

Use the sidebar to navigate between modules:

| Page | Description |
|------|-------------|
| 🏠 Clinical Dashboard | Overview cards, charts, critical alert banner |
| 👤 Patients | Patient records with search and alert indicators |
| 🧪 Lab Results | Lab test results with normal/abnormal status |
| 🚨 Abnormal Patterns | Severity-sorted abnormal detection records |
| 👥 Patient Cohorts | Auto-generated patient groupings |
| 🧠 Query Translator | Natural language → MongoDB query engine |
| 📈 Trend Patterns | Trend analysis configurations |
| 🧩 MongoDB Showcase | Triggers, stored procedures, and views |
""")
