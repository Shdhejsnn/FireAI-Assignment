"""Find the real mistakes already in the 2023 data. Writes results/project_b_profile.json.

Each check takes one month of complaints and returns True for every suspicious row.
To look for something new, add a function to CHECKS.
"""
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import pandas as pd

from common.settings import ROOT
from project_b.data import MONTHS, read_month

SHOWN = ["unique_key", "agency", "complaint_type", "descriptor", "created_date", "closed_date", "status",
         "incident_zip", "borough", "resolution_description"]
SAME_PLACE_AND_PROBLEM = ["agency", "complaint_type", "descriptor", "incident_address"]


def when(column: pd.Series) -> pd.Series:
    return pd.to_datetime(column, format="ISO8601")


def closed_before_created(d):
    return when(d.closed_date) < when(d.created_date)


def closed_the_same_second(d):
    return d.closed_date == d.created_date


def closed_without_a_date(d):
    return (d.status == "Closed") & d.closed_date.isna()


def date_but_not_closed(d):
    return (d.status != "Closed") & d.closed_date.notna()


def exact_copy_except_key(d):
    return d.duplicated([column for column in d.columns if column != "unique_key"])


def near_copy_within_5_minutes(d):
    located = d[d.incident_address.notna()]
    located = located.assign(created=when(located.created_date)).sort_values("created")
    gap = located.groupby(SAME_PLACE_AND_PROBLEM, dropna=False).created.diff().dt.total_seconds()
    return gap.between(1, 300).reindex(d.index, fill_value=False)


def zip_in_another_borough(d):
    known = d[d.incident_zip.notna() & (d.borough != "Unspecified")]
    usual = known.groupby("incident_zip").borough.agg(lambda boroughs: boroughs.mode()[0])
    return (d.borough != "Unspecified") & d.incident_zip.isin(usual.index) & (d.incident_zip.map(usual) != d.borough)


def zip_not_five_digits(d):
    return d.incident_zip.notna() & ~d.incident_zip.str.fullmatch(r"\d{5}").fillna(False).astype(bool)


def borough_unspecified(d):
    return d.borough == "Unspecified"


def no_location(d):
    return d.latitude.isna()


def closed_but_text_says_still_open(d):
    return (d.status == "Closed") & contains(d, "still open")


def open_but_text_says_repaired_or_closed(d):
    return (d.status != "Closed") & contains(d, "repaired the problem|has been closed|closed your")


def closed_without_a_resolution(d):
    return (d.status == "Closed") & d.resolution_description.isna()


def garbled_characters(d):
    return contains(d, "[\u00e2\u00c2]")          # an apostrophe or space decoded the wrong way


def phone_or_email_in_text(d):
    return contains(d, r"\d{3}\)?[ .-]\d{3}[ .-]\d{4}|\w@\w")


def type_spelled_two_ways(d):
    hpd = d[d.agency == "HPD"]
    return (hpd.complaint_type != hpd.complaint_type.str.upper()).reindex(d.index, fill_value=False)


def contains(d, pattern: str) -> pd.Series:
    texts = pd.Series(d.resolution_description.dropna().unique())      # few different texts, so this is quick
    return d.resolution_description.isin(texts[texts.str.contains(pattern, case=False)])


CHECKS = [closed_before_created, closed_the_same_second, closed_without_a_date, date_but_not_closed,
          exact_copy_except_key, near_copy_within_5_minutes, zip_in_another_borough, zip_not_five_digits,
          borough_unspecified, no_location, closed_but_text_says_still_open, open_but_text_says_repaired_or_closed,
          closed_without_a_resolution, garbled_characters, phone_or_email_in_text, type_spelled_two_ways]


def check_month(month: int) -> dict:
    d = read_month(month)
    day = d.created_date.str[:10]
    found = {}
    for check in CHECKS:
        bad = check(d).astype(bool)
        found[check.__name__] = {"agencies": Counter(d.agency[bad]), "days": Counter(day[bad]),
                                 "types": Counter(d.complaint_type[bad]),
                                 "examples": json.loads(d.loc[bad, SHOWN].head(1).to_json(orient="records"))}
    return {"rows": len(d), "days": Counter(day), "blank": Counter(d.isna().sum().to_dict()),
            "texts": set(d.resolution_description.dropna()), "found": found}


def main() -> None:
    with ProcessPoolExecutor(4, get_context("spawn")) as pool:
        months = list(pool.map(check_month, MONTHS))
    rows = sum(month["rows"] for month in months)
    days = sum((month["days"] for month in months), Counter())
    report = {"rows": rows,
              "different_resolution_texts": len(set().union(*(month["texts"] for month in months))),
              "blank_values": dict(sum((month["blank"] for month in months), Counter()).most_common()),
              "busiest_days": dict(days.most_common(5)), "problems": {}}
    for check in CHECKS:
        parts = [month["found"][check.__name__] for month in months]
        by_agency, by_day, by_type = (sum((part[key] for part in parts), Counter())
                                      for key in ("agencies", "days", "types"))
        count = sum(by_agency.values())
        report["problems"][check.__name__] = {
            "rows": count, "percent": round(100 * count / rows, 3),
            "by_month": [sum(part["agencies"].values()) for part in parts],
            "top_agencies": dict(by_agency.most_common(3)), "top_types": dict(by_type.most_common(3)),
            "worst_days": dict(by_day.most_common(3)),
            "example": next((part["examples"][0] for part in parts if part["examples"]), None)}
        print(f"{check.__name__:40}{count:>9,}  {by_agency.most_common(2)}")
    (ROOT / "results" / "project_b_profile.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
