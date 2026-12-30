"""Every rule must catch its own planted mistake, using the 'develop' texts and a day from the learning months."""
import pandas as pd
import pytest

from project_b.data import read_month
from project_b.detectors.rules import check_batch, load_schema
from project_b.injector import PROBLEMS, plant

SCHEMA = load_schema("nyc311")
MAY = read_month(5)
DAY = MAY[MAY.created_date.str.startswith("2023-05-03")].reset_index(drop=True)


def flagged(table, problem, schema=SCHEMA):
    return {row for alert in check_batch(table, schema) if alert.problem == problem for row in alert.rows}


@pytest.mark.parametrize("problem", PROBLEMS)
def test_planted_mistakes_are_caught(problem):
    planted = plant(DAY, problem, seed=1, texts="develop")
    assert len(flagged(planted.table, problem) & set(planted.rows)) >= 0.95 * len(planted.rows)


@pytest.mark.parametrize("problem", list("abcdeijl"))
def test_no_alert_on_an_untouched_day(problem):
    assert not flagged(DAY, problem)


@pytest.mark.parametrize("text, is_private", [
    ("Please call 311 or (212) 639-9675.", False),              # the city's own number
    ("The visit was in Staten Island.", False),
    ("Call the tenant on 917-555-0142.", True),
    ("Spoke with Rosa Delgado.", True),
    ("Rosa Delgado let the inspector in.", False),              # a known gap: no clue word before the name
])
def test_private_text(text, is_private):
    table = DAY.head(1).assign(resolution_description=text)
    assert bool(flagged(table, "l")) == is_private


def test_another_customer_needs_only_settings():
    shop = {"columns": ["order", "paid", "shipped"], "rules": [
        {"problem": "h", "check": "date_order", "first": "paid", "second": "shipped", "fix": "Ask the warehouse"}]}
    orders = pd.DataFrame({"order": ["1", "2"], "paid": ["2024-01-05", "2024-01-05"],
                           "shipped": ["2024-01-06", "2024-01-01"]})
    alert, = check_batch(orders, shop)
    assert alert.rows == [1] and alert.message == "1 rows: shipped is before paid"
