import os
import datetime as dt
import streamlit as st

from dotenv import load_dotenv
from pymongo.errors import PyMongoError

from db.mongo_client import get_mongo_collection


def load_db_config():
    """
    Load database configuration from environment variables.
    This keeps credentials outside the codebase.
    """
    load_dotenv()
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "module33_db"),
    }


def render_home_tab():
    st.info(
        "This module stores longitudinal disease progression cases, "
        "tracks stage transitions, and records complications over time."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Input Entities")
        st.success("DiseaseProgression (patient, disease, model, dates)")
        st.success("Stage (stage name, severity, staging system)")
        st.success("Complication (name, date, severity)")
        st.success("NaturalHistory (expected stage, risk, duration)")

    with col2:
        st.markdown("### Output Entities")
        st.success("ProgressionStates (longitudinal stage transitions)")
        st.success("ProgressionMetrics (rate, total duration)")
        st.success("Summary Views (vw_disease_progression_summary)")
        st.success("Prediction Function (fn_predict_next_stage)")


def render_er_tab():
    st.markdown("### ER Diagram – Disease Progression Case Repository")
    er_path = "ER_Diagram.jpeg"
    if os.path.exists(er_path):
        st.image(er_path, caption="Module 33 ER Diagram", use_container_width=True)
    else:
        st.warning("ER diagram image not found in the project root. Ensure 'ER_Diagram.jpeg' is present.")


def render_tables_tab():
    st.markdown("### Core Tables")
    st.table(
        {
            "Table Name": [
                "stages",
                "natural_history",
                "disease_progression",
                "progression_states",
                "complications",
                "progression_metrics",
            ],
            "Purpose": [
                "Master list of disease stages and severity",
                "Natural history templates for diseases",
                "Top-level progression record per patient and disease",
                "Timeline of stage transitions for each progression",
                "Complications occurring during progression",
                "Derived metrics such as progression rate and duration",
            ],
        }
    )


def render_sql_tab():
    st.markdown("### Key SQL – Schema & Analytics")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir)
    sql_dir = os.path.join(project_root, "sql")

    for filename, title in [
        ("module33_schema.sql", "Schema (DDL)"),
        ("module33_sample_data.sql", "Sample Data (DML)"),
        ("module33_queries.sql", "Analytical Queries"),
        ("module33_triggers_procedures.sql", "Triggers, Procedures & Views"),
    ]:
        path = os.path.join(sql_dir, filename)
        st.markdown(f"#### {title}")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                st.code(f.read(), language="sql")
        else:
            st.warning(f"File not found: {filename}")


def render_triggers_tab():
    st.markdown("### Progression Metrics & Prediction Logic")
    st.markdown(
        "- **Trigger `after_progression_state_change`**: "
        "recalculates progression rate and total duration whenever a new stage transition is stored.\n"
        "- **View `vw_disease_progression_summary`**: "
        "summarizes risk level, duration vs expected natural history, and complication counts.\n"
        "- **Function `fn_predict_next_stage`**: "
        "returns current, expected, and next likely stage for a progression."
    )
    st.info(
        "To experiment, run the SQL scripts in `sql/` on your PostgreSQL database, "
        "insert sample data, and query the view/function using your preferred SQL client."
    )


def render_output_tab():
    st.markdown("### Example Output – Progression Summary (Mock Data)")

    st.json(
        {
            "progression_id": 1,
            "patient_id": 1001,
            "disease_id": 101,
            "current_stage": "Localized progression",
            "risk_level": "Medium",
            "expected_duration_days": 365,
            "actual_duration_days": 420,
            "duration_delta_days": 55,
            "progression_rate": 1.50,
            "complication_count": 1,
        }
    )

    st.divider()
    st.markdown("### MongoDB Atlas – Case Notes / Events (Semi-structured)")
    st.caption(
        "This part demonstrates MongoDB usage for flexible, semi-structured clinical notes/events "
        "linked to a progression_id (kept separate from the normalized SQL schema)."
    )

    try:
        col = get_mongo_collection("module33_case_events")
        # Quick connectivity check
        _ = col.database.client.admin.command("ping")
        st.success("MongoDB Atlas connected.")
    except Exception as e:
        st.warning(
            "MongoDB is not connected yet. Add your Atlas connection string to `.env` as `MONGO_URI`, "
            "then restart Streamlit."
        )
        st.code(str(e))
        return

    with st.form("mongo_add_event"):
        st.markdown("#### Add a case event")
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            progression_id = st.number_input("progression_id", min_value=1, value=1, step=1)
        with c2:
            patient_id = st.number_input("patient_id", min_value=1, value=1001, step=1)
        with c3:
            event_type = st.selectbox(
                "event_type",
                ["note", "stage_transition", "complication", "followup", "other"],
                index=0,
            )

        message = st.text_area("message", placeholder="Write a short clinical note/event message...")
        tags_csv = st.text_input("tags (comma-separated)", placeholder="milestone, followup_required")

        submitted = st.form_submit_button("Save to MongoDB")
        if submitted:
            doc = {
                "progression_id": int(progression_id),
                "patient_id": int(patient_id),
                "event_type": event_type,
                "message": message.strip(),
                "tags": [t.strip() for t in tags_csv.split(",") if t.strip()],
                "ts": dt.datetime.utcnow(),
            }
            try:
                col.insert_one(doc)
                st.success("Saved event to MongoDB.")
            except PyMongoError as pe:
                st.error(f"MongoDB insert failed: {pe}")

    st.markdown("#### Recent events")
    try:
        recent = list(col.find({}, {"_id": 0}).sort("ts", -1).limit(25))
        if not recent:
            st.info("No events found yet. Add one above.")
        else:
            st.dataframe(recent, use_container_width=True)
    except PyMongoError as pe:
        st.error(f"MongoDB query failed: {pe}")


def render_module33(tab: str):
    if tab == "🏠 Home" or tab == "Home":
        render_home_tab()
    elif tab in ("🔗 ER Diagram", "ER Diagram"):
        render_er_tab()
    elif tab in ("📋 Tables", "Tables"):
        render_tables_tab()
    elif tab in ("🔍 SQL Query", "SQL Query"):
        render_sql_tab()
    elif tab in ("⚡ Triggers", "Triggers"):
        render_triggers_tab()
    elif tab in ("📊 Output", "Output"):
        render_output_tab()

