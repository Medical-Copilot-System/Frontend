-- Module 33: Sample data for Disease Progression Case Repository

-- This dataset is designed to be reproducible and produce 100+ rows per table.
-- Recommended execution order:
--  1) module33_schema.sql
--  2) module33_triggers_procedures.sql
--  3) module33_sample_data.sql (this file)

-- Optional: clean run (uncomment if you want a fresh load)
-- TRUNCATE TABLE complications, progression_states, progression_metrics, disease_progression, natural_history, stages RESTART IDENTITY CASCADE;

-- =========================
-- Stages (Generic staging system)
-- =========================
INSERT INTO stages (stage_code, stage_order, stage_name, severity_level, staging_system)
VALUES
    ('I',   1, 'Early disease',           'Mild',     'Generic'),
    ('II',  2, 'Localized progression',   'Moderate', 'Generic'),
    ('III', 3, 'Advanced disease',        'Severe',   'Generic'),
    ('IV',  4, 'End-stage disease',       'Critical', 'Generic')
ON CONFLICT DO NOTHING;

-- =========================
-- Natural history templates (10 diseases x 4 stages = 40 rows)
-- =========================
WITH stage_map AS (
    SELECT stage_id, stage_order
    FROM stages
    WHERE staging_system = 'Generic'
),
disease_ids AS (
    SELECT generate_series(101, 110) AS disease_id
)
INSERT INTO natural_history (disease_id, expected_stage_id, risk_level, expected_duration_days, notes)
SELECT
    d.disease_id,
    sm.stage_id,
    CASE sm.stage_order
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Medium'
        ELSE 'High'
    END AS risk_level,
    CASE sm.stage_order
        WHEN 1 THEN 365
        WHEN 2 THEN 540
        WHEN 3 THEN 360
        ELSE 180
    END AS expected_duration_days,
    'Template for disease ' || d.disease_id || ' at stage ' || sm.stage_order
FROM disease_ids d
CROSS JOIN stage_map sm
ON CONFLICT DO NOTHING;

-- =========================
-- Disease progressions (100 rows)
--  - patients: 1001..1100
--  - disease_id: cycles through 101..110
--  - history_id: stage-1 template per disease (for consistent expectation)
-- =========================
WITH s1 AS (
    SELECT stage_id
    FROM stages
    WHERE staging_system = 'Generic' AND stage_order = 1
),
nh_s1 AS (
    SELECT nh.disease_id, nh.history_id
    FROM natural_history nh
    JOIN stages s ON s.stage_id = nh.expected_stage_id
    WHERE s.staging_system = 'Generic' AND s.stage_order = 1
),
base AS (
    SELECT
        gs AS n,
        (1000 + gs) AS patient_id,
        (101 + ((gs - 1) % 10)) AS disease_id,
        (DATE '2023-01-01' + ((gs - 1) * 7))::DATE AS start_date,
        CASE WHEN (gs % 7) = 0 THEN (DATE '2023-01-01' + ((gs - 1) * 7) + 420)::DATE ELSE NULL END AS end_date,
        (ARRAY['Linear','Non-linear','Stepwise','Fluctuating'])[1 + ((gs - 1) % 4)] AS progression_model
    FROM generate_series(1, 100) gs
)
INSERT INTO disease_progression (
    patient_id, disease_id, history_id, start_date, end_date,
    progression_model, baseline_stage_id, current_stage_id
)
SELECT
    b.patient_id,
    b.disease_id,
    nh.history_id,
    b.start_date,
    b.end_date,
    b.progression_model,
    s1.stage_id,
    s1.stage_id
FROM base b
JOIN nh_s1 nh ON nh.disease_id = b.disease_id
CROSS JOIN s1;

