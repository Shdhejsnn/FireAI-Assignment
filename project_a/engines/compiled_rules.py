"""Version 3, step 2: run the code Gemini wrote. No Gemini call happens here."""
from importlib import import_module

from project_a.models import Person, RegimeResult, Step, TaxResult


def calculate(person: Person, year: str) -> TaxResult:
    module = import_module(f"project_a.engines.compiled.{year}")
    answer = module.compute(person.model_dump())
    return TaxResult(old=to_result(answer["old"]), new=to_result(answer["new"]))


def to_result(regime: dict) -> RegimeResult:
    """Convert the generated code's answer into the same shape version 1 returns."""
    def to_steps(steps):
        return [Step(label=label, amount=amount, clause=clause) for label, amount, clause in steps]

    return RegimeResult(taxable_income=regime["taxable_income"], tax=regime["tax"],
                        income_steps=to_steps(regime["income_steps"]), tax_steps=to_steps(regime["tax_steps"]))
