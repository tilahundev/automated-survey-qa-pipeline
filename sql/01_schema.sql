CREATE DATABASE IF NOT EXISTS survey_qa_db;
USE survey_qa_db;

-- 1. One row per pipeline run: the diary index
CREATE TABLE pipeline_runs (
    run_id         INT AUTO_INCREMENT PRIMARY KEY,
    started_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    source_file    VARCHAR(255) NOT NULL,
    file_sha256    CHAR(64)     NOT NULL,
    total_raw_rows INT NOT NULL DEFAULT 0,
    valid_rows     INT NOT NULL DEFAULT 0,
    flagged_rows   INT NOT NULL DEFAULT 0,
    status         VARCHAR(20) NOT NULL DEFAULT 'RUNNING'
);

-- 2. Raw copy: every survey column is text, so bad values can get in
CREATE TABLE raw_survey_responses (
    raw_id             INT AUTO_INCREMENT PRIMARY KEY,
    run_id             INT NOT NULL,
    csv_line           INT NOT NULL,
    respondent_id      VARCHAR(255),
    agency_code        VARCHAR(255),
    tenure_years       VARCHAR(255),
    total_fed_years    VARCHAR(255),
    q1_satisfaction    VARCHAR(255),
    q2_training_rating VARCHAR(255),
    sample_weight      VARCHAR(255),
    submitted_date     VARCHAR(255),
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(run_id)
);

-- 3. Clean rows only: strict types and strict limits
CREATE TABLE clean_survey_responses (
    run_id             INT NOT NULL,
    respondent_id      VARCHAR(50) NOT NULL,
    agency_code        VARCHAR(20) NOT NULL,
    tenure_years       INT NOT NULL,
    total_fed_years    INT NOT NULL,
    q1_satisfaction    TINYINT NOT NULL,
    q2_training_rating TINYINT NOT NULL,
    sample_weight      DECIMAL(10,4) NOT NULL,
    submitted_date     DATE NOT NULL,
    PRIMARY KEY (run_id, respondent_id),
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(run_id),
    CHECK (q1_satisfaction BETWEEN 1 AND 5),
    CHECK (q2_training_rating BETWEEN 1 AND 5),
    CHECK (tenure_years <= total_fed_years)
);

-- 4. Every problem found, with the line it came from
CREATE TABLE qa_exception_log (
    exception_id  INT AUTO_INCREMENT PRIMARY KEY,
    run_id        INT NOT NULL,
    csv_line      INT NOT NULL,
    respondent_id VARCHAR(255),
    rule_violated VARCHAR(50) NOT NULL,
    column_name   VARCHAR(50) NOT NULL,
    invalid_value VARCHAR(255),
    severity      VARCHAR(10) NOT NULL,
    logged_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(run_id)
);
USE survey_qa_db;
SHOW TABLES;