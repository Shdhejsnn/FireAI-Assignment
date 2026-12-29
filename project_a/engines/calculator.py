"""Version 1: hand-written rules. All rates and limits come from rules/*.yaml."""
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

from project_a.models import Person, RegimeResult, Step, TaxResult

RULES_FOLDER = Path(__file__).parent.parent / "rules"


def load_rules(year: str) -> dict:
    """Read one year's settings, e.g. load_rules("fy2024_25")."""
    return yaml.safe_load((RULES_FOLDER / f"{year}.yaml").read_text())


def calculate(person: Person, rules: dict) -> TaxResult:
    unknown = set(person.claims) - set(rules["claims"])
    if unknown:
        raise ValueError(f"Unknown deductions: {sorted(unknown)}")
    return TaxResult(
        old=calculate_regime(person, rules, "old"),
        new=calculate_regime(person, rules, "new"),
    )


def calculate_regime(person: Person, rules: dict, name: str) -> RegimeResult:
    regime = rules["regimes"][name]
    income_steps = get_income_steps(person, rules, regime)
    income = total(income_steps)
    tax_steps = get_tax_steps(person, income, rules, regime)
    return RegimeResult(taxable_income=income, tax=total(tax_steps),
                        income_steps=income_steps, tax_steps=tax_steps)


# ---- Part 1: salary to taxable income ----

def get_income_steps(person: Person, rules: dict, regime: dict) -> list[Step]:
    steps = [Step(label="Salary", amount=person.salary, clause=rules["salary"]["clause"])]

    def subtract(label, amount, clause):
        amount = min(amount, total(steps))          # income cannot go below zero
        if amount > 0:
            steps.append(Step(label=label, amount=-amount, clause=clause))

    if regime["allows_hra"]:
        subtract("HRA exemption", hra_exemption(person, rules["hra"]), rules["hra"]["clause"])
    standard = regime["standard_deduction"]
    subtract("Standard deduction", standard["amount"], standard["clause"])
    for claim_name in regime["allowed_claims"]:
        claim = rules["claims"][claim_name]
        limit = claim_limit(claim, person, rules["senior_age"])
        subtract(claim["label"], min(person.claims.get(claim_name, 0), limit), claim["clause"])

    add_rounding(steps, rules["rounding"]["income_to_nearest"], rules["rounding"]["clause"])
    return steps


def hra_exemption(person: Person, hra: dict) -> Decimal:
    """The smallest of: HRA received, rent minus 10% of basic, 50% or 40% of basic."""
    is_metro = person.city.strip().lower() in hra["metro_cities"]
    city_percent = hra["metro_percent_of_basic"] if is_metro else hra["other_percent_of_basic"]
    return min(
        Decimal(person.hra_received),
        person.rent_paid - percent(hra["rent_minus_percent_of_basic"], person.basic),
        percent(city_percent, person.basic),
    )


def claim_limit(claim: dict, person: Person, senior_age: int) -> int:
    """Some limits are higher when the insured person is a senior citizen."""
    is_senior = {"self": person.age >= senior_age, "parents": person.parents_are_senior}
    if "senior_if" in claim and is_senior[claim["senior_if"]]:
        return claim["senior_limit"]
    return claim["limit"]


# ---- Part 2: taxable income to tax ----

def get_tax_steps(person: Person, income: Decimal, rules: dict, regime: dict) -> list[Step]:
    bands = bands_for_age(person.age, regime["slabs"]["by_age"])
    steps = slab_steps(income, bands, regime["slabs"]["clause"])

    rebate = rebate_amount(total(steps), income, regime["rebate"])
    if rebate > 0:
        steps.append(Step(label="Rebate", amount=-rebate, clause=regime["rebate"]["clause"]))
    surcharge = surcharge_amount(income, bands, regime["surcharge"]["bands"])
    if surcharge > 0:
        steps.append(Step(label="Surcharge", amount=surcharge, clause=regime["surcharge"]["clause"]))
    cess = percent(rules["cess"]["rate"], total(steps))
    if cess > 0:
        steps.append(Step(label="Cess", amount=cess, clause=rules["cess"]["clause"]))

    add_rounding(steps, rules["rounding"]["tax_to_nearest"], rules["rounding"]["clause"])
    return steps


def bands_for_age(age: int, rows: list[dict]) -> list[dict]:
    reached = [row for row in rows if age >= row["from_age"]]
    return max(reached, key=lambda row: row["from_age"])["bands"]


def slab_steps(income: Decimal, bands: list[dict], clause: str = "") -> list[Step]:
    """Tax each slice of income at its own rate."""
    steps, start = [], 0
    for band in bands:
        end = income if band["upto"] is None else min(income, band["upto"])
        if end > start and band["rate"] > 0:
            steps.append(Step(label=f"{band['rate']}% on {end - start:,.0f}",
                              amount=percent(band["rate"], end - start), clause=clause))
        start = max(start, end)
    return steps


def rebate_amount(tax: Decimal, income: Decimal, rebate: dict) -> Decimal:
    extra_income = income - rebate["income_limit"]
    if extra_income <= 0:
        return min(tax, Decimal(rebate["max_amount"]))
    if rebate["marginal_relief"]:
        return max(tax - extra_income, Decimal(0))  # tax may not exceed the extra income
    return Decimal(0)


def surcharge_amount(income: Decimal, bands: list[dict], levels: list[dict]) -> Decimal:
    """Extra tax on very high incomes, limited by marginal relief."""
    crossed = [level for level in levels if income > level["above"]]
    if not crossed:
        return Decimal(0)
    limit = crossed[-1]["above"]
    rate_below = crossed[-2]["rate"] if len(crossed) > 1 else 0

    tax = total(slab_steps(income, bands))
    tax_at_limit = total(slab_steps(Decimal(limit), bands))
    most_allowed = tax_at_limit + percent(rate_below, tax_at_limit) + (income - limit)
    return min(percent(crossed[-1]["rate"], tax), most_allowed - tax)


# ---- Small helpers ----

def total(steps: list[Step]) -> Decimal:
    return sum((step.amount for step in steps), Decimal(0))


def percent(rate, amount) -> Decimal:
    return Decimal(str(rate)) * amount / 100


def add_rounding(steps: list[Step], nearest: int, clause: str) -> None:
    before = total(steps)
    after = (before / nearest).quantize(Decimal(1), ROUND_HALF_UP) * nearest
    if after != before:
        steps.append(Step(label="Rounding", amount=after - before, clause=clause))
