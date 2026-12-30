"""Each check must flag the bad row and leave the good one alone."""
import pandas as pd
import pytest

from project_b import profile_raw as checks

GOOD = {"unique_key": "1", "agency": "HPD", "complaint_type": "PLUMBING", "descriptor": "TOILET",
        "created_date": "2023-03-01T10:00:00.000", "closed_date": "2023-03-02T10:00:00.000", "status": "Closed",
        "incident_zip": "11235", "incident_address": "1 MAIN STREET", "borough": "BROOKLYN", "latitude": "40.59",
        "resolution_description": "The department inspected the problem."}


@pytest.mark.parametrize("check, change", [
    (checks.closed_before_created, {"closed_date": "2023-02-27T10:00:00.000"}),
    (checks.closed_the_same_second, {"closed_date": GOOD["created_date"]}),
    (checks.closed_without_a_date, {"closed_date": None}),
    (checks.date_but_not_closed, {"status": "Open"}),
    (checks.exact_copy_except_key, {}),
    (checks.near_copy_within_5_minutes, {"created_date": "2023-03-01T10:02:00.000"}),
    (checks.zip_in_another_borough, {"borough": "BRONX"}),
    (checks.zip_not_five_digits, {"incident_zip": "na"}),
    (checks.borough_unspecified, {"borough": "Unspecified"}),
    (checks.no_location, {"latitude": None}),
    (checks.closed_but_text_says_still_open, {"resolution_description": "The original complaint is still open."}),
    (checks.open_but_text_says_repaired_or_closed,
     {"status": "Open", "resolution_description": "We repaired the problem."}),
    (checks.closed_without_a_resolution, {"resolution_description": None}),
    (checks.garbled_characters, {"resolution_description": "Parks\u00e2\u0080\u0099 trees"}),
    (checks.phone_or_email_in_text, {"resolution_description": "Call (212) 639-9675."}),
    (checks.type_spelled_two_ways, {"complaint_type": "Plumbing"}),
])
def test_only_the_bad_row_is_flagged(check, change):
    others = [GOOD | {"unique_key": str(n), "created_date": f"2023-03-01T0{n}:00:00.000"} for n in (2, 3)]
    table = pd.DataFrame([GOOD, *others, GOOD | {"unique_key": "9"} | change])
    assert list(check(table)) == [False, False, False, True]
