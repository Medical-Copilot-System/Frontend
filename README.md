## Live demo
- **Module 33 demo (Streamlit)**: _add your deployed Streamlit URL here_

Example:
- `https://<your-app-name>.streamlit.app/`

## Deploy (Streamlit Community Cloud + Cloud PostgreSQL)

### 1) Push this repo to GitHub
- Create a new GitHub repository (public or private)
- Push your code (don’t push `.env`)

### 2) Create a cloud PostgreSQL database
Use any provider you like (Neon / Supabase / Render Postgres). Note down:
- host
- port
- username
- password
- database name

### 3) Deploy on Streamlit Community Cloud
1. Go to Streamlit Community Cloud → **New app**
2. Select your GitHub repo + branch
3. **Main file path**: `app.py`
4. Set **secrets / environment variables** in Streamlit Cloud:
   - `DB_HOST`
   - `DB_PORT`
   - `DB_USER`
   - `DB_PASSWORD`
   - `DB_NAME`
   - (optional) `MONGO_URI`, `MONGO_DB`

### 4) Initialize Module 33 tables + data (in the deployed app)
After the app is live:
- Login as **Patient**
- Category **F → F3**
- Tab **SQL Query**
- Click:
  - **Run schema (DDL)**
  - **Run triggers/views/functions**
  - **Load sample data (100+)**

### 5) Update this README demo URL
Copy your Streamlit app URL (it will look like `https://<your-app-name>.streamlit.app/`)
and replace the placeholder under **Live demo**.

## Module 33 (Disease Progression Case Repository) — how to run locally

### Prerequisites
- **Python**: 3.10+ recommended
- **PostgreSQL**: running locally (or remote)

### Setup
1. Create and activate a virtual environment:

```bash
py -V:3.13 -m venv venv
venv\Scripts\activate
```

2. Install dependencies:

```bash
py -V:3.13 -m pip install -r requirements.txt
```

3. Create a `.env` file (copy from `.env.example`) and fill your PostgreSQL values:
- `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

Example (local Postgres):
- `DB_HOST=localhost`
- `DB_PORT=5432`
- `DB_USER=postgres`
- `DB_PASSWORD=your_password`
- `DB_NAME=module33_db`

4. Make sure the database exists in PostgreSQL:

```sql
CREATE DATABASE module33_db;
```

### Run the app
```bash
py -V:3.13 -m streamlit run app.py
```

### Load Module 33 schema + triggers + 100+ sample data
In the UI:
- Login as a **Patient**
- Go to **Category F → F3 (Disease Progression Case Repository)**
- Open the **SQL Query** tab
- Click buttons in this order:
  - **Run schema (DDL)**
  - **Run triggers/views/functions**
  - **Load sample data (100+)**

### View outputs (real DB results)
Open the **Output** tab to see:
- `vw_disease_progression_summary` (table)
- `fn_predict_next_stage(progression_id)` (prediction output)
- Forms to insert a **stage transition** and a **complication** (triggers auto-update metrics + current stage)

### SQL scripts (manual run option)
If you prefer running SQL directly in pgAdmin/psql, run these in order:
1. `sql/module33_schema.sql`
2. `sql/module33_triggers_procedures.sql`
3. `sql/module33_sample_data.sql`
4. (Optional) `sql/module33_queries.sql`
