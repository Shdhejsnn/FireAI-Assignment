"""Version 1 against 200+ expected answers, and against the official calculator."""
import csv
import json
from pathlib import Path

import pytest

from common.settings import SETTINGS
from project_a.engines.calculator import calculate, load_rules
from project_a.models import Person

HERE = Path(__file__).parent
YEARS = SETTINGS["evaluation_a"]["years"]
CASES = {year: json.loads((HERE / f"cases_{year}.json").read_text()) for year in YEARS}
ALL_CASES = [pytest.param(year, case, id=f"{year}-{case['id']}") for year in YEARS for case in CASES[year]]
OFFICIAL = {year: list(csv.DictReader((HERE / f"official_checks_{year}.csv").open())) for year in YEARS}
ALL_OFFICIAL = [pytest.param(year, row, id=f"{year}-{row['id']}") for year in YEARS for row in OFFICIAL[year]]


@pytest.mark.parametrize("year", YEARS)
def test_there_are_at_least_200_different_cases(year):
    assert len({json.dumps(case["person"], sort_keys=True) for case in CASES[year]}) >= 200


@pytest.mark.parametrize("year, case", ALL_CASES)
def test_matches_expected_answer(year, case):
    result = calculate(Person(**case["person"]), load_rules(year))
    assert {"old_income": result.old.taxable_income, "old_tax": result.old.tax,
            "new_income": result.new.taxable_income, "new_tax": result.new.tax} == case["expected"]


def official_taxes(row):
    return int(row["official_old_tax"]), int(row["official_new_tax"])


def our_taxes(year, row):
    case = next(case for case in CASES[year] if case["id"] == row["id"])
    result = calculate(Person(**case["person"]), load_rules(year))
    return result.old.tax, result.new.tax


def test_at_least_30_cases_were_checked_officially():
    assert len(OFFICIAL["fy2024_25"]) >= 30


# Rs 10 apart: the official calculator drops paise at every step and does not round income (s. 288A).
KNOWN_DIFFERENCE = {("fy2024_25", "small_and_rounding-8"): (174590, 76890)}


@pytest.mark.parametrize("year, row", ALL_OFFICIAL)
def test_matches_official_calculator(year, row):
    assert our_taxes(year, row) == KNOWN_DIFFERENCE.get((year, row["id"]), official_taxes(row))
