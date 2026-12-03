-- Healthcare encounters schema for PostgreSQL index plan regression checks
CREATE TABLE IF NOT EXISTS clinical_encounters (
    encounter_id BIGINT PRIMARY KEY,
    patient_id BIGINT NOT NULL,
    facility_code TEXT NOT NULL,
    admit_date DATE NOT NULL,
    readmission_flag BOOLEAN NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_encounters_facility_date
    ON clinical_encounters (facility_code, admit_date);
