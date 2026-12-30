"""Test rules, statistics and Gemini on all 12 problems. Writes results/project_b.json.

The checks learned from January to June. Here they see July to December, and planted sentences they never saw.
"""
import json
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from multiprocessing import get_context

import pandas as pd

from common.settings import ROOT, SETTINGS
from project_b.data import read_month
from project_b.detectors import llm, rules, statistical
from project_b.injector import PROBLEMS, Planted, plant
from project_b.sampling import sample_for_review, with_twins

OPTIONS = SETTINGS["evaluation_b"]


def read_day(day: str) -> pd.DataFrame:
    month = read_month(int(day[:2]))
    return month[month.created_date.str.startswith(f"2023-{day}")].reset_index(drop=True)


def rows_flagged(alerts, problem: str) -> set[int]:
    return {row for alert in alerts if alert.problem == problem for row in alert.rows}


def rows_caught(planted: Planted, flagged: set[int], shown: set[int]) -> int:
    """How many planted rows were flagged. For copies, flagging either row of the pair counts."""
    if planted.note.startswith("copied") and flagged:
        flagged = set(with_twins(planted.table, list(flagged)))
    return len(shown & flagged)


def clarity(alert, bad_rows: set[int]) -> int:
    """Score an alert from 0 to 5, one point for each thing a person needs."""
    return sum([any(column in alert.message for column in alert.columns),       # names the column
                any(letter.isdigit() or letter == "'" for letter in alert.message),  # gives a number or an example
                bool(alert.expected.strip()),                                   # says what is normal
                bool(alert.fix.strip()),                                        # says what to do
                len(set(alert.rows) & bad_rows) * 2 >= len(alert.rows)])        # at least half its rows are really bad


def summarise(method: str, problem: str, planted_runs: list, clean_runs: list) -> dict:
    """planted_runs: (planted, rows shown, alerts). clean_runs: (rows shown, alerts)."""
    planted_rows = caught = batches = 0
    scores = []
    for planted, shown, alerts in planted_runs:
        bad = set(planted.rows) & shown
        flagged = rows_flagged(alerts, problem)
        hits = rows_caught(planted, flagged, bad)
        planted_rows, caught, batches = planted_rows + len(bad), caught + hits, batches + (hits > 0)
        real = set(with_twins(planted.table, list(bad))) if planted.note.startswith("copied") else bad
        scores += [clarity(alert, real) for alert in alerts if alert.problem == problem and set(alert.rows) & real]
    clean_rows = sum(rows for rows, _ in clean_runs)
    false_rows = [len(rows_flagged(alerts, problem)) for _, alerts in clean_runs]
    return {"method": method, "problem": problem,
            "planted_rows": planted_rows, "caught": caught, "detection_percent": round(100 * caught / planted_rows, 1),
            "batches": len(planted_runs), "batches_with_a_catch": batches,
            "untouched_rows": clean_rows, "flagged_untouched": sum(false_rows),
            "false_alarm_percent": round(100 * sum(false_rows) / clean_rows, 3),
            "untouched_batches": len(clean_runs), "untouched_batches_alerted": sum(rows > 0 for rows in false_rows),
            "clarity_of_5": round(sum(scores) / len(scores), 1) if scores else None}


def score_full_days(method: str, check, days: list) -> list[dict]:
    """Run rules or statistics on every row of every day."""
    started = time.perf_counter()
    clean = [(len(day), check(day)) for day in days]
    seconds = time.perf_counter() - started
    speed = sum(rows for rows, _ in clean) / seconds
    with ProcessPoolExecutor(OPTIONS["workers"], get_context("spawn")) as pool:
        by_day = list(pool.map(partial(plant_and_check, check), days, range(len(days))))
    results = [summarise(method, problem, [day[problem] for day in by_day], clean) for problem in PROBLEMS]
    cost = 1_000_000 / speed / 3600 * OPTIONS["computer_usd_per_hour"]
    return [row | {"rows_per_second": round(speed), "usd_per_million_rows": round(cost, 5)} for row in results]


def plant_and_check(check, day: pd.DataFrame, number: int) -> dict:
    """Plant each problem in one day, and run the checks on it."""
    runs = {}
    for problem in PROBLEMS:
        planted = plant(day, problem, seed=number)
        runs[problem] = planted, set(planted.table.index), check(planted.table)
    return runs


def score_gemini(schema: dict, days: list) -> list[dict]:
    """Gemini sees samples, because sending every row would be too slow and costly."""
    size, bad_rows = OPTIONS["gemini_rows"], OPTIONS["gemini_bad_rows"]
    jobs = [(problem, plant(days[number], problem, seed=number), number)
            for problem in PROBLEMS for number in range(OPTIONS["gemini_days"])]
    jobs += [("untouched", Planted(days[number % len(days)], [], [], "untouched"), number)
             for number in range(OPTIONS["gemini_clean_samples"])]

    def run(job):
        problem, planted, number = job
        sample = sample_for_review(planted, bad_rows, size, seed=number)
        alerts, reply = llm.review(sample, schema)
        return problem, planted, set(sample.index), alerts, reply

    with ThreadPoolExecutor(OPTIONS["workers"]) as pool:
        runs = list(pool.map(run, jobs))
    clean = [(len(shown), alerts) for problem, _, shown, alerts, _ in runs if problem == "untouched"]
    replies = [reply for *_, reply in runs]
    rows = size * len(runs)
    extra = {"rows_per_second": round(rows / sum(reply.seconds for reply in replies), 1),
             "usd_per_million_rows": round(sum(reply.cost_usd for reply in replies) / rows * 1_000_000, 2),
             "unusable_replies": sum(reply.data is None for reply in replies)}
    return [summarise("gemini", problem, [run[1:4] for run in runs if run[0] == problem], clean) | extra
            for problem in PROBLEMS]


def main() -> None:
    schema = rules.load_schema("nyc311")
    days = [read_day(day) for day in OPTIONS["days"]]
    normal = statistical.learn(schema)
    rules.check_batch(days[0], schema)                          # warm up, so learning is not counted as speed
    table = score_full_days("rules", partial(rules.check_batch, schema=schema), days)
    table += score_full_days("statistics", partial(statistical.check_batch, schema=schema, normal=normal), days)
    table += score_gemini(schema, days)
    (ROOT / "results" / "project_b.json").write_text(json.dumps(table, indent=1))
    show(table)


def show(table: list[dict]) -> None:
    print("caught % / flagged on untouched data %")
    for problem, check in PROBLEMS.items():
        cells = [f"{row['detection_percent']:>6} /{row['false_alarm_percent']:>7}" for row in table if row["problem"] == problem]
        print(f"{problem} {check.__name__:27}" + "   ".join(cells))


if __name__ == "__main__":
    main()
