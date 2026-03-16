-- Module 33: Sample data for Disease Progression Case Repository

-- Stages
INSERT INTO stages (stage_code, stage_name, severity_level, staging_system)
VALUES
    ('I',   'Early disease',           'Mild',      'Generic'),
    ('II',  'Localized progression',   'Moderate',  'Generic'),
    ('III', 'Advanced disease',        'Severe',    'Generic'),
    ('IV',  'End-stage disease',       'Critical',  'Generic')
ON CONFLICT DO NOTHING;

-- Natural history templates (disease_id values are placeholders to be mapped to Module 2)
INSERT INTO natural_history (disease_id, expected_stage_id, risk_level, expected_duration_days, notes)
VALUES
    (101, 1, 'Low',    365,  'Slow early progression; annual review'),
    (101, 2, 'Medium', 730,  'Moderate risk of complications in 2 years'),
    (202, 2, 'High',   365,  'Rapid progression expected; intensive follow-up'),
    (303, 3, 'High',   180,  'Aggressive course with high complication risk')
ON CONFLICT DO NOTHING;

-- Disease progression cases (patient_id placeholders from M1)
INSERT INTO disease_progression (
    patient_id, disease_id, history_id, start_date, end_date,
    progression_model, baseline_stage_id, current_stage_id
)
VALUES
    (1001, 101, 1, '2023-01-10', NULL, 'Linear',    1, 2),
    (1002, 101, 2, '2022-05-01', '2024-05-01', 'Stepwise', 1, 3),
    (1003, 202, 3, '2024-02-15', NULL, 'Fluctuating', 2, 2),
    (1004, 303, 4, '2024-07-20', NULL, 'Non-linear', 2, 3);

-- Longitudinal stage transitions
INSERT INTO progression_states (
    progression_id, stage_id, start_date, end_date, milestone_flag, notes
)
VALUES
    (1, 1, '2023-01-10', '2023-12-31', TRUE,  'Baseline diagnosis'),
    (1, 2, '2024-01-01', NULL,         TRUE,  'Progressed after 1 year'),
    (2, 1, '2022-05-01', '2023-04-30', TRUE,  'Initial treatment'),
    (2, 2, '2023-05-01', '2023-12-31', FALSE, 'Partial response'),
    (2, 3, '2024-01-01', '2024-05-01', TRUE,  'Relapse and progression'),
    (3, 2, '2024-02-15', NULL,         TRUE,  'Fluctuating symptoms'),
    (4, 2, '2024-07-20', '2024-10-01', TRUE,  'Rapid early progression'),
    (4, 3, '2024-10-02', NULL,         TRUE,  'Advanced stage');

-- Complications
INSERT INTO complications (
    progression_id, complication_name, date_detected, severity, outcome, notes
)
VALUES
    (1, 'Acute exacerbation',          '2024-03-10', 'Moderate', 'Resolved', 'Responded to steroids'),
    (2, 'Hospitalization for relapse', '2023-11-15', 'Severe',   'Improved', 'Required ICU stay'),
    (3, 'Infection-related flare',     '2024-04-05', 'Moderate', 'Ongoing',  'On antibiotics'),
    (4, 'Organ failure',               '2024-11-20', 'Critical', 'Ongoing',  'Requires intensive monitoring');

