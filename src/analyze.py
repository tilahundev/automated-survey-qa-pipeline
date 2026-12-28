"""Turn clean rows into answers."""
import logging

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sqlalchemy import text

from config import INVITED_FILE

log = logging.getLogger("pipeline")


def analyze(engine, run_id):
    df = pd.read_sql(text("SELECT * FROM clean_survey_responses WHERE run_id = :r"),
                     engine, params={"r": run_id})
    df["sample_weight"] = df["sample_weight"].astype(float)
    df["satisfied"] = np.where(df["q1_satisfaction"] >= 4, "Satisfied", "Not satisfied")

    # 1. Response rate = usable answers / people invited
    rates = pd.read_csv(INVITED_FILE)
    rates["usable"] = rates["agency_code"].map(df["agency_code"].value_counts()).fillna(0).astype(int)
    rates["response_rate_pct"] = (100 * rates["usable"] / rates["invited"]).round(1)

    # 2. Plain average next to weighted average
    w = df["sample_weight"]
    measures = {
        "Average satisfaction (1-5)": df["q1_satisfaction"],
        "Average training rating (1-5)": df["q2_training_rating"],
        "Percent satisfied (4 or 5)": 100 * (df["satisfied"] == "Satisfied"),
    }
    weighted = pd.DataFrame([
        {"measure": name, "unweighted": round(x.mean(), 2),
         "weighted": round(np.average(x, weights=w), 2)}
        for name, x in measures.items()])

    # 3. Does satisfaction differ between agencies?
    crosstab = pd.crosstab(df["agency_code"], df["satisfied"])
    chi2, p, dof, expected = chi2_contingency(crosstab)
    cramers_v = np.sqrt(chi2 / (len(df) * (min(crosstab.shape) - 1)))
    test = pd.DataFrame({
        "item": ["Chi-square", "Degrees of freedom", "p-value", "Cramer's V (size of the link)",
                 "Smallest expected count (want 5+)", "Effective sample size"],
        "value": [round(chi2, 2), dof, "< 0.001" if p < 0.001 else round(p, 3), round(cramers_v, 2),
                  round(expected.min(), 1), round(w.sum() ** 2 / (w ** 2).sum())]})
    crosstab["pct_satisfied"] = (100 * crosstab["Satisfied"] / crosstab.sum(axis=1)).round(1)

    log.info("Run %s analyzed | chi2=%.2f | Cramer's V=%.2f", run_id, chi2, cramers_v)
    return {"clean": df.drop(columns="satisfied"), "rates": rates, "weighted": weighted,
            "crosstab": crosstab.reset_index(), "test": test}