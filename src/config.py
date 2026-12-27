"""All settings live here, so no other file has hidden numbers."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = ROOT / "data" / "raw" / "survey_responses.csv"
INVITED_FILE = ROOT / "data" / "raw" / "invited_counts.csv"
OUTPUTS = ROOT / "outputs"
CHARTS = OUTPUTS / "charts"
LOG_FILE = ROOT / "logs" / "audit_trail.log"

COLUMNS = [
    "respondent_id",
    "agency_code",
    "tenure_years",
    "total_fed_years",
    "q1_satisfaction",
    "q2_training_rating",
    "sample_weight",
    "submitted_date",
]

AGENCIES = ["HLTH", "TRAN", "HOUS", "PARK", "LIBR"]

# Column: (lowest allowed, highest allowed)
LIMITS = {
    "tenure_years": (0, 60),
    "total_fed_years": (0, 60),
    "q1_satisfaction": (1, 5),
    "q2_training_rating": (1, 5),
}

LONG_TENURE = 45  # Possible, but worth a second look


def get_engine():
    """Open the door to MySQL using the secrets in .env."""
    load_dotenv(ROOT / ".env")

    return create_engine(
        URL.create(
            "mysql+pymysql",
            username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            database=os.environ["DB_NAME"],
        )
    )