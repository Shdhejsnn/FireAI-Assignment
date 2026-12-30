"""The alert that every detector returns, whether it is a rule, statistics or Gemini."""
from dataclasses import dataclass


@dataclass
class Alert:
    problem: str            # the letter of the problem, "a" to "l"
    columns: list[str]      # where to look
    rows: list[int]         # which rows
    message: str            # what is wrong, with an example
    expected: str           # what we should have seen
    fix: str                # what a person should do next
