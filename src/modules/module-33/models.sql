CREATE TABLE Patient (
    patient_id INT PRIMARY KEY,
    name VARCHAR(100),
    age INT
);

CREATE TABLE Disease (
    disease_id INT PRIMARY KEY,
    disease_name VARCHAR(100)
);

CREATE TABLE Progression (
    stage_id INT PRIMARY KEY,
    patient_id INT,
    disease_id INT,
    stage VARCHAR(50),
    date DATE,
    FOREIGN KEY (patient_id) REFERENCES Patient(patient_id),
    FOREIGN KEY (disease_id) REFERENCES Disease(disease_id)
);

CREATE TABLE Complication (
    comp_id INT PRIMARY KEY,
    patient_id INT,
    description TEXT,
    FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
);
