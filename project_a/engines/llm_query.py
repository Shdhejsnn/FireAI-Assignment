"""Version 2: Gemini reads the law text and works out the tax for every request."""
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel

from common.llm import Reply, ask
from project_a.models import Person, RegimeResult, Step, TaxResult

LAW_FOLDER = Path(__file__).parent.parent / "law"

INSTRUCTIONS = """You are an Indian income-tax calculator. Use only the law text below.
Work out the exact tax under the old and the new regime, to the rupee.
income_steps start with the full salary; deductions are negative; they must add up to taxable_income.
tax_steps list the tax on each slab, then any rebate (negative), surcharge, cess and rounding; they must add up to tax.
Each step names the section of the law it uses.

"""


class LlmStep(BaseModel):
    label: str
    amount: float
    clause: str


class LlmRegime(BaseModel):
    income_steps: list[LlmStep]
    taxable_income: float
    tax_steps: list[LlmStep]
    tax: float


class LlmAnswer(BaseModel):
    old: LlmRegime
    new: LlmRegime


def calculate(person: Person, year: str, repeat: int = 0) -> tuple[TaxResult | None, Reply]:
    """Return the tax result (None if Gemini's reply was unusable) and the reply details."""
    law = (LAW_FOLDER / f"{year}.md").read_text()
    reply = ask("tax_query", INSTRUCTIONS + law, person.model_dump_json(), LlmAnswer, repeat)
    if reply.data is None:
        return None, reply
    return TaxResult(old=to_result(reply.data.old), new=to_result(reply.data.new)), reply


def to_result(regime: LlmRegime) -> RegimeResult:
    """Convert Gemini's plain numbers into the same shape version 1 returns."""
    def to_steps(steps):
        return [Step(label=s.label, amount=Decimal(str(s.amount)), clause=s.clause) for s in steps]

    return RegimeResult(taxable_income=Decimal(str(regime.taxable_income)), tax=Decimal(str(regime.tax)),
                        income_steps=to_steps(regime.income_steps), tax_steps=to_steps(regime.tax_steps))
