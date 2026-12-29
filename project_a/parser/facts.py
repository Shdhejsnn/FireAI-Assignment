"""One fact the user stated, and the check that they really said it."""
import re
from typing import Literal

from pydantic import BaseModel

MONEY = ["salary", "basic", "hra_received", "rent_paid"]
CLAIMS = ["80C", "80CCD(1B)", "80D_self", "80D_parents", "24(b)"]
UNITS = {"": 1, "k": 1_000, "thousand": 1_000, "hazar": 1_000, "hazaar": 1_000, "l": 100_000, "lac": 100_000,
         "lacs": 100_000, "lakh": 100_000, "lakhs": 100_000, "lpa": 100_000, "cr": 10_000_000, "crore": 10_000_000}
NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(" + "|".join(sorted(filter(None, UNITS), key=len, reverse=True)) + r")?\b", re.I)


PERIOD_WORDS = {"month": re.compile(r"month|mahin|maheen|/\s?m\b|\bp\.?m\b", re.I),
                "year": re.compile(r"year|annual|annum|saal|lpa|/\s?y|\bp\.?a\b", re.I)}


class Fact(BaseModel):
    name: Literal["age", "salary", "take_home_or_ctc", "basic", "hra_received", "rent_paid", "city",
                  "parents_are_senior", "80C", "80CCD(1B)", "80D_self", "80D_parents", "24(b)", "other_income"]
    number: int | None = None       # rupees exactly as said, or the age; null if no amount was given
    text: str | None = None         # city name, or "yes" / "no" for parents_are_senior
    period: Literal["month", "year", "not_said"] = "not_said"
    quote: str                      # the user's exact words
    period_quote: str = ""          # their exact words for the period, which may come later in the chat


def numbers_in(text: str) -> list[int]:
    """'1.5 lakh and 20k' -> [150000, 20000]"""
    return [round(float(digits.replace(",", "")) * UNITS[(unit or "").lower()])
            for digits, unit in NUMBER.findall(text)]


def simplify(text: str) -> str:
    return " ".join(text.lower().split())


def is_backed_by_message(fact: Fact, message: str) -> bool:
    """The quote must be in the message, and any digits in it must match the number."""
    if simplify(fact.quote) not in simplify(message):
        return False
    said = numbers_in(fact.quote)
    return fact.number is None or not said or fact.number in said


def period_said(fact: Fact, message: str) -> str:
    """Trust "month" or "year" only if the user's own words say it."""
    words = PERIOD_WORDS.get(fact.period)
    is_said = simplify(fact.period_quote) in simplify(message)
    return fact.period if words and is_said and words.search(fact.period_quote) else "not_said"
