-- Module 33: Triggers, procedures, and views
-- PostgreSQL-style syntax; adapt if using another DBMS.

-- =========================
-- Triggers
-- =========================

-- Keep updated_at in sync on disease_progression
CREATE OR REPLACE FUNCTION trg_disease_progression_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_disease_progression_updated_at
BEFORE UPDATE ON disease_progression
FOR EACH ROW
EXECUTE FUNCTION trg_disease_progression_set_updated_at();

-- Validate longitudinal state transitions (no overlaps per progression)
CREATE OR REPLACE FUNCTION trg_progression_states_validate_no_overlap()
RETURNS TRIGGER AS $$
DECLARE
    v_conflicts INTEGER;
    v_new_start DATE;
    v_new_end   DATE;
BEGIN
    v_new_start := NEW.start_date;
    v_new_end   := COALESCE(NEW.end_date, DATE '9999-12-31');

    SELECT COUNT(*)
    INTO v_conflicts
    FROM progression_states ps
    WHERE ps.progression_id = NEW.progression_id
      AND ps.transition_id <> COALESCE(NEW.transition_id, -1)
      AND v_new_start <= COALESCE(ps.end_date, DATE '9999-12-31')
      AND v_new_end   >= ps.start_date;

    IF v_conflicts > 0 THEN
        RAISE EXCEPTION 'Overlapping progression_states detected for progression_id=%', NEW.progression_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER validate_progression_states_no_overlap
BEFORE INSERT OR UPDATE ON progression_states
FOR EACH ROW
EXECUTE FUNCTION trg_progression_states_validate_no_overlap();

-- After each transition insert/update, update or create progression_metrics
CREATE OR REPLACE FUNCTION trg_progression_states_update_metrics()
RETURNS TRIGGER AS $$
DECLARE
    v_progression_id    INTEGER;
    v_total_days        INTEGER;
    v_stage_steps       INTEGER;
    v_rate              NUMERIC(10,2);
BEGIN
    v_progression_id := NEW.progression_id;

    -- total duration = from earliest stage start to latest stage end (or today)
    SELECT
        (COALESCE(MAX(end_date), CURRENT_DATE) - MIN(start_date))::INT
    INTO v_total_days
    FROM progression_states
    WHERE progression_id = v_progression_id;

    -- number of distinct stages visited as a simple measure of steps
    SELECT COUNT(DISTINCT stage_id)
    INTO v_stage_steps
    FROM progression_states
    WHERE progression_id = v_progression_id;

    IF v_total_days IS NULL OR v_total_days = 0 THEN
        v_rate := NULL;
    ELSE
        v_rate := ROUND((v_stage_steps::NUMERIC / (v_total_days::NUMERIC / 365.0)), 2);
    END IF;

    INSERT INTO progression_metrics (progression_id, progression_rate, total_duration_days, last_calculated_at)
    VALUES (v_progression_id, v_rate, v_total_days, NOW())
    ON CONFLICT (progression_id) DO UPDATE
    SET progression_rate   = EXCLUDED.progression_rate,
        total_duration_days = EXCLUDED.total_duration_days,
        last_calculated_at  = EXCLUDED.last_calculated_at;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER after_progression_state_change
AFTER INSERT OR UPDATE ON progression_states
FOR EACH ROW
EXECUTE FUNCTION trg_progression_states_update_metrics();

-- Keep disease_progression.current_stage_id in sync with latest transition
CREATE OR REPLACE FUNCTION trg_progression_states_sync_current_stage()
RETURNS TRIGGER AS $$
DECLARE
    v_latest_stage_id INTEGER;
BEGIN
    SELECT ps.stage_id
    INTO v_latest_stage_id
    FROM progression_states ps
    WHERE ps.progression_id = NEW.progression_id
    ORDER BY ps.start_date DESC, ps.transition_id DESC
    LIMIT 1;

    UPDATE disease_progression
    SET current_stage_id = v_latest_stage_id
    WHERE progression_id = NEW.progression_id;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER after_progression_state_change_sync_current
AFTER INSERT OR UPDATE ON progression_states
FOR EACH ROW
EXECUTE FUNCTION trg_progression_states_sync_current_stage();

-- =========================
-- Stored procedures / functions
-- =========================

-- Get predicted next milestone stage based on natural history and current stage
CREATE OR REPLACE FUNCTION fn_predict_next_stage(p_progression_id INTEGER)
RETURNS TABLE (
    progression_id   INTEGER,
    current_stage    VARCHAR,
    expected_stage   VARCHAR,
    next_stage       VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        dp.progression_id,
        cs.stage_name AS current_stage,
        es.stage_name AS expected_stage,
        ns.stage_name AS next_stage
    FROM disease_progression dp
    LEFT JOIN stages cs ON dp.current_stage_id = cs.stage_id
    LEFT JOIN natural_history nh ON dp.history_id = nh.history_id
    LEFT JOIN stages es ON nh.expected_stage_id = es.stage_id
    LEFT JOIN LATERAL (
        SELECT s2.stage_name
        FROM stages s2
        WHERE s2.staging_system = es.staging_system
          AND s2.stage_order > es.stage_order
        ORDER BY s2.stage_order
        LIMIT 1
    ) ns ON TRUE
    WHERE dp.progression_id = p_progression_id;
END;
$$ LANGUAGE plpgsql;

-- =========================
-- Views
-- =========================

CREATE OR REPLACE VIEW vw_disease_progression_summary AS
SELECT
    dp.progression_id,
    dp.patient_id,
    dp.disease_id,
    dp.start_date,
    dp.end_date,
    dp.progression_model,
    cs.stage_name      AS current_stage,
    nh.risk_level,
    nh.expected_duration_days,
    pm.total_duration_days,
    pm.progression_rate,
    COALESCE(pm.total_duration_days, (COALESCE(dp.end_date, CURRENT_DATE) - dp.start_date)::INT) AS actual_duration_days,
    (COALESCE(pm.total_duration_days, (COALESCE(dp.end_date, CURRENT_DATE) - dp.start_date)::INT) - nh.expected_duration_days) AS duration_delta_days,
    COUNT(DISTINCT c.complication_id) AS complication_count
FROM disease_progression dp
LEFT JOIN stages cs          ON dp.current_stage_id = cs.stage_id
LEFT JOIN natural_history nh ON dp.history_id = nh.history_id
LEFT JOIN progression_metrics pm ON dp.progression_id = pm.progression_id
LEFT JOIN complications c    ON dp.progression_id = c.progression_id
GROUP BY
    dp.progression_id, dp.patient_id, dp.disease_id, dp.start_date, dp.end_date,
    dp.progression_model, cs.stage_name, nh.risk_level, nh.expected_duration_days,
    pm.total_duration_days, pm.progression_rate;

