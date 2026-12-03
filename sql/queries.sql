-- Skewed predicate query sensitive to composite index column order
SELECT facility_code, COUNT(*) AS readmissions
FROM clinical_encounters
WHERE facility_code = 'FAC_042'
  AND admit_date >= DATE '2026-01-01'
  AND readmission_flag = TRUE
GROUP BY facility_code;
