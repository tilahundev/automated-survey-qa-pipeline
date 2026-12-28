"""Check every row. Good rows go to the clean table, problems go to the log."""
import logging

import numpy as np
import pandas as pd
from sqlalchemy import text

from config import AGENCIES, COLUMNS, LIMITS, LONG_TENURE, OUTPUTS

log = logging.getLogger("pipeline")


def flag(df, bad, rule, column, severity="ERROR"):
    """Turn the bad rows into lines for the exception log."""
    rows = df.loc[bad, ["csv_line", "respondent_id", column]].copy()
    rows.columns = ["csv_line", "respondent_id", "invalid_value"]
    rows["rule_violated"] = rule
    rows["column_name"] = column
    rows["severity"] = severity
    return rows


def find_problems(raw):
    """Run every rule and return one line per problem."""
    df = raw.copy()
    for col in COLUMNS:
        df[col] = df[col].str.strip()
    df["respondent_id"] = df["respondent_id"].str.upper()
    found = []

    # Rule 1: nothing may be blank
    for col in COLUMNS:
        found.append(flag(df, df[col] == "", "MISSING", col))

    # Rule 2: one answer per person (keep the first, flag the later copies)
    repeat = df["respondent_id"].duplicated(keep="first") & (df["respondent_id"] != "")
    found.append(flag(df, repeat, "DUPLICATE", "respondent_id"))

    # Rule 3: the agency must be on our list
    unknown = ~df["agency_code"].isin(AGENCIES) & (df["agency_code"] != "")
    found.append(flag(df, unknown, "UNKNOWN_AGENCY", "agency_code"))

    # Rules 4 and 5: whole numbers only, inside the allowed limits
    numbers = {}
    for col, (low, high) in LIMITS.items():
        n = pd.to_numeric(df[col], errors="coerce")
        whole = n.notna() & (n % 1 == 0)
        found.append(flag(df, ~whole & (df[col] != ""), "NOT_A_WHOLE_NUMBER", col))
        found.append(flag(df, whole & ~n.between(low, high), "OUT_OF_RANGE", col))
        numbers[col] = n

    # Rule 6: the weight must be a real number above zero
    w = pd.to_numeric(df["sample_weight"], errors="coerce")
    bad_weight = ~(np.isfinite(w) & (w > 0)) & (df["sample_weight"] != "")
    found.append(flag(df, bad_weight, "BAD_WEIGHT", "sample_weight"))

    # Rule 7: you cannot work here longer than you have worked in total
    clash = numbers["tenure_years"] > numbers["total_fed_years"]
    found.append(flag(df, clash, "LOGIC_CONFLICT", "tenure_years"))

    # Rule 8: the date must exist on a calendar
    dates = pd.to_datetime(df["submitted_date"], format="%Y-%m-%d", errors="coerce")
    found.append(flag(df, dates.isna() & (df["submitted_date"] != ""), "BAD_DATE", "submitted_date"))

    # Warning: strange but possible, so we keep the row
    long = numbers["tenure_years"].between(LONG_TENURE, LIMITS["tenure_years"][1])
    found.append(flag(df, long, "LONG_TENURE", "tenure_years", "WARNING"))

    problems = pd.concat(found).sort_values(["csv_line", "column_name"])
    bad_lines = problems.loc[problems["severity"] == "ERROR", "csv_line"].unique()
    clean = df[~df["csv_line"].isin(bad_lines)]
    return clean, problems


def validate(engine, run_id):
    raw = pd.read_sql(text("SELECT * FROM raw_survey_responses WHERE run_id = :r ORDER BY csv_line"),
                      engine, params={"r": run_id})
    clean, problems = find_problems(raw)
    flagged = problems.loc[problems["severity"] == "ERROR", "csv_line"].nunique()

    # The safety lock: no row may vanish
    if len(raw) != len(clean) + flagged:
        raise ValueError("Counts do not add up. Stopping.")

    clean = clean[["run_id"] + COLUMNS]
    problems.insert(0, "run_id", run_id)
    with engine.begin() as db:  # all of this saves, or none of it does
        clean.to_sql("clean_survey_responses", db, if_exists="append", index=False)
        problems.to_sql("qa_exception_log", db, if_exists="append", index=False)
        db.execute(text("UPDATE pipeline_runs SET valid_rows = :v, flagged_rows = :f WHERE run_id = :r"),
                   {"v": len(clean), "f": int(flagged), "r": run_id})

    OUTPUTS.mkdir(exist_ok=True)
    problems.to_csv(OUTPUTS / "exception_report.csv", index=False)
    log.info("Run %s checked | raw=%s = clean=%s + flagged=%s | problems logged=%s",
             run_id, len(raw), len(clean), flagged, len(problems))
    return problems