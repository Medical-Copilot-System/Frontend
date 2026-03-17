import os
import datetime as dt
import streamlit as st

from dotenv import load_dotenv
from pymongo.errors import PyMongoError

from db.mongo_client import get_mongo_collection
from db.postgres_client import pg_execute, pg_query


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


def _render_db_status():
    cfg = load_db_config()
    st.caption(
        f"PostgreSQL: `{cfg['user']}@{cfg['host']}:{cfg['port']}/{cfg['database']}` "
        f"(set in `.env` via `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`)."
    )
    try:
        _ = pg_query("SELECT 1 AS ok;")
        st.success("PostgreSQL connected.")
        return True
    except Exception as e:
        st.error("PostgreSQL connection failed.")
        st.code(str(e))
        return False


def _read_sql_file(filename: str) -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir)
    sql_dir = os.path.join(project_root, "sql")
    path = os.path.join(sql_dir, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _run_sql_script(script: str):
    """
    Run a SQL script that may contain multiple statements, including PL/pgSQL
    function bodies (which contain semicolons). PostgreSQL can parse a full
    script in a single execute call.
    """
    pg_execute(script)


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

    for filename, title in [
        ("module33_schema.sql", "Schema (DDL)"),
        ("module33_sample_data.sql", "Sample Data (DML)"),
        ("module33_queries.sql", "Analytical Queries"),
        ("module33_triggers_procedures.sql", "Triggers, Procedures & Views"),
    ]:
        st.markdown(f"#### {title}")
        try:
            st.code(_read_sql_file(filename), language="sql")
        except FileNotFoundError:
            st.warning(f"File not found: {filename}")

    st.divider()
    st.markdown("### One-click DB setup (PostgreSQL)")
    ok = _render_db_status()
    if not ok:
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Run schema (DDL)", use_container_width=True):
            _run_sql_script(_read_sql_file("module33_schema.sql"))
            st.success("Schema executed.")
    with c2:
        if st.button("Run triggers/views/functions", use_container_width=True):
            _run_sql_script(_read_sql_file("module33_triggers_procedures.sql"))
            st.success("Triggers/procedures/views executed.")
    with c3:
        if st.button("Load sample data (100+)", use_container_width=True):
            _run_sql_script(_read_sql_file("module33_sample_data.sql"))
            st.success("Sample data loaded.")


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
        "Triggers keep metrics and current stage updated automatically; "
        "the summary view and prediction function can be queried from this app in the Output tab."
    )


def render_output_tab():
    st.markdown("### Output – Live from PostgreSQL")
    ok = _render_db_status()
    if not ok:
        return

    st.markdown("#### Summary view (`vw_disease_progression_summary`)")
    try:
        rows = pg_query(
            """
            SELECT *
            FROM vw_disease_progression_summary
            ORDER BY progression_id
            LIMIT 50;
            """
        )
        st.dataframe(rows, use_container_width=True)
    except Exception as e:
        st.warning("Summary view not available yet. Run schema + triggers/views + sample data from the SQL tab.")
        st.code(str(e))
        return

    st.divider()
    st.markdown("#### Predict next stage (`fn_predict_next_stage`) and add new events")

    c1, c2 = st.columns([1, 2])
    with c1:
        progression_id = st.number_input("progression_id", min_value=1, value=1, step=1)
        if st.button("Predict next stage", use_container_width=True):
            try:
                pred = pg_query("SELECT * FROM fn_predict_next_stage(%s);", (int(progression_id),))
                st.json(pred[0] if pred else {"message": "No record found."})
            except Exception as e:
                st.error("Prediction query failed.")
                st.code(str(e))

        st.markdown("##### Add stage transition")
        stage_id = st.number_input("stage_id", min_value=1, value=1, step=1)
        start_date = st.date_input("transition start_date", value=dt.date.today())
        has_end_date = st.checkbox("has end_date", value=False)
        end_date = None
        if has_end_date:
            end_date = st.date_input("transition end_date", value=dt.date.today())
        milestone_flag = st.checkbox("milestone_flag", value=True)
        notes = st.text_input("notes", value="Added from Streamlit")
        if st.button("Insert transition", use_container_width=True):
            try:
                pg_execute(
                    """
                    INSERT INTO progression_states (progression_id, stage_id, start_date, end_date, milestone_flag, notes)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (
                        int(progression_id),
                        int(stage_id),
                        start_date,
                        end_date,
                        bool(milestone_flag),
                        notes,
                    ),
                )
                st.success("Transition inserted. Triggers updated metrics/current stage.")
            except Exception as e:
                st.error("Insert failed (overlap checks + constraints may block invalid data).")
                st.code(str(e))

        st.markdown("##### Add complication")
        comp_name = st.text_input("complication_name", value="Acute exacerbation")
        comp_date = st.date_input("date_detected", value=dt.date.today(), key="comp_date")
        comp_sev = st.selectbox("severity", ["Mild", "Moderate", "Severe", "Critical"], index=1)
        comp_outcome = st.text_input("outcome", value="Ongoing")
        comp_notes = st.text_area("complication notes", value="Added from Streamlit")
        if st.button("Insert complication", use_container_width=True):
            try:
                pg_execute(
                    """
                    INSERT INTO complications (progression_id, complication_name, date_detected, severity, outcome, notes)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (
                        int(progression_id),
                        comp_name.strip(),
                        comp_date,
                        comp_sev,
                        comp_outcome.strip(),
                        comp_notes.strip(),
                    ),
                )
                st.success("Complication inserted.")
            except Exception as e:
                st.error("Insert failed.")
                st.code(str(e))

    with c2:
        st.markdown("##### Recent transitions")
        try:
            transitions = pg_query(
                """
                SELECT
                    ps.transition_id,
                    ps.progression_id,
                    st.stage_code,
                    st.stage_name,
                    ps.start_date,
                    ps.end_date,
                    ps.milestone_flag
                FROM progression_states ps
                JOIN stages st ON st.stage_id = ps.stage_id
                WHERE ps.progression_id = %s
                ORDER BY ps.start_date DESC, ps.transition_id DESC
                LIMIT 25;
                """,
                (int(progression_id),),
            )
            st.dataframe(transitions, use_container_width=True)
        except Exception as e:
            st.code(str(e))

        st.markdown("##### Recent complications")
        try:
            comps = pg_query(
                """
                SELECT
                    complication_id,
                    progression_id,
                    complication_name,
                    date_detected,
                    severity,
                    outcome
                FROM complications
                WHERE progression_id = %s
                ORDER BY date_detected DESC, complication_id DESC
                LIMIT 25;
                """,
                (int(progression_id),),
            )
            st.dataframe(comps, use_container_width=True)
        except Exception as e:
            st.code(str(e))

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

