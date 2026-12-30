"""Plant one kind of mistake in a batch of complaints, and remember exactly where.

See an example of each: .venv/bin/python -m project_b.injector
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from common.settings import SETTINGS

OPTIONS = SETTINGS["injector"]
TEXT = yaml.safe_load((Path(__file__).parent / "planted_text.yaml").read_text())
TIME = "%Y-%m-%dT%H:%M:%S.000"


@dataclass
class Planted:
    table: pd.DataFrame     # the spoiled batch
    rows: list[int]         # the answer key: which rows are wrong
    columns: list[str]      # and which columns
    note: str               # what was done


# Each function below gets a copy of the batch (d), a random generator (rng), how many rows to
# spoil (n) and which texts to use. It returns the spoiled table, the rows, the columns and a note.

def renamed_or_dropped_column(d, rng, n, texts):
    column = rng.choice(["complaint_type", "borough", "closed_date", "incident_zip", "status"])
    if rng.random() < 0.5:
        return d.drop(columns=column), list(d.index), [column], f"dropped {column}"
    new_name = rng.choice([column.replace("_", ""), column.title(), column + "_new"])
    if new_name == column:                                              # "status" has no underscore to remove
        new_name = column + "_new"
    return d.rename(columns={column: new_name}), list(d.index), [column], f"renamed {column} to {new_name}"


def type_change(d, rng, n, texts):
    column = rng.choice(["incident_zip", "unique_key", "created_date", "latitude"])
    filled = d.index[d[column].notna()]
    values = d.loc[filled, column]
    if column == "incident_zip":
        new = values + ".0"                                             # 11235 -> 11235.0
    elif column == "unique_key":
        new = "SR-" + values                                            # number -> text
    elif column == "created_date":
        new = (when(values) - pd.Timestamp(0)).dt.total_seconds().astype(int).astype(str)
    else:
        new = values.str[:7] + " N"                                     # 40.5915... -> "40.5915 N"
    d.loc[filled, column] = new
    return d, list(filled), [column], f"{column} now looks like {new.iloc[0]}"


def date_format_switch(d, rng, n, texts):
    rows = d.index[int(len(d) * (1 - OPTIONS["date_switch_share"])):]
    for column in ["created_date", "closed_date"]:
        d.loc[rows, column] = when(d.loc[rows, column]).dt.strftime("%m/%d/%Y %I:%M:%S %p")
    return d, list(rows), ["created_date", "closed_date"], f"new date format from row {rows[0]}"


def swapped_lat_long(d, rng, n, texts):
    rows = pick(d, d.latitude.notna(), rng, n)
    d.loc[rows, ["latitude", "longitude"]] = d.loc[rows, ["longitude", "latitude"]].to_numpy()
    return d, rows, ["latitude", "longitude"], "swapped latitude and longitude"


def exact_duplicates(d, rng, n, texts):
    d, rows = insert(d, d.loc[pick(d, d.unique_key.notna(), rng, n)], rng)
    return d, rows, list(d.columns), "copied whole rows"


def near_duplicates(d, rng, n, texts):
    copies = d.loc[pick(d, d.incident_address.str.len() > 8, rng, n)].copy()
    copies["unique_key"] = [str(90_000_000 + number) for number in rng.choice(9_999_999, len(copies), replace=False)]
    half = len(copies) // 2
    seconds = pd.to_timedelta(rng.integers(5, 180, half), unit="s")
    copies.iloc[:half, copies.columns.get_loc("created_date")] = (
        when(copies.created_date.iloc[:half]) + seconds).dt.strftime(TIME)
    copies.iloc[half:, copies.columns.get_loc("incident_address")] = [
        drop_a_letter(address, rng) for address in copies.incident_address.iloc[half:]]
    d, rows = insert(d, copies, rng)
    return d, rows, ["created_date", "incident_address"], "copied rows with a new key and a small change"


def null_spike(d, rng, n, texts):
    sizes = d.agency.value_counts()
    agency = rng.choice(sorted(sizes.index[sizes >= OPTIONS["null_spike_min_rows"]]))
    column = rng.choice(["incident_zip", "borough", "status", "complaint_type"])
    in_agency = (d.agency == agency) & d[column].notna()
    rows = pick(d, in_agency, rng, round(in_agency.sum() * OPTIONS["null_spike_share"]))
    d.loc[rows, column] = None
    return d, rows, [column], f"blanked {column} for {agency}"


def closed_before_created(d, rng, n, texts):
    rows = pick(d, d.closed_date.notna(), rng, n)
    hours = pd.to_timedelta(rng.integers(1, 240, len(rows)), unit="h")
    d.loc[rows, "closed_date"] = (when(d.loc[rows, "created_date"]) - hours).dt.strftime(TIME)
    return d, rows, ["closed_date"], "moved the closed date before the created date"


def zip_vs_borough(d, rng, n, texts):
    known = d.incident_zip.notna() & (d.borough != "Unspecified")
    rows = pick(d, known, rng, n)
    original = d.loc[known, ["incident_zip", "borough"]].drop_duplicates()
    for row in rows:
        here = original.incident_zip[original.borough == d.borough[row]]
        d.loc[row, "incident_zip"] = rng.choice(original.incident_zip[~original.incident_zip.isin(here)])
    return d, rows, ["incident_zip", "borough"], "used a ZIP from another borough"


def type_vs_descriptor(d, rng, n, texts):
    rows = pick(d, d.descriptor.notna(), rng, n)
    original = d[["complaint_type", "descriptor"]].dropna().drop_duplicates()
    for row in rows:
        this_type = original.descriptor[original.complaint_type == d.complaint_type[row]]
        d.loc[row, "descriptor"] = rng.choice(original.descriptor[~original.descriptor.isin(this_type)])
    return d, rows, ["complaint_type", "descriptor"], "used a descriptor from another complaint type"


def resolution_vs_status(d, rng, n, texts):
    finished = (d.status == "Closed") & d.resolution_description.notna()
    rows = pick(d, finished, rng, n)
    half = len(rows) // 2
    d.loc[rows[:half], "resolution_description"] = rng.choice(TEXT["unfinished"][texts], half)
    says_done = finished & d.resolution_description.str.contains("took action|repaired|removed|has been closed", na=False)
    others = pick(d, says_done & ~d.index.isin(rows), rng, len(rows) - half)
    d.loc[others, "status"] = "Open"
    return d, rows[:half] + others, ["status", "resolution_description"], "made the status and the text disagree"


def personal_data(d, rng, n, texts):
    rows = pick(d, d.resolution_description.notna(), rng, n)
    for row in rows:
        name = str(rng.choice(TEXT["names"][texts]))
        details = {"name": name, "phone": f"{rng.choice([212, 347, 718, 917])}-555-01{rng.integers(0, 100):02d}",
                   "email": name.lower().replace(" ", ".") + "@gmail.com"}
        d.loc[row, "resolution_description"] += " " + str(rng.choice(TEXT["personal"][texts])).format(**details)
    return d, rows, ["resolution_description"], "added a made-up name, phone or email"


PROBLEMS = {"a": renamed_or_dropped_column, "b": type_change, "c": date_format_switch, "d": swapped_lat_long,
            "e": exact_duplicates, "f": near_duplicates, "g": null_spike, "h": closed_before_created,
            "i": zip_vs_borough, "j": type_vs_descriptor, "k": resolution_vs_status, "l": personal_data}


def plant(batch: pd.DataFrame, problem: str, seed: int, rate: float = OPTIONS["rate"], texts: str = "test") -> Planted:
    """The same batch, problem, seed and rate always give the same result."""
    d = batch.reset_index(drop=True)
    rng = np.random.default_rng([seed, ord(problem)])
    table, rows, columns, note = PROBLEMS[problem](d, rng, round(len(d) * rate), texts)
    return Planted(table, sorted(int(row) for row in rows), columns, note)


def when(column: pd.Series) -> pd.Series:
    return pd.to_datetime(column, format="ISO8601")


def pick(d, allowed, rng, n: int) -> list[int]:
    """Choose n different rows where `allowed` is true."""
    choices = d.index[allowed.fillna(False).astype(bool)]
    return [int(row) for row in rng.choice(choices, min(n, len(choices)), replace=False)]


def insert(d, copies, rng):
    """Put the copies at random places, so their position gives nothing away."""
    copies = copies.set_axis(rng.choice(len(d), len(copies), replace=False) + 0.5)
    mixed = pd.concat([d, copies]).sort_index()
    rows = np.flatnonzero(mixed.index % 1 == 0.5)
    return mixed.reset_index(drop=True), list(rows)


def drop_a_letter(text: str, rng) -> str:
    letters = [i for i, letter in enumerate(text) if letter.isalpha()]
    if not letters:
        return text + " APT"
    place = rng.choice(letters)
    return text[:place] + text[place + 1:]


if __name__ == "__main__":
    from project_b.data import read_month
    march = read_month(3)
    day = march[march.created_date.str.startswith("2023-03-02")]
    for letter in PROBLEMS:
        planted = plant(day, letter, seed=1)
        shown = [column for column in planted.columns if column in planted.table][:3]
        print(f"\n{letter}. {planted.note}: {len(planted.rows):,} of {len(planted.table):,} rows")
        print("  ", planted.table.loc[planted.rows[0], shown].to_dict())
