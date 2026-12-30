"""The pipeline's promises about Gemini. A stand-in answers, so Gemini itself is not called."""
import pytest

from common.llm import Reply
from project_b import pipeline as module
from project_b.data import read_month
from project_b.detectors.rules import load_schema
from project_b.injector import PROBLEMS

MAY = read_month(5)
DAY = MAY[MAY.created_date.str.startswith("2023-05-03")].reset_index(drop=True)
WAITING = "A crew will come when parts arrive."


@pytest.fixture(scope="module")
def built():
    return module.Pipeline(load_schema("nyc311"))


@pytest.fixture
def sent(monkeypatch, built):
    """Collect every message sent to Gemini. The stand-in says all work is not finished."""
    messages = []

    def answer(job, instructions, message, answer_type):
        messages.append(message)
        count = message.count("\n") + 1
        verdicts = [module.Verdict(number=n, work="not_finished") for n in [*range(count), 999]]
        return Reply(module.Verdicts(verdicts=verdicts), "", 1.0, 0.001)

    monkeypatch.setattr(module, "ask", answer)
    built.verdicts = {}
    return messages


def with_text(text):
    table = DAY.copy()
    table.loc[0, ["status", "resolution_description"]] = ["Closed", text]
    return table


def test_a_new_text_that_contradicts_the_status_is_flagged_and_paid_for_once(built, sent):
    alerts = built.check(with_text(WAITING)) + built.check(with_text(WAITING))
    assert [0 in alert.rows for alert in alerts if alert.problem == "k"] == [True, True]
    assert "\n".join(sent).count(WAITING) == 1


def test_personal_data_is_flagged_and_never_sent(built, sent):
    alerts = built.check(with_text("Rosa Delgado let the inspector in, cell 917-555-0142."))
    assert [0 in alert.rows for alert in alerts if alert.problem == "l"] == [True]
    assert not any("Delgado" in message or "917-555" in message for message in sent)


def test_every_problem_has_a_checker():
    assert set(load_schema("nyc311")["pipeline"]) == set(PROBLEMS)
