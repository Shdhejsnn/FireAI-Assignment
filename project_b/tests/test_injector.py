"""The answer key must be exactly right, or every later score is wrong."""
import pandas as pd
import pytest

from project_b.data import read_month
from project_b.injector import PROBLEMS, plant, when

MARCH = read_month(3)
DAY = MARCH[MARCH.created_date.str.startswith("2023-03-02")].reset_index(drop=True)
CHANGES_VALUES = sorted(set(PROBLEMS) - set("aef"))         # a changes columns; e and f add rows
BY_RATE = sorted(set(PROBLEMS) - set("abcg"))


@pytest.mark.parametrize("problem", CHANGES_VALUES)
def test_the_key_lists_exactly_the_changed_rows(problem):
    planted = plant(DAY, problem, seed=1)
    same = (planted.table == DAY) | (planted.table.isna() & DAY.isna())
    assert list(DAY.index[~same.all(axis=1)]) == planted.rows
    assert set(DAY.columns[~same.all()]) <= set(planted.columns)


@pytest.mark.parametrize("problem", ["e", "f"])
def test_removing_the_copies_gives_the_original(problem):
    planted = plant(DAY, problem, seed=1)
    pd.testing.assert_frame_equal(planted.table.drop(planted.rows).reset_index(drop=True), DAY)


@pytest.mark.parametrize("problem", BY_RATE)
@pytest.mark.parametrize("rate", [0.01, 0.05])
def test_the_rate_is_respected(problem, rate):
    assert len(plant(DAY, problem, seed=1, rate=rate).rows) == round(len(DAY) * rate)


@pytest.mark.parametrize("problem", PROBLEMS)
def test_same_seed_same_result(problem):
    first, second = plant(DAY, problem, seed=7), plant(DAY, problem, seed=7)
    assert first.rows == second.rows
    pd.testing.assert_frame_equal(first.table, second.table)


@pytest.mark.parametrize("seed", range(30))
def test_a_column_really_goes_missing(seed):
    planted = plant(DAY, "a", seed)
    assert planted.columns[0] in DAY and planted.columns[0] not in planted.table


def test_planted_rows_are_really_wrong():
    h = plant(DAY, "h", seed=1)
    assert (when(h.table.closed_date) < when(h.table.created_date))[h.rows].all()


@pytest.mark.parametrize("problem, columns", [("i", ["incident_zip", "borough"]),
                                              ("j", ["complaint_type", "descriptor"])])
def test_planted_pairs_never_occur_in_the_real_batch(problem, columns):
    planted = plant(DAY, problem, seed=1)
    real = set(DAY[columns].itertuples(index=False, name=None))
    assert not real & set(planted.table.loc[planted.rows, columns].itertuples(index=False, name=None))
