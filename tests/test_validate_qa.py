import pandas as pd
import pytest

from validate_qa import find_problems

GOOD = {"csv_line": 2, "respondent_id": "R1", "agency_code": "HLTH", "tenure_years": "3",
        "total_fed_years": "5", "q1_satisfaction": "4", "q2_training_rating": "5",
        "sample_weight": "1.5", "submitted_date": "2026-09-01"}


def rules_for(**changes):
    """Change one good row, then list the rules it breaks."""
    _, problems = find_problems(pd.DataFrame([{**GOOD, **changes}]))
    return list(problems["rule_violated"])


def test_good_row_passes():
    assert rules_for() == []


@pytest.mark.parametrize("changes, rule", [
    ({"q1_satisfaction": ""}, "MISSING"),
    ({"q1_satisfaction": "6"}, "OUT_OF_RANGE"),
    ({"q1_satisfaction": "0"}, "OUT_OF_RANGE"),
    ({"tenure_years": "five"}, "NOT_A_WHOLE_NUMBER"),
    ({"q2_training_rating": "3.5"}, "NOT_A_WHOLE_NUMBER"),
    ({"tenure_years": "9"}, "LOGIC_CONFLICT"),
    ({"submitted_date": "2026-02-30"}, "BAD_DATE"),
    ({"agency_code": "XXXX"}, "UNKNOWN_AGENCY"),
    ({"sample_weight": "-1"}, "BAD_WEIGHT"),
])
def test_each_rule_catches_its_problem(changes, rule):
    assert rules_for(**changes) == [rule]


def test_edges_of_the_scale_are_allowed():
    assert rules_for(q1_satisfaction="1", q2_training_rating="5") == []


def test_duplicate_keeps_the_first_row():
    df = pd.DataFrame([GOOD, {**GOOD, "csv_line": 3}])
    clean, problems = find_problems(df)
    assert list(clean["csv_line"]) == [2]
    assert list(problems["rule_violated"]) == ["DUPLICATE"]


def test_warning_keeps_the_row():
    clean, problems = find_problems(
        pd.DataFrame([{**GOOD, "tenure_years": "47", "total_fed_years": "48"}]))
    assert len(clean) == 1
    assert list(problems["severity"]) == ["WARNING"]