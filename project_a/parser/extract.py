"""Gemini lists the facts in the user's message. It does not decide or calculate anything."""
from pydantic import BaseModel

from common.llm import Reply, ask
from common.pii import mask
from project_a.parser.facts import Fact, is_backed_by_message, period_said

INSTRUCTIONS = """List the tax facts a salaried person in India states about themselves. The message may be in
English, Hindi or Hinglish. Report only what is said. Never calculate, assume or fill a gap.

Names to use:
  salary: gross yearly or monthly salary ("package", "LPA" and "I earn" count as salary)
  take_home_or_ctc: only if they say in-hand, take-home, after tax, or CTC
  basic, hra_received: those parts of the salary.   rent_paid: rent they pay
  age.   city: where they live or rent (in text).   parents_are_senior: "yes" or "no" (in text), only if stated
     or if a parent's age is given (senior means 60 or more)
  80C: PPF, EPF, ELSS, LIC, tuition fees, home-loan principal.   80CCD(1B): own extra NPS payment
  80D_self, 80D_parents: health insurance premium.   24(b): home-loan interest on the home they live in
  other_income: capital gains, freelance, business, rent received or other non-salary income

Rules:
- number is in full rupees for the period said: "20k a month" is 20000 with period month (do not multiply
  by 12), and "18 LPA" is 1800000 with period year.
- period is "month" or "year" only if their words say so ("per month", "monthly", "LPA", "saal ka").
  Otherwise it is "not_said", even when you could guess it.
- If an amount is not given or is vague ("some PPF"), set number to null.
- If they give two different values for the same thing, list both. If a later reply answers a question or
  corrects a value, list only the corrected value.
- List each payment once. quote is a short exact copy of the user's words, including the number.
  period_quote is an exact copy of the user's words that give the period, or "" if they never said it.
  Never quote the Assistant.
"""


class FactList(BaseModel):
    facts: list[Fact]


def extract(message: str) -> tuple[list[Fact], list[Fact], Reply]:
    """Return the facts we can trust, the facts not backed by the message, and the reply details."""
    message = mask(message)
    reply = ask("read_facts", INSTRUCTIONS, message, FactList)
    facts = reply.data.facts if reply.data else []
    for fact in facts:
        fact.period = period_said(fact, message)
    trusted = [fact for fact in facts if is_backed_by_message(fact, message)]
    return trusted, [fact for fact in facts if fact not in trusted], reply
