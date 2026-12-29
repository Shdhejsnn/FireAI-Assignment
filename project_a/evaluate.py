"""Measure the three calculators on the same cases. Writes results/project_a.json."""
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from common.settings import ROOT, SETTINGS
from project_a.engines import calculator, compiled_rules, llm_query
from project_a.engines.calculator import total
from project_a.models import Person, TaxResult

OPTIONS = SETTINGS["evaluation_a"]
CASES = {year: json.loads((Path(__file__).parent / "tests" / f"cases_{year}.json").read_text())
         for year in OPTIONS["years"]}
# A step is traceable only if its clause names one of these parts of the law
LAW_PARTS = ["17(1)", "16(ia)", "10(13a)", "80c", "80ccd(1b)", "80d", "24(b)", "288a", "288b",
             "115bac", "first schedule", "part iii", "87a", "surcharge", "cess"]


def run_rules(person: Person, year: str, repeat: int = 0):
    rules = load_rules(year)
    started = time.perf_counter()
    result = calculator.calculate(person, rules)
    return result, time.perf_counter() - started, 0.0


def run_gemini(person: Person, year: str, repeat: int = 0):
    result, reply = llm_query.calculate(person, year, repeat)
    return result, reply.seconds, reply.cost_usd


def run_compiled(person: Person, year: str, repeat: int = 0):
    started = time.perf_counter()
    result = compiled_rules.calculate(person, year)
    return result, time.perf_counter() - started, 0.0


load_rules = lru_cache(calculator.load_rules)
VERSIONS = {"1 hand-written rules": run_rules, "2 Gemini every time": run_gemini, "3 Gemini-written code": run_compiled}


def spread(items: list, count: int) -> list:
    """Pick `count` items evenly, so every group of cases is represented."""
    return [items[i * len(items) // count] for i in range(min(count, len(items)))]


def cases_for(run, year: str) -> list:
    if run is not run_gemini:
        return CASES[year]
    return spread([case for case in CASES[year] if case["group"] not in OPTIONS["not_sent_to_gemini"]],
                  OPTIONS["llm_cases"])


def measure(name: str, run, year: str) -> dict:
    is_gemini = run is run_gemini
    cases = cases_for(run, year)
    repeated = spread(cases, OPTIONS["repeat_inputs"])
    if is_gemini and year not in OPTIONS["gemini_repeat_years"]:
        repeated = []
    with ThreadPoolExecutor(OPTIONS["workers"] if is_gemini else 1) as pool:
        answers = list(pool.map(lambda case: run(Person(**case["person"]), year), cases))
        repeats = [list(pool.map(lambda n: run(Person(**case["person"]), year, n)[0], range(OPTIONS["repeats"])))
                   for case in repeated]

    results = [answer[0] for answer in answers]
    seconds = sorted(answer[1] for answer in answers)
    right = [is_right(result, case["expected"]) for result, case in zip(results, cases)]
    return {
        "year": year,
        "version": name,
        "cases": len(cases),
        "right": sum(right),
        "wrong_without_error": sum(not ok and result is not None for ok, result in zip(right, results)),
        "wrong_by_over_100_rupees": sum(result is not None and largest_mistake(result, case["expected"]) > 100
                                        for result, case in zip(results, cases)),
        "wrong_regime_advice": sum(result is not None and result.better_regime != best_regime(case["expected"])
                                   for result, case in zip(results, cases)),
        "repeated_inputs": len(repeated),
        "inputs_with_same_tax_every_time": sum(len({taxes(r) for r in runs}) == 1 for runs in repeats),
        "repeat_runs_right": sum(is_right(r, case["expected"]) for runs, case in zip(repeats, repeated) for r in runs),
        "repeat_runs": sum(len(runs) for runs in repeats),
        "median_ms": round(statistics.median(seconds) * 1000, 3),
        "slowest_5_percent_ms": round(seconds[int(len(seconds) * 0.95)] * 1000, 3),
        "usd_per_1000": round(statistics.mean(answer[2] for answer in answers) * 1000, 4),
        "fully_traceable": sum(is_traceable(result) for result in results),
        "wrong_ids": [case["id"] for ok, case in zip(right, cases) if not ok],
    }


def taxes(result: TaxResult | None):
    return result and (result.old.tax, result.new.tax)


def is_right(result: TaxResult | None, expected: dict) -> bool:
    return taxes(result) == (expected["old_tax"], expected["new_tax"])


def largest_mistake(result: TaxResult, expected: dict) -> int:
    return int(max(abs(result.old.tax - expected["old_tax"]), abs(result.new.tax - expected["new_tax"])))


def best_regime(expected: dict) -> str:
    return "old" if expected["old_tax"] < expected["new_tax"] else "new"


def is_traceable(result: TaxResult | None) -> bool:
    """Every line names a real part of the law, and the lines add up to the totals."""
    if result is None:
        return False
    return all(
        total(regime.income_steps) == regime.taxable_income and total(regime.tax_steps) == regime.tax
        and all(any(part in step.clause.lower() for part in LAW_PARTS)
                for step in regime.income_steps + regime.tax_steps if step.amount)
        for regime in (result.old, result.new))


def main() -> None:
    table = [measure(name, run, year) for year in OPTIONS["years"] for name, run in VERSIONS.items()]
    (ROOT / "results" / "project_a.json").write_text(json.dumps(table, indent=1))
    for row in table:
        print(json.dumps(row, indent=1))


if __name__ == "__main__":
    main()
