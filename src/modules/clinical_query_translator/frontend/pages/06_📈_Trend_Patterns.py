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

st.title("📈 Trend Patterns")
st.caption("Real data from MongoDB Atlas · collection: `trend pattern`")

db = get_db()
if db is None:
    st.error("❌ Cannot connect to MongoDB Atlas.")
    st.stop()

# Real schema: pattern_id, pattern_name, calculation_method, threshold_value, time_window_days
trend_patterns = list(db["trend pattern"].find())

method_labels = {
    "Moving Average":  "📊 Moving Average",
    "Slope Analysis":  "📐 Slope Analysis",
    "Rate of Change":  "🔄 Rate of Change",
    "slope":           "📐 Slope",
    "moving_average":  "📊 Moving Average",
    "rate_of_change":  "🔄 Rate of Change",
}

hdr = st.columns([1.5,3,2.5,1.5,1.5])
for col, lbl in zip(hdr, ["Pattern ID","Pattern Name","Calculation Method","Threshold","Window (Days)"]):
    col.markdown(f"<b style='color:#94a3b8;font-size:13px'>{lbl}</b>", unsafe_allow_html=True)
st.divider()

for tp in trend_patterns:
    method = method_labels.get(tp.get("calculation_method",""), tp.get("calculation_method","–"))
    c1,c2,c3,c4,c5 = st.columns([1.5,3,2.5,1.5,1.5])
    c1.markdown(f"`{tp.get('pattern_id','–')}`")
    c2.write(tp.get("pattern_name","–"))
    c3.write(method)
    c4.write(str(tp.get("threshold_value","–")))
    c5.write(str(tp.get("time_window_days","–")))
    st.markdown("<hr style='border-color:#1e293b;margin:4px 0'>", unsafe_allow_html=True)

if not trend_patterns:
    st.info("No trend patterns found.")
