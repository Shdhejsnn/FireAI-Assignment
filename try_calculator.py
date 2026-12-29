"""Change the numbers and run: .venv/bin/python try_calculator.py"""
from project_a.engines.calculator import calculate, load_rules
from project_a.explain import explain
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
print(explain(calculate(person, load_rules("fy2024_25"))))
