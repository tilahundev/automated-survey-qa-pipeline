"""Make a pretend survey, then break 50 rows on purpose."""
import numpy as np
import pandas as pd

from config import INVITED_FILE, RAW_FILE

rng = np.random.default_rng(42)  # same seed = same data every time

# agency: (employees, invited, answered, chance of being satisfied)
PLAN = {
    "HLTH": (12000, 500, 240, 0.48),
    "TRAN": (8000, 450, 200, 0.42),
    "HOUS": (3000, 350, 200, 0.60),
    "PARK": (1500, 300, 190, 0.70),
    "LIBR": (500, 200, 170, 0.80),
}

parts = []
for agency, (employees, invited, answered, p) in PLAN.items():
    total = rng.integers(1, 36, answered)
    parts.append(pd.DataFrame({
        "agency_code": agency,
        "tenure_years": (total * rng.uniform(0.2, 1, answered)).astype(int),
        "total_fed_years": total,
        "q1_satisfaction": np.where(rng.random(answered) < p,
                                    rng.integers(4, 6, answered),
                                    rng.integers(1, 4, answered)),
        "q2_training_rating": rng.integers(1, 6, answered),
        "sample_weight": round(employees / answered, 4),
        "submitted_date": pd.Timestamp("2026-09-01")
                          + pd.to_timedelta(rng.integers(0, 30, answered), unit="D"),
    }))

df = pd.concat(parts).sample(frac=1, random_state=42).reset_index(drop=True)
df.insert(0, "respondent_id", [f"R{n:04d}" for n in range(1, len(df) + 1)])
df["submitted_date"] = df["submitted_date"].dt.strftime("%Y-%m-%d")
df = df.astype(str)

# Plant the problems. Each slice is a different group of rows.
df.loc[0:9, "q1_satisfaction"] = ""             # 10 blanks
df.loc[10:14, "tenure_years"] = "five"          #  5 words instead of numbers
df.loc[15:22, "q1_satisfaction"] = "9"          #  8 scores off the scale
df.loc[23:29, ["tenure_years", "total_fed_years"]] = ["20", "10"]  # 7 impossible
df.loc[30:35, "submitted_date"] = "2026-13-45"  #  6 fake dates
df.loc[30, "q2_training_rating"] = "7"          #    one row with TWO problems
df.loc[36:37, "agency_code"] = "XXXX"           #  2 unknown agencies
df.loc[38:41, ["tenure_years", "total_fed_years"]] = ["47", "48"]  # 4 warnings
df = pd.concat([df, df.loc[100:111]])           # 12 people sent twice

RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(RAW_FILE, index=False)
pd.DataFrame([(a, v[0], v[1]) for a, v in PLAN.items()],
             columns=["agency_code", "employees", "invited"]).to_csv(INVITED_FILE, index=False)
print(f"Made {len(df)} rows in {RAW_FILE.name}")