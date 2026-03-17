-- Module 33: Key analytical SQL queries

-- 1. Longitudinal view of a patient's disease progression
SELECT
    dp.progression_id,
    dp.patient_id,
    dp.disease_id,
    s.stage_code,
    s.stage_name,
    ps.start_date,
    ps.end_date,
    ps.milestone_flag
FROM disease_progression dp
JOIN progression_states ps ON dp.progression_id = ps.progression_id
JOIN stages s              ON ps.stage_id = s.stage_id
WHERE dp.patient_id = 1001
ORDER BY ps.start_date;

-- 2. Complication frequency by stage-at-time-of-event and severity (no overcounting)
SELECT
    s.staging_system,
    s.stage_code,
    c.severity,
    COUNT(*) AS complication_count
FROM complications c
JOIN progression_states ps
  ON ps.progression_id = c.progression_id
 AND c.date_detected >= ps.start_date
 AND c.date_detected <= COALESCE(ps.end_date, CURRENT_DATE)
JOIN stages s
  ON s.stage_id = ps.stage_id
GROUP BY s.staging_system, s.stage_code, c.severity
ORDER BY s.staging_system, s.stage_code, c.severity;

-- 3. Average progression duration vs. natural history expectation
SELECT
    dp.disease_id,
    nh.history_id,
    nh.expected_duration_days,
    AVG(
        COALESCE(dp.end_date, CURRENT_DATE) - dp.start_date
    )::INT AS avg_duration_days
FROM disease_progression dp
JOIN natural_history nh ON dp.history_id = nh.history_id
GROUP BY dp.disease_id, nh.history_id, nh.expected_duration_days;

-- 4. Patients with faster-than-expected progression (red flag)
SELECT
    dp.progression_id,
    dp.patient_id,
    nh.expected_duration_days,
    (COALESCE(dp.end_date, CURRENT_DATE) - dp.start_date)::INT AS actual_duration_days
FROM disease_progression dp
JOIN natural_history nh ON dp.history_id = nh.history_id
WHERE
    (COALESCE(dp.end_date, CURRENT_DATE) - dp.start_date) < (nh.expected_duration_days * 0.5);

-- 5. Active high-risk progressions (for alerts to other modules)
SELECT
    dp.progression_id,
    dp.patient_id,
    dp.disease_id,
    nh.risk_level,
    dp.progression_model,
    s.stage_code,
    s.stage_name
FROM disease_progression dp
JOIN natural_history nh ON dp.history_id = nh.history_id
LEFT JOIN stages s       ON dp.current_stage_id = s.stage_id
WHERE
    nh.risk_level IN ('High')
    AND dp.end_date IS NULL;

-- 6. Stage dwell time per progression (window functions)
SELECT
    ps.progression_id,
    st.stage_code,
    st.stage_name,
    ps.start_date,
    ps.end_date,
    (COALESCE(ps.end_date, CURRENT_DATE) - ps.start_date)::INT AS dwell_days,
    SUM((COALESCE(ps.end_date, CURRENT_DATE) - ps.start_date)) OVER (PARTITION BY ps.progression_id)::INT AS total_progression_days
FROM progression_states ps
JOIN stages st ON st.stage_id = ps.stage_id
ORDER BY ps.progression_id, ps.start_date;

-- 7. Top 10 fastest progressions by calculated progression_rate (requires trigger-maintained metrics)
SELECT
    v.progression_id,
    v.patient_id,
    v.disease_id,
    v.risk_level,
    v.progression_rate,
    v.actual_duration_days,
    v.complication_count
FROM vw_disease_progression_summary v
WHERE v.progression_rate IS NOT NULL
ORDER BY v.progression_rate DESC, v.actual_duration_days ASC
LIMIT 10;

