 /* PROJECT: Module F36 - Similar Patient Case Retrieval System
   STUDENT: Pranjul (24JE0673)
   DESCRIPTION: Finds similar patients using Euclidean Distance in SQL (No ML).
*/

-- ==========================================
-- STEP 1: CREATE TABLES (Schema Design)
-- ==========================================

-- 1. Table for Patient Personal Details
CREATE TABLE PatientProfile (
    Patient_ID VARCHAR(10) PRIMARY KEY,
    Age INT,
    Gender VARCHAR(10),
    Lifestyle_Risk VARCHAR(20) -- Example: Smoker, Active, None
);

-- 2. Table for Clinical History (Diagnosis & Severity)
CREATE TABLE ClinicalCase (
    Case_ID VARCHAR(10) PRIMARY KEY,
    Patient_ID VARCHAR(10),
    Diagnosis VARCHAR(50),
    Severity_Level INT, -- Scale 1 to 10
    FOREIGN KEY (Patient_ID) REFERENCES PatientProfile(Patient_ID)
);

-- 3. Table for Doctor's Feedback (The Unique Feature)
CREATE TABLE DoctorFeedback (
    Feedback_ID INT AUTO_INCREMENT PRIMARY KEY,
    Target_Patient_ID VARCHAR(10),
    Matched_Patient_ID VARCHAR(10),
    Is_Useful BOOLEAN, -- 1 for Useful, 0 for Not Useful
    Comments VARCHAR(100)
);

-- ==========================================
-- STEP 2: INSERT DUMMY DATA (For Testing)
-- ==========================================

-- Adding Patients (Mixed Ages & Lifestyles)
INSERT INTO PatientProfile VALUES 
('P001', 45, 'Male', 'Smoker'),   -- TARGET PATIENT (Hum iske liye match dhundenge)
('P002', 48, 'Male', 'Smoker'),   -- Match 1 (Very Similar age & risk)
('P003', 44, 'Male', 'None'),     -- Match 2 (Similar age, diff risk)
('P004', 22, 'Female', 'None'),   -- No Match (Too young)
('P005', 46, 'Male', 'Smoker');   -- Match 3 (Very Similar)

-- Adding Their Medical Cases (Same Disease: 'Hypertension')
INSERT INTO ClinicalCase VALUES 
('C101', 'P001', 'Hypertension', 8), -- Target Severity: 8
('C102', 'P002', 'Hypertension', 7), -- Close Severity
('C103', 'P003', 'Hypertension', 5),
('C104', 'P004', 'Flu', 2),          -- Different Disease
('C105', 'P005', 'Hypertension', 9); -- Close Severity

-- ==========================================
-- STEP 3: THE LOGIC (Euclidean Distance)
-- ==========================================

/* Logic Explanation for Viva:
   We calculate 'Distance' based on AGE difference and SEVERITY difference.
   Formula: SQRT( (Age1-Age2)^2 + (Sev1-Sev2)^2 )
   Lower Distance = Higher Similarity.
*/

DELIMITER //

CREATE PROCEDURE FindSimilarPatients(IN TargetID VARCHAR(10))
BEGIN
    -- Declare variables to store Target Patient's data
    DECLARE target_age INT;
    DECLARE target_severity INT;
    DECLARE target_diagnosis VARCHAR(50);

    -- Get Target Patient Details
    SELECT p.Age, c.Severity_Level, c.Diagnosis 
    INTO target_age, target_severity, target_diagnosis
    FROM PatientProfile p
    JOIN ClinicalCase c ON p.Patient_ID = c.Patient_ID
    WHERE p.Patient_ID = TargetID;

    -- Run the Similarity Search
    SELECT 
        p.Patient_ID, 
        p.Age, 
        p.Lifestyle_Risk,
        c.Severity_Level,
        -- THE EUCLIDEAN DISTANCE FORMULA (SQL Math)
        ROUND(SQRT(POWER(p.Age - target_age, 2) + POWER(c.Severity_Level - target_severity, 2)), 2) AS Similarity_Score
    FROM PatientProfile p
    JOIN ClinicalCase c ON p.Patient_ID = c.Patient_ID
    WHERE c.Diagnosis = target_diagnosis  -- Match only same disease
      AND p.Patient_ID != TargetID        -- Don't show the patient themselves
    ORDER BY Similarity_Score ASC         -- Show closest match first (0 is perfect match)
    LIMIT 5;                              -- Show top 5 results

END //

DELIMITER ;




Output:
CALL FindSimilarPatients('P001');



