"""Version 1 against 200+ expected answers, and against the official calculator."""
import csv
import json
from pathlib import Path

import pytest

from project_a.engines.calculator import calculate, load_rules
from project_a.models import Person

HERE = Path(__file__).parent
CASES = json.loads((HERE / "cases.json").read_text())
OFFICIAL = [row for row in csv.DictReader((HERE / "official_checks.csv").open()) if row["official_old_tax"]]
RULES = load_rules("fy2024_25")


def test_there_are_at_least_200_different_cases():
    assert len({json.dumps(case["person"], sort_keys=True) for case in CASES}) >= 200


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_matches_expected_answer(case):
    result = calculate(Person(**case["person"]), RULES)
    assert {"old_income": result.old.taxable_income, "old_tax": result.old.tax,
            "new_income": result.new.taxable_income, "new_tax": result.new.tax} == case["expected"]


def official_taxes(row):
    return int(row["official_old_tax"]), int(row["official_new_tax"])


def our_taxes(row):
    case = next(case for case in CASES if case["id"] == row["id"])
    result = calculate(Person(**case["person"]), RULES)
    return result.old.tax, result.new.tax


def test_at_least_30_cases_were_checked_officially():
    assert len(OFFICIAL) >= 30


# Rs 10 apart: the official calculator drops paise at every step and does not round income (s. 288A).
KNOWN_DIFFERENCE = {"small_and_rounding-8": (174590, 76890)}


@pytest.mark.parametrize("row", OFFICIAL, ids=lambda row: row["id"])
def test_matches_official_calculator(row):
    assert our_taxes(row) == KNOWN_DIFFERENCE.get(row["id"], official_taxes(row))
