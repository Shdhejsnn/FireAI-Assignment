"""Change the numbers and run: .venv/bin/python try_calculator.py"""
from project_a.engines.calculator import calculate, load_rules
from project_a.models import Person

person = Person(
    age=28,
    salary=900000,
    basic=400000,
    hra_received=160000,
    rent_paid=144000,
    city="Bengaluru",
    claims={"80C": 100000, "80CCD(1B)": 50000},
)

result = calculate(person, load_rules("fy2024_25"))
for name, regime in [("OLD", result.old), ("NEW", result.new)]:
    print(f"\n{name} REGIME")
    for step in regime.income_steps:
        print(f"  {step.label:32}{step.amount:>14,.2f}   {step.clause}")
    print(f"  {'= Taxable income':32}{regime.taxable_income:>14,.2f}")
    for step in regime.tax_steps:
        print(f"  {step.label:32}{step.amount:>14,.2f}   {step.clause}")
    print(f"  {'= Tax':32}{regime.tax:>14,.2f}")
print(f"\nBetter: {result.better_regime} regime")
