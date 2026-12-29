"""Version 3: the code Gemini wrote must pass every case before it may be used."""
import pytest

from project_a.engines.calculator import total
from project_a.engines.compiled_rules import calculate
from project_a.engines.compiler import check_is_safe
from project_a.models import Person
from project_a.tests.test_cases import ALL_CASES


@pytest.mark.parametrize("year, case", ALL_CASES)
def test_generated_code_matches_expected_answer(year, case):
    result = calculate(Person(**case["person"]), year)
    assert {"old_income": result.old.taxable_income, "old_tax": result.old.tax,
            "new_income": result.new.taxable_income, "new_tax": result.new.tax} == case["expected"]
    for regime in (result.old, result.new):
        assert total(regime.income_steps) == regime.taxable_income
        assert total(regime.tax_steps) == regime.tax


@pytest.mark.parametrize("code", [
    "import os",
    "from subprocess import run",
    "open('x', 'w')",
    "().__class__",
])
def test_unsafe_code_is_refused(code):
    with pytest.raises(ValueError):
        check_is_safe(code)
