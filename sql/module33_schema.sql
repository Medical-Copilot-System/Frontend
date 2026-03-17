-- Module 33: Disease Progression Case Repository
-- Database schema (DDL)
-- Target DBMS: PostgreSQL-compatible (adapt types if using MySQL/Oracle)

-- =========================
-- Core reference tables
-- =========================

CREATE TABLE IF NOT EXISTS stages (
    stage_id           SERIAL PRIMARY KEY,
    stage_code         VARCHAR(20)  NOT NULL, -- e.g. 'I', 'II', 'III', 'IV', 'A', 'B'
    stage_order        INTEGER      NOT NULL CHECK (stage_order > 0), -- numeric ordering within a staging system
    stage_name         VARCHAR(100) NOT NULL,
    severity_level     VARCHAR(50)  NOT NULL, -- e.g. 'Mild', 'Moderate', 'Severe'
    staging_system     VARCHAR(50)  NOT NULL, -- e.g. 'TNM', 'NYHA', 'Child-Pugh'
    UNIQUE (staging_system, stage_code)
);

CREATE TABLE IF NOT EXISTS natural_history (
    history_id              SERIAL PRIMARY KEY,
    disease_id              INTEGER      NOT NULL, -- references Disease module (M2) conceptually
    expected_stage_id       INTEGER      NOT NULL REFERENCES stages(stage_id),
    risk_level              VARCHAR(50)  NOT NULL, -- e.g. 'Low', 'Medium', 'High'
    expected_duration_days  INTEGER      NOT NULL CHECK (expected_duration_days > 0),
    notes                   TEXT
);

-- =========================
-- Disease progression
-- =========================

CREATE TABLE IF NOT EXISTS disease_progression (
    progression_id      SERIAL PRIMARY KEY,
    patient_id          INTEGER      NOT NULL, -- conceptual FK to Patient in M1/M2
    disease_id          INTEGER      NOT NULL, -- conceptual FK to Disease in M2
    history_id          INTEGER      REFERENCES natural_history(history_id),
    start_date          DATE         NOT NULL,
    end_date            DATE,
    progression_model   VARCHAR(50)  NOT NULL, -- 'Linear','Non-linear','Stepwise','Fluctuating'
    baseline_stage_id   INTEGER      REFERENCES stages(stage_id),
    current_stage_id    INTEGER      REFERENCES stages(stage_id),
    created_at          TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMP    NOT NULL DEFAULT NOW(),
    CHECK (end_date IS NULL OR end_date >= start_date)
);

-- Each row captures a state transition in the longitudinal course
CREATE TABLE IF NOT EXISTS progression_states (
    transition_id       SERIAL PRIMARY KEY,
    progression_id      INTEGER   NOT NULL REFERENCES disease_progression(progression_id) ON DELETE CASCADE,
    stage_id            INTEGER   NOT NULL REFERENCES stages(stage_id),
    start_date          DATE      NOT NULL,
    end_date            DATE,
    milestone_flag      BOOLEAN   NOT NULL DEFAULT FALSE, -- key milestones in natural history
    notes               TEXT,
    CHECK (end_date IS NULL OR end_date >= start_date)
);

-- =========================
-- Complications
-- =========================

CREATE TABLE IF NOT EXISTS complications (
    complication_id     SERIAL PRIMARY KEY,
    progression_id      INTEGER      NOT NULL REFERENCES disease_progression(progression_id) ON DELETE CASCADE,
    complication_name   VARCHAR(150) NOT NULL,
    date_detected       DATE         NOT NULL,
    severity            VARCHAR(50)  NOT NULL, -- 'Mild','Moderate','Severe','Life-threatening'
    outcome             VARCHAR(100),
    notes               TEXT
);

-- =========================
-- Derived metrics
-- =========================

CREATE TABLE IF NOT EXISTS progression_metrics (
    metric_id           SERIAL PRIMARY KEY,
    progression_id      INTEGER   NOT NULL REFERENCES disease_progression(progression_id) ON DELETE CASCADE,
    progression_rate    NUMERIC(10,2),  -- stages per year (or similar arbitrary unit)
    total_duration_days INTEGER,
    last_calculated_at  TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (progression_id)
);

