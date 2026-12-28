USE survey_qa_db;

-- 1. Do the counts add up? difference must be 0
SELECT run_id, status, total_raw_rows, valid_rows, flagged_rows,
       total_raw_rows - valid_rows - flagged_rows AS difference
FROM pipeline_runs
ORDER BY run_id DESC;

-- 2. Which rule fails most in the latest run?
SELECT rule_violated, severity, COUNT(*) AS problems
FROM qa_exception_log
WHERE run_id = (SELECT MAX(run_id) FROM pipeline_runs)
GROUP BY rule_violated, severity
ORDER BY problems DESC;

-- 3. Find repeat respondents with a window function
WITH numbered AS (
    SELECT csv_line, respondent_id,
           ROW_NUMBER() OVER (PARTITION BY respondent_id ORDER BY csv_line) AS copy_number
    FROM raw_survey_responses
    WHERE run_id = (SELECT MAX(run_id) FROM pipeline_runs)
)
SELECT * FROM numbered WHERE copy_number > 1;

-- 4. Is data quality getting better or worse between runs?
WITH rates AS (
    SELECT run_id, 100 * flagged_rows / total_raw_rows AS flagged_pct
    FROM pipeline_runs
    WHERE status = 'COMPLETED'
)
SELECT run_id, ROUND(flagged_pct, 2) AS flagged_pct,
       ROUND(flagged_pct - LAG(flagged_pct) OVER (ORDER BY run_id), 2) AS change_from_last_run
FROM rates;