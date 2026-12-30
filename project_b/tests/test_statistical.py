"""Statistics must catch what planted mistakes they can, and stay quiet about what is normal for each agency."""
import pytest

from project_b.data import read_month
from project_b.detectors.rules import load_schema
from project_b.detectors.statistical import check_batch, learn
from project_b.injector import plant

SCHEMA = load_schema("nyc311")
MAY = read_month(5)
DAY = MAY[MAY.created_date.str.startswith("2023-05-03")].reset_index(drop=True)


@pytest.fixture(scope="module")
def normal():
    return learn(SCHEMA)


def alerts_for(table, problem, normal):
    return [alert for alert in check_batch(table, SCHEMA, normal) if alert.problem == problem]


# h and k are weaker on purpose: statistics learned some real mistakes as "normal"
@pytest.mark.parametrize("problem, at_least", [*((letter, 0.9) for letter in "abcdefgijl"), ("h", 0.8), ("k", 0.7)])
def test_planted_mistakes_are_caught(normal, problem, at_least):
    planted = plant(DAY, problem, seed=1, texts="develop")
    caught = {row for alert in alerts_for(planted.table, problem, normal) for row in alert.rows}
    assert len(caught & set(planted.rows)) >= at_least * len(planted.rows)


def test_each_agency_is_compared_with_its_own_past(normal):
    """27% blank ZIPs is an ordinary day for DHS but not for the police."""
    table = DAY.copy()
    for agency in ("DHS", "NYPD"):
        rows = table.index[table.agency == agency]
        table.loc[rows, "incident_zip"] = "11235"
        table.loc[rows[:round(len(rows) * 0.27)], "incident_zip"] = None
    alert, = alerts_for(table, "g", normal)
    assert "NYPD" in alert.message


def test_a_renamed_column_is_recognised_by_its_content(normal):
    alert, = alerts_for(DAY.rename(columns={"borough": "area"}), "a", normal)
    assert "renamed to area" in alert.message
    alert, = alerts_for(DAY.drop(columns="borough"), "a", normal)
    assert "no new column looks like it" in alert.message
