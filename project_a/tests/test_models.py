"""Bad input must be rejected with an error, never silently accepted."""
import pytest
from pydantic import ValidationError

from project_a.models import Person


def test_a_normal_person_is_accepted():
    person = Person(age=28, salary=900000, claims={"80C": 100000})
    assert person.claims["80C"] == 100000


@pytest.mark.parametrize("bad_input", [
    {"age": 28, "salary": -5},                      # negative money
    {"age": 28, "salry": 900000},                   # misspelled field
    {"age": 28},                                    # salary missing
    {"age": 28, "salary": 900000, "basic": 950000}, # basic above salary
])
def test_bad_input_is_rejected(bad_input):
    with pytest.raises(ValidationError):
        Person(**bad_input)
