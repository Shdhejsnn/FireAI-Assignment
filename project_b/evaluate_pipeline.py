"""Test the final pipeline on 12 days that were not used to choose the winners. Writes results/project_b_pipeline.json."""
import json
import time
from collections import Counter

from common.settings import ROOT, SETTINGS
from project_b.detectors.rules import load_schema
from project_b.evaluate import OPTIONS, read_day, summarise
from project_b.injector import PROBLEMS, plant
from project_b.pipeline import Pipeline

SHOWN = ["problem", "planted_rows", "caught", "detection_percent", "batches", "batches_with_a_catch",
         "flagged_untouched", "false_alarm_percent", "untouched_batches_alerted", "clarity_of_5"]


def main() -> None:
    days = [read_day(day) for day in OPTIONS["pipeline_days"]]
    pipeline = Pipeline(load_schema("nyc311"))

    started = time.perf_counter()
    clean = [(len(day), pipeline.check(day)) for day in days]           # ordinary days first: the real cost
    computer_seconds = time.perf_counter() - started
    rows = sum(len(day) for day in days)
    gemini = {"requests": pipeline.requests, "texts": len(pipeline.verdicts), "usd": pipeline.cost_usd,
              "seconds": pipeline.seconds}

    runs = {problem: [] for problem in PROBLEMS}
    for number, day in enumerate(days):
        for problem in PROBLEMS:
            planted = plant(day, problem, seed=number)
            runs[problem].append((planted, set(planted.table.index), pipeline.check(planted.table)))
    table = [summarise("pipeline", problem, runs[problem], clean) for problem in PROBLEMS]
    computer_usd = computer_seconds / 3600 * SETTINGS["evaluation_b"]["computer_usd_per_hour"]
    report = {
        "rows": rows,
        "average_detection_percent": round(sum(row["detection_percent"] for row in table) / len(table), 1),
        "rows_flagged_untouched_percent": round(
            100 * sum(len({row for alert in alerts for row in alert.rows}) for _, alerts in clean) / rows, 2),
        "alerts_per_untouched_day": round(sum(len(alerts) for _, alerts in clean) / len(days), 1),
        "alerts_by_problem": dict(sorted(Counter(alert.problem for _, alerts in clean for alert in alerts).items())),
        "gemini_on_untouched_days": {key: round(value, 5) for key, value in gemini.items()},
        "texts_sent_in_all_runs": len(pipeline.verdicts),
        "usd_per_million_rows": round((gemini["usd"] + computer_usd) / rows * 1_000_000, 4),
        "rows_per_second_without_gemini": round(rows / computer_seconds),
        "rows_per_second_with_gemini": round(rows / (computer_seconds + gemini["seconds"])),
        "problems": [{key: row[key] for key in SHOWN} for row in table]}
    (ROOT / "results" / "project_b_pipeline.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({key: value for key, value in report.items() if key != "problems"}, indent=1))
    for row in table:
        print(row["problem"], f"{row['detection_percent']}% caught, {row['false_alarm_percent']}% flagged untouched")


if __name__ == "__main__":
    main()
