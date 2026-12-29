"""The shapes of data that every part of Project A shares."""
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

Rupees = Annotated[int, Field(ge=0)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Person(StrictModel):
    """What we know about the user. All amounts are per year."""
    age: int = Field(ge=0, le=120)
    salary: Rupees
    basic: Rupees = 0
    hra_received: Rupees = 0
    rent_paid: Rupees = 0
    city: str = ""
    parents_are_senior: bool = False
    claims: dict[str, Rupees] = {}

    @model_validator(mode="after")
    def parts_fit_inside_salary(self):
        if self.basic + self.hra_received > self.salary:
            raise ValueError("basic + HRA cannot be more than the salary")
        return self


class Step(StrictModel):
    """One line of the calculation, and the law behind it. Deductions are negative."""
    label: str
    amount: Decimal
    clause: str


class RegimeResult(StrictModel):
    taxable_income: Decimal
    tax: Decimal
    income_steps: list[Step]    # these add up to taxable_income
    tax_steps: list[Step]       # these add up to tax


class TaxResult(StrictModel):
    old: RegimeResult
    new: RegimeResult

    @property
    def better_regime(self) -> str:
        return "old" if self.old.tax < self.new.tax else "new"
