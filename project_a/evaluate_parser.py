"""Compare the Gemini reader with a simple keyword reader. Writes results/project_a_reader.json."""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.settings import ROOT, SETTINGS
from project_a.engines.calculator import load_rules
from project_a.models import Person
from project_a.parser import extract, regex_parser
from project_a.parser.validate import Outcome, decide

TESTS = Path(__file__).parent / "tests"
RULES = load_rules("fy2024_25")


def read_with_gemini(text: str):
    facts, doubtful, reply = extract.extract(text)
    return decide(facts, doubtful, RULES, text), reply.seconds, reply.cost_usd


def read_with_keywords(text: str):
    return decide(regex_parser.extract(text), [], RULES, text), 0.0, 0.0


def grade(outcome: Outcome, wanted: dict) -> str:
    if "person" in wanted:
        if outcome.person is None:
            return "asked when not needed"
        return "right facts" if outcome.person == Person(**wanted["person"]) else "wrong facts"
    if outcome.person:
        return "guessed"
    asked, expected = set(outcome.questions), set(wanted["ask"])
    return "right question" if asked == expected else "right question plus extra" if expected < asked else "wrong question"


def measure(reader, file_name: str) -> dict:
    messages = json.loads((TESTS / f"{file_name}.json").read_text())
    with ThreadPoolExecutor(SETTINGS["evaluation_a"]["workers"]) as pool:
        answers = list(pool.map(lambda message: reader(message["text"]), messages))
    grades = Counter(grade(answer[0], message) for answer, message in zip(answers, messages))
    return {"messages": len(messages), "right": grades["right facts"] + grades["right question"], "grades": dict(grades),
            "average_seconds": round(sum(a[1] for a in answers) / len(answers), 2),
            "usd_per_1000": round(sum(a[2] for a in answers) / len(answers) * 1000, 4)}


def main() -> None:
    table = {f"{name}, {file_name}": measure(reader, file_name)
             for name, reader in [("Gemini", read_with_gemini), ("keywords", read_with_keywords)]
             for file_name in ("descriptions", "descriptions_fresh")}
    (ROOT / "results" / "project_a_reader.json").write_text(json.dumps(table, indent=1))
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
