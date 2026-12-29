"""Personal data must be hidden, but salaries and place names must survive."""
import pytest

from common.pii import mask


@pytest.mark.parametrize("text, masked", [
    ("call me on 98765 43210", "call me on [PHONE]"),
    ("+91-9876543210", "[PHONE]"),
    ("mail asha.k@example.com now", "mail [EMAIL] now"),
    ("PAN ABCDE1234F", "PAN [PAN]"),
    ("Aadhaar 2345 6789 0123", "Aadhaar [AADHAAR]"),
])
def test_personal_data_is_hidden(text, masked):
    assert mask(text) == masked


@pytest.mark.parametrize("text", ["salary 1200000", "I earn 12,00,000", "BROOKLYN", "rent 20000 in Pune", "80CCD(1B)"])
def test_ordinary_text_is_unchanged(text):
    assert mask(text) == text