-- =========================
-- Longitudinal stage transitions (3 transitions per progression = 300 rows)
-- Non-overlapping by construction; end_date becomes NULL for the last transition for active cases.
-- =========================
WITH s AS (
    SELECT stage_id, stage_order
    FROM stages
    WHERE staging_system = 'Generic'
),
dp AS (
    SELECT progression_id, start_date, end_date
    FROM disease_progression
    WHERE progression_id BETWEEN (SELECT MIN(progression_id) FROM disease_progression)
                            AND (SELECT MIN(progression_id) FROM disease_progression) + 99
)
INSERT INTO progression_states (progression_id, stage_id, start_date, end_date, milestone_flag, notes)
SELECT
    dp.progression_id,
    s.stage_id,
    (dp.start_date + (s.stage_order - 1) * 120)::DATE AS state_start,
    CASE
        WHEN s.stage_order < 3 THEN (dp.start_date + (s.stage_order * 120 - 1))::DATE
        WHEN dp.end_date IS NULL THEN NULL
        ELSE LEAST(dp.end_date, (dp.start_date + (s.stage_order * 120 - 1))::DATE)
    END AS state_end,
    TRUE AS milestone_flag,
    'Auto-generated transition for progression ' || dp.progression_id || ' stage_order=' || s.stage_order
FROM dp
JOIN s ON s.stage_order IN (1, 2, 3)
ORDER BY dp.progression_id, s.stage_order;

-- =========================
-- Complications (at least 150 rows)
--  - 1 to 3 complications per progression
--  - dated inside the progression window
-- =========================
WITH dp AS (
    SELECT progression_id, start_date, COALESCE(end_date, CURRENT_DATE) AS effective_end
    FROM disease_progression
    WHERE progression_id BETWEEN (SELECT MIN(progression_id) FROM disease_progression)
                            AND (SELECT MIN(progression_id) FROM disease_progression) + 99
),
comp_names AS (
    SELECT * FROM (VALUES
        ('Acute exacerbation'),
        ('Hospitalization'),
        ('Infection-related flare'),
        ('Organ dysfunction'),
        ('Adverse drug reaction'),
        ('Metabolic complication')
    ) v(name)
),
severity_levels AS (
    SELECT * FROM (VALUES ('Mild'), ('Moderate'), ('Severe'), ('Critical')) v(sev)
),
rows AS (
    SELECT
        dp.progression_id,
        c.name AS complication_name,
        (dp.start_date + ((dp.progression_id * 13) % GREATEST(1, (dp.effective_end - dp.start_date))) )::DATE AS date_detected,
        s.sev AS severity,
        CASE WHEN s.sev IN ('Mild','Moderate') THEN 'Resolved' ELSE 'Ongoing' END AS outcome,
        'Auto-generated complication' AS notes
    FROM dp
    JOIN LATERAL (
        SELECT name
        FROM comp_names
        ORDER BY (dp.progression_id + length(name)) % 10
        LIMIT 1
    ) c ON TRUE
    JOIN LATERAL (
        SELECT sev
        FROM severity_levels
        ORDER BY (dp.progression_id * 7) % 4
        LIMIT 1
    ) s ON TRUE
)
INSERT INTO complications (progression_id, complication_name, date_detected, severity, outcome, notes)
SELECT * FROM rows
UNION ALL
SELECT
    dp.progression_id,
    (SELECT name FROM comp_names ORDER BY (dp.progression_id * 3) % 6 LIMIT 1),
    (dp.start_date + 45)::DATE,
    (SELECT sev FROM severity_levels ORDER BY (dp.progression_id * 5) % 4 LIMIT 1),
    'Improved',
    'Second auto-generated complication'
FROM dp
WHERE (dp.progression_id % 2) = 0
UNION ALL
SELECT
    dp.progression_id,
    (SELECT name FROM comp_names ORDER BY (dp.progression_id * 11) % 6 LIMIT 1),
    (dp.start_date + 90)::DATE,
    (SELECT sev FROM severity_levels ORDER BY (dp.progression_id * 9) % 4 LIMIT 1),
    'Ongoing',
    'Third auto-generated complication'
FROM dp
WHERE (dp.progression_id % 3) = 0;

