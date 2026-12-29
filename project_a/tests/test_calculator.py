"""Problems solved by hand, checked against version 1."""
import pytest

from project_a.engines.calculator import calculate, load_rules, total
from project_a.models import Person

RULES = load_rules("fy2024_25")

PUNE = Person(age=30, salary=1200000, basic=600000, hra_received=240000,
              rent_paid=240000, city="Pune", claims={"80C": 150000})
MUMBAI = Person(age=30, salary=1000000, basic=500000, hra_received=200000,
                rent_paid=180000, city="Mumbai", claims={"80C": 150000})
BENGALURU = Person(age=28, salary=900000, basic=400000, hra_received=160000,
                   rent_paid=144000, city="Bengaluru",
                   claims={"80C": 100000, "80CCD(1B)": 50000})


@pytest.mark.parametrize("person, old_tax, new_tax, better", [
    (PUNE, 79560, 71500, "new"),
    (MUMBAI, 48360, 44200, "new"),
    (BENGALURU, 32970, 33800, "old"),   # 32,968 before rounding to the nearest 10
])
def test_hand_solved_problems(person, old_tax, new_tax, better):
    result = calculate(person, RULES)
    assert (result.old.tax, result.new.tax) == (old_tax, new_tax)
    assert result.better_regime == better


@pytest.mark.parametrize("salary, new_tax", [
    (775000, 0),         # taxable 7,00,000: full rebate
    (785000, 10400),     # taxable 7,10,000: marginal relief, 10,000 + cess
    (5085000, 1248000),  # taxable 50,10,000: surcharge with marginal relief
])
def test_rebate_and_surcharge_in_new_regime(salary, new_tax):
    assert calculate(Person(age=30, salary=salary), RULES).new.tax == new_tax


def test_senior_gets_higher_health_insurance_limit():
    senior = Person(age=65, salary=900000, claims={"80D_self": 40000})
    younger = Person(age=40, salary=900000, claims={"80D_self": 40000})
    assert calculate(senior, RULES).old.taxable_income == 810000    # 40,000 allowed
    assert calculate(younger, RULES).old.taxable_income == 825000   # only 25,000 allowed


def test_every_rupee_is_explained():
    for person in (PUNE, MUMBAI, BENGALURU):
        result = calculate(person, RULES)
        for regime in (result.old, result.new):
            assert total(regime.income_steps) == regime.taxable_income
            assert total(regime.tax_steps) == regime.tax
            assert all(step.clause for step in regime.income_steps + regime.tax_steps)


def test_unknown_deduction_is_an_error():
    with pytest.raises(ValueError):
        calculate(Person(age=30, salary=900000, claims={"80Z": 5000}), RULES)
