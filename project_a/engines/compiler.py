"""Version 3, step 1: Gemini turns the law text into Python code, once per tax year.

Run: .venv/bin/python -m project_a.engines.compiler fy2024_25
Then READ the new file in engines/compiled/ and run the tests before using it.
To correct it, write what is wrong in <year>_review.md beside it, and run this again.
"""
import ast
import sys
from pathlib import Path

from pydantic import BaseModel

from common.llm import ask

PROJECT = Path(__file__).parent.parent
COMPILED = PROJECT / "engines" / "compiled"
ALLOWED_IMPORTS = {"decimal"}
FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "input", "getattr", "setattr", "globals", "vars"}

INSTRUCTIONS = """Convert the income-tax law text into one Python module. Follow the law text exactly.

Define compute(person: dict) -> dict. The keys of person, with yearly amounts in whole rupees:
  age, salary (gross, includes basic and hra_received), basic, hra_received, rent_paid,
  city (any capitalisation), parents_are_senior (bool),
  claims (dict, any of: "80C", "80CCD(1B)", "80D_self", "80D_parents", "24(b)"; a missing key means 0)
Return {"old": regime, "new": regime}, where each regime is a dict with:
  "taxable_income": Decimal, "tax": Decimal (final, after cess and rounding),
  "income_steps": list of (label, amount, clause), starting with the full salary, deductions negative,
                  adding up exactly to taxable_income,
  "tax_steps": list of (label, amount, clause) for each slab, rebate (negative), surcharge, cess, rounding,
               adding up exactly to tax.
Use Decimal for all money. Import only from decimal. Write short, plain functions with no other output.
python_lines holds one line of code per item, with its indentation.
"""


class CompiledRules(BaseModel):
    python_lines: list[str]     # one item per line; a single long string lost its line breaks


def compile_law(year: str) -> str:
    message = (PROJECT / "law" / f"{year}.md").read_text()
    review = COMPILED / f"{year}_review.md"
    if review.exists():
        message += "\n\n# Reviewer's corrections to your last version\n" + review.read_text()
    reply = ask("compile_rules", INSTRUCTIONS, message, CompiledRules)
    if reply.data is None:
        raise ValueError(f"Gemini did not return code: {reply.error}")
    code = "\n".join(line.rstrip() for line in reply.data.python_lines) + "\n"
    check_is_safe(code)
    return code


def check_is_safe(code: str) -> None:
    """Refuse code that could do more than arithmetic. This does not replace reading it."""
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            modules = {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            modules = {node.module}
        else:
            modules = set()
        name = getattr(node, "id", "") or getattr(node, "attr", "")
        if modules - ALLOWED_IMPORTS or name in FORBIDDEN_NAMES or name.startswith("__"):
            raise ValueError(f"Unsafe code on line {node.lineno}")


if __name__ == "__main__":
    year = sys.argv[1]
    target = COMPILED / f"{year}.py"
    target.write_text(compile_law(year))
    print(f"Wrote {target}. Read it, then run the tests.")
