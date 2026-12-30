"""Test our handling of Gemini's reply, and the sample we send. Gemini itself is not called."""
import pandas as pd
import pytest

from common.llm import Reply
from project_b.data import read_month
from project_b.detectors import llm
from project_b.detectors.rules import load_schema
from project_b.injector import PROBLEMS, plant
from project_b.sampling import sample_for_review

MAY = read_month(5)
DAY = MAY[MAY.created_date.str.startswith("2023-05-03")].reset_index(drop=True)


def finding(problem, rows):
    return llm.Finding(problem=problem, columns=["status"], rows=rows, message="", expected="", fix="")


def test_row_numbers_gemini_made_up_are_ignored(monkeypatch):
    reply = Reply(llm.Review(findings=[finding("h", [3, 999_999]), finding("d", [888_888])]), "", 1.0, 0.0)
    monkeypatch.setattr(llm, "ask", lambda *arguments: reply)
    alerts, _ = llm.review(DAY.head(10), load_schema("nyc311"))
    assert [(alert.problem, alert.rows) for alert in alerts] == [("h", [3])]


def test_an_unusable_reply_gives_no_alerts(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda *arguments: Reply(None, "bad reply", 1.0, 0.0))
    assert llm.review(DAY.head(10), load_schema("nyc311"))[0] == []


@pytest.mark.parametrize("problem", PROBLEMS)
def test_the_sample_mixes_bad_and_good_rows(problem):
    planted = plant(DAY, problem, seed=1)
    sample = sample_for_review(planted, bad_rows=8, all_rows=40, seed=1)
    assert len(sample) == 40 and sample.index.is_monotonic_increasing and sample.index.is_unique
    if problem not in "ab":                                 # a and b spoil the whole column
        assert len(set(sample.index) & set(planted.rows)) == 8


def test_copies_are_sent_with_their_originals():
    planted = plant(DAY, "e", seed=1)
    sample = sample_for_review(planted, bad_rows=8, all_rows=40, seed=1)
    assert sample.duplicated(keep=False).sum() >= 16
