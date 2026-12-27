"""Copy the raw CSV into MySQL without changing a single value."""
import hashlib
import logging

import pandas as pd
from sqlalchemy import text

from config import COLUMNS, RAW_FILE

log = logging.getLogger("pipeline")


def start_run(engine):
    """Write a new line in pipeline_runs and return its number."""
    fingerprint = hashlib.sha256(RAW_FILE.read_bytes()).hexdigest()
    with engine.begin() as db:
        result = db.execute(
            text("INSERT INTO pipeline_runs (source_file, file_sha256) VALUES (:f, :h)"),
            {"f": RAW_FILE.name, "h": fingerprint})
        run_id = result.lastrowid
    log.info("Run %s started | file=%s | sha256=%s", run_id, RAW_FILE.name, fingerprint[:12])
    return run_id


def load_raw(engine, run_id):
    """Read every cell as text and store it."""
    df = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)
    if list(df.columns) != COLUMNS:
        raise ValueError(f"Wrong columns in the CSV: {list(df.columns)}")

    df.insert(0, "run_id", run_id)
    df.insert(1, "csv_line", range(2, len(df) + 2))  # line 1 is the header
    with engine.begin() as db:
        df.to_sql("raw_survey_responses", db, if_exists="append", index=False)
        db.execute(text("UPDATE pipeline_runs SET total_raw_rows = :n WHERE run_id = :r"),
                   {"n": len(df), "r": run_id})
    log.info("Run %s loaded %s raw rows", run_id, len(df))