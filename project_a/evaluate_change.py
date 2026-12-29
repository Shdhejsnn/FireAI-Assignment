"""What if the law changes and nobody updates the system? Writes results/project_a_not_updated.json.

Every version keeps using the OLD year's rules, and is compared with the NEW year's correct answers.
"""
import json
from pathlib import Path

from common.settings import ROOT
from project_a.evaluate import VERSIONS, best_regime, cases_for, is_right, run_gemini
from project_a.models import Person

OLD, NEW = "fy2024_25", "fy2025_26"


def measure(name: str, run) -> dict:
    new_cases = json.loads((Path(__file__).parent / "tests" / f"cases_{NEW}.json").read_text())
    if run is run_gemini:                   # reuse people Gemini has already answered with the old law text
        answered = [case["person"] for case in cases_for(run, OLD)]
        new_cases = [case for case in new_cases if case["person"] in answered]
    row = {"version": name, "cases": len(new_cases), "right": 0, "errors": 0, "wrong_without_error": 0,
           "wrong_regime_advice": 0, "largest_mistake_rupees": 0}
    for case in new_cases:
        expected = case["expected"]
        result = run(Person(**case["person"]), OLD)[0]
        if result is None:
            row["errors"] += 1
        elif is_right(result, expected):
            row["right"] += 1
        else:
            row["wrong_without_error"] += 1
            row["wrong_regime_advice"] += result.better_regime != best_regime(expected)
            mistake = max(abs(result.old.tax - expected["old_tax"]), abs(result.new.tax - expected["new_tax"]))
            row["largest_mistake_rupees"] = max(row["largest_mistake_rupees"], int(mistake))
    return row


def main() -> None:
    table = [measure(name, run) for name, run in VERSIONS.items()]
    (ROOT / "results" / "project_a_not_updated.json").write_text(json.dumps(table, indent=1))
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
