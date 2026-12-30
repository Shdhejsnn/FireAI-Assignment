"""Rule checks. Each function below is one kind of check; the settings are in project_b/schemas/."""
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from project_b.data import read_month
from project_b.detectors.base import Alert

SCHEMAS = Path(__file__).parent.parent / "schemas"


def load_schema(customer: str) -> dict:
    return yaml.safe_load((SCHEMAS / f"{customer}.yaml").read_text())


def check_batch(d: pd.DataFrame, schema: dict) -> list[Alert]:
    """Run every rule in the customer's file on one batch."""
    alerts = []
    for rule in schema["rules"]:
        if all(column in d for column in columns_used(rule)):       # a missing column is reported once, by rule a
            alerts += CHECKS[rule["check"]](d, rule, schema)
    return alerts


def columns_used(rule: dict) -> list[str]:
    names = [rule.get(key) for key in ("column", "text", "by", "first", "second")]
    return [name for name in names if name] + rule.get("columns", [])


def make_alert(rule: dict, bad: pd.Series, columns: list[str], message: str, expected: str) -> list[Alert]:
    """Return one alert for all the bad rows, or nothing if there are none."""
    rows = [int(row) for row in bad.index[bad.fillna(False).astype(bool)]]
    if not rows:
        return []
    return [Alert(rule["problem"], columns, rows, f"{len(rows):,} rows: {message}", expected, rule["fix"])]


def missing_column(d, rule, schema):
    extra = [column for column in d if column not in schema["columns"]]
    return [Alert(rule["problem"], [column], list(d.index),
                  f"Column {column} is missing" + (f"; new column {', '.join(extra)} appeared" if extra else ""),
                  f"a column named {column}", rule["fix"])
            for column in schema["columns"] if column not in d]


def pattern(d, rule, schema):
    values = d[rule["column"]]
    bad = values.notna() & ~values.str.fullmatch(rule["pattern"]).fillna(False).astype(bool)
    if "only_if" in rule:
        bad &= values.str.fullmatch(rule["only_if"]).fillna(False).astype(bool)
    example = values[bad].iloc[0] if bad.any() else ""
    return make_alert(rule, bad, [rule["column"]], f"{rule['column']} looks like '{example}'", rule["expected"])


def number_range(d, rule, schema):
    numbers = pd.to_numeric(d[rule["column"]], errors="coerce")
    bad = numbers.notna() & ~numbers.between(rule["low"], rule["high"])
    example = numbers[bad].iloc[0] if bad.any() else ""
    return make_alert(rule, bad, [rule["column"]], f"{rule['column']} is outside the city, such as {example}",
                      f"between {rule['low']} and {rule['high']}")


def same_rows(d, rule, schema):
    compared = [column for column in d if column not in rule["ignore"]]
    if len(compared) < len(d.columns) - len(rule["ignore"]):
        return []
    bad = d.duplicated(compared, keep=False)
    if rule["ignore"]:                                              # exact copies belong to the other rule
        bad &= ~d.duplicated(keep=False)
    but = f" except {' and '.join(rule['ignore'])}" if rule["ignore"] else ""
    return make_alert(rule, bad, rule["ignore"] or ["unique_key"], f"the same as another row{but}", "one row per complaint")


def too_many_blanks(d, rule, schema):
    alerts = []
    for column in rule["columns"]:
        share = d[column].isna().groupby(d[rule["by"]]).mean()
        for group in share.index[share > rule["limit"]]:
            bad = (d[rule["by"]] == group) & d[column].isna()
            alerts += make_alert(rule, bad, [column], f"{column} is blank in {share[group]:.0%} of {group}'s rows",
                                 f"at most {rule['limit']:.0%} blank")
    return alerts


def date_order(d, rule, schema):
    first, second = (pd.to_datetime(d[rule[key]], format="ISO8601", errors="coerce") for key in ("first", "second"))
    return make_alert(rule, second < first, [rule["second"]], f"{rule['second']} is before {rule['first']}",
                      f"{rule['second']} the same as or after {rule['first']}")


def known_pair(d, rule, schema):
    """Flag two known values that were never seen together in the reference months."""
    left, right = rule["columns"]
    known = learned_pairs(left, right, tuple(schema["reference_months"]))
    seen = pd.MultiIndex.from_frame(d[[left, right]]).isin(known)
    both_known = d[left].isin({pair[0] for pair in known}) & d[right].isin({pair[1] for pair in known})
    bad = both_known & ~seen
    example = " with ".join(d.loc[bad, [left, right]].iloc[0]) if bad.any() else ""
    return make_alert(rule, bad, [left, right], f"{left} and {right} do not match, such as {example}",
                      "a pair seen before")


def text_conflict(d, rule, schema):
    is_value = d[rule["column"]] == rule.get("value", rule.get("value_is_not"))
    applies = is_value if "value" in rule else ~is_value & d[rule["column"]].notna()
    bad = applies & find_text(d[rule["text"]], lambda text: re.search(rule["words"], text, re.I))
    example = f"{d[rule['column']][bad].iloc[0]}' but the text says '{d[rule['text']][bad].iloc[0][:90]}" if bad.any() else ""
    return make_alert(rule, bad, [rule["column"], rule["text"]], f"{rule['column']} is '{example}'",
                      "a status and a text that agree")


def private_text(d, rule, schema):
    """Flag phones, emails and names, except those already in the reference months (office contacts)."""
    office = learned_contacts(rule["column"], tuple(rule["patterns"]), tuple(schema["reference_months"]))
    bad = find_text(d[rule["column"]], lambda text: found_in(text, rule["patterns"]) - office)
    return make_alert(rule, bad, [rule["column"]], "the text contains a private phone number, email or name",
                      "no personal data")


def find_text(column: pd.Series, is_bad) -> pd.Series:
    """Judge each different text once. The same few hundred texts repeat all day."""
    return column.isin([text for text in column.dropna().unique() if is_bad(text)])


def found_in(text: str, patterns) -> set[str]:
    return {match for pattern in patterns for match in re.findall(pattern, text)}


@lru_cache
def learned_pairs(left: str, right: str, months: tuple) -> set:
    return set().union(*(read_month(m)[[left, right]].dropna().drop_duplicates().itertuples(index=False, name=None)
                         for m in months))


@lru_cache
def learned_contacts(column: str, patterns: tuple, months: tuple) -> set[str]:
    texts = set().union(*(read_month(m)[column].dropna().unique() for m in months))
    return set().union(*(found_in(text, patterns) for text in texts))


CHECKS = {check.__name__: check for check in (missing_column, pattern, number_range, same_rows, too_many_blanks,
                                              date_order, known_pair, text_conflict, private_text)}
