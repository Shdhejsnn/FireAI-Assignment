"""Rules that decide: do we know enough to calculate, or must we ask?"""
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from project_a.models import Person
from project_a.parser.facts import CLAIMS, MONEY, Fact

TEXT = yaml.safe_load((Path(__file__).parent / "questions.yaml").read_text())


@dataclass
class Outcome:
    person: Person | None = None                              # set only when nothing needs asking
    questions: dict[str, str] = field(default_factory=dict)   # fact name -> question
    notes: list[str] = field(default_factory=list)            # what we assumed or left out


def decide(facts: list[Fact], doubtful: list[Fact], rules: dict, message: str = "") -> Outcome:
    outcome = Outcome()
    said = {}                                                 # fact name -> values the user gave
    for fact in facts:
        value = read_value(fact, outcome)
        if value is not None:
            said.setdefault(fact.name, []).append(value)
    for fact in doubtful:                                     # Gemini gave no real evidence for these
        if fact.name not in said:
            ask_about(fact.name, outcome)

    ask_about_skipped_topics(message, said, outcome)

    known = {}
    for name, values in said.items():
        if name in CLAIMS:
            known[name] = sum(values)                         # PPF + LIC are separate payments
        elif len(set(values)) == 1:
            known[name] = values[0]
        else:
            shown = " and ".join(f"{v:,}" if isinstance(v, int) else str(v) for v in dict.fromkeys(values))
            outcome.questions[name] = TEXT["conflict"].format(values=shown, question=TEXT["questions"][name])

    for name in needed_facts(known, outcome, rules):
        if name not in known:
            ask_about(name, outcome)
    if not outcome.questions:
        build_person(known, outcome)
    return outcome


def read_value(fact: Fact, outcome: Outcome):
    """Return a yearly amount, age, city or yes/no. Return None if we have to ask."""
    if fact.name == "other_income":
        outcome.notes.append(f"Not included, because we only cover salary: {fact.quote}")
    elif fact.name == "city":
        return read_city(fact)
    elif fact.name == "parents_are_senior":
        return {"yes": True, "no": False}.get((fact.text or "").lower())
    elif fact.name == "age":
        return fact.number
    elif fact.name in MONEY + CLAIMS:
        smallest_yearly = TEXT["yearly_if_at_least"].get(fact.name, 0)
        if fact.number is None or (fact.period == "not_said" and 0 < fact.number < smallest_yearly):
            ask_about(fact.name, outcome)
        elif fact.period == "month":
            return fact.number * 12
        else:
            if fact.period == "not_said" and fact.number:
                outcome.notes.append(f"Taken as a yearly amount: {fact.quote}")
            return fact.number
    return None


def read_city(fact: Fact) -> str | None:
    city = " ".join((fact.text or fact.quote).lower().split())
    if len(city.split()) > TEXT["longest_city_name_in_words"]:
        return None
    return TEXT["city_names"].get(city, city.title())


def ask_about_skipped_topics(message: str, said: dict, outcome: Outcome) -> None:
    """Gemini sometimes leaves out things said without an amount, such as "I pay rent"."""
    user_words = " ".join(line for line in message.splitlines() if not line.startswith("Assistant:"))
    for topic in TEXT["topics"]:
        handled = said.keys() | outcome.questions.keys()
        if re.search(rf"\b({topic['words']})\b", user_words, re.I) and not handled & set(topic["facts"]):
            ask_about(topic["facts"][0], outcome)


def needed_facts(known: dict, outcome: Outcome, rules: dict) -> list[str]:
    """Ask only for facts that can change the answer."""
    needed = ["salary", "age"]
    mentioned = known.keys() | outcome.questions.keys()
    if known.get("rent_paid") != 0 and known.get("hra_received") != 0 and mentioned & {"rent_paid", "hra_received"}:
        needed += ["rent_paid", "hra_received", "basic", "city"]
    if known.get("80D_parents", 0) > rules["claims"]["80D_parents"]["limit"]:
        needed.append("parents_are_senior")
    return needed


def build_person(known: dict, outcome: Outcome) -> None:
    stated = known.keys()
    claims = {name: known[name] for name in CLAIMS if known.get(name)}
    known = {name: value for name, value in known.items() if name not in CLAIMS}
    try:
        outcome.person = Person(**known, claims=claims)
    except ValueError:                                        # e.g. basic is more than the salary
        for name in ("salary", "basic", "hra_received"):
            if name in known:
                ask_about(name, outcome)
        if not outcome.questions:
            ask_about("age", outcome)
        return
    unsaid = [name for name in ["rent_paid", *CLAIMS] if name not in stated]
    if unsaid:
        outcome.notes.append("Not mentioned, so counted as zero: " + ", ".join(unsaid))


def ask_about(name: str, outcome: Outcome) -> None:
    name = "salary" if name == "take_home_or_ctc" else name
    if name in TEXT["questions"]:
        outcome.questions.setdefault(name, TEXT["questions"][name])
