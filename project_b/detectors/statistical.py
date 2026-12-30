"""Statistical checks: learn what is normal from the reference months, then flag what is unusual."""
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from multiprocessing import get_context

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from project_b.data import read_month
from project_b.detectors.base import Alert


@dataclass
class Normal:
    """What the reference months look like."""
    shapes: dict            # column -> how often each shape appears
    values: dict            # column -> its known values (not for shape columns)
    numbers: pd.DataFrame   # column -> mean and std
    blanks: pd.DataFrame    # (agency, column) -> mean and std of the daily blank share
    near: pd.Series         # mean and std of the daily share of near copies
    shortest: pd.Series     # agency -> the shortest normal time to close, in hours
    pairs: dict             # problem -> how common the second value is, given the first
    words: set              # every word ever seen in the texts
    usual_status: set       # (text, is closed) seen together often enough to be normal practice
    status_model: object    # guesses from a text whether the complaint is closed


# ---------- learning ----------

def learn(schema: dict) -> Normal:
    options = schema["statistics"]
    with ProcessPoolExecutor(3, get_context("spawn")) as pool:
        months = list(pool.map(partial(summarise, schema=schema), schema["reference_months"]))

    def join(key):
        return pd.concat([month[key] for month in months])

    numbers, hours, near = join("numbers"), join("hours"), join("near")
    pairs = {}
    for problem, (first, second) in options["pairs"].items():
        counts = join("pairs_" + problem).groupby([first, second]).sum()
        pairs[problem] = counts / counts.groupby(first).transform("sum")
    texts = join("texts").groupby(level=[0, 1]).sum().reset_index(name="rows")
    return Normal(
        shapes={column: share(sum((month["shapes"][column] for month in months), Counter()))
                for column in options["shape_columns"]},
        values={column: set().union(*(month["values"][column] for month in months))
                for column in schema["columns"] if column not in options["shape_columns"]},
        numbers=numbers.agg(["mean", "std"]).T,
        blanks=join("blanks").groupby(level=[0, 1]).agg(["mean", "std"]).fillna(0),
        near=near.agg(["mean", "std"]),
        shortest=hours.groupby(level=0).quantile(options["shortest_time"]),
        pairs=pairs,
        words=set().union(*(words_in(text) for text in texts[options["text"]].unique())),
        usual_status=set(texts[texts["rows"] >= options["usual_rows"]].iloc[:, :2].itertuples(index=False, name=None)),
        status_model=learn_status(texts, options))


def summarise(month: int, schema: dict) -> dict:
    d, options = read_month(month), schema["statistics"]
    day = d[options["dates"][0]].str[:10]
    result = {"shapes": {column: Counter(shape(d[column].dropna()).value_counts().to_dict())
                         for column in options["shape_columns"]},
              "values": {column: set(d[column].dropna().unique()) for column in d
                         if column not in options["shape_columns"]},
              "numbers": d[options["number_columns"]].astype(float),
              "blanks": blank_shares(d, options, day),
              "near": near_copies(d, options).groupby(day).mean(),
              "hours": hours_open(d, options).groupby(d[options["blanks_by"]]).apply(lambda hours: hours.dropna())
                                             .droplevel(1),
              "texts": d.groupby([options["text"], d[options["status"][0]] == options["status"][1]]).size()}
    for problem, columns in options["pairs"].items():
        result["pairs_" + problem] = d.groupby(columns).size()
    return result


def learn_status(texts: pd.DataFrame, options: dict):
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                          LogisticRegression(class_weight="balanced", max_iter=1000))
    return model.fit(texts[options["text"]], texts[options["status"][0]], logisticregression__sample_weight=texts["rows"])


# ---------- small measurements used for learning and for checking ----------

def share(counts: Counter) -> dict:
    return {value: count / counts.total() for value, count in counts.items()}


def shape(values: pd.Series) -> pd.Series:
    """'2023-03-02T10:15' -> '9-9-9A9:9' and '11235.0' -> '9.9'"""
    return values.str.replace(r"\d+", "9", regex=True).str.replace(r"[A-Za-z]+", "A", regex=True)


def words_in(text: str) -> set[str]:
    return set(re.findall(r"[\w@.+-]*\w", text))


def blank_shares(d, options, day) -> pd.Series:
    columns = [column for column in options["blank_columns"] if column in d]
    groups = [d[options["blanks_by"]], day]
    shares = d[columns].isna().groupby(groups).mean()[d.groupby(groups).size() >= options["min_rows"]]
    return shares.stack().droplevel(1)


def near_copies(d, options) -> pd.Series:
    """True when the same problem at the same place was reported moments apart, and almost every column agrees."""
    created = pd.to_datetime(d[options["dates"][0]], format="ISO8601", errors="coerce")
    order = d.assign(created=created).sort_values([*options["same_problem"], "created"])
    before = order.shift()
    compared = [column for column in d if column != options["key"]]
    equal = (order[compared] == before[compared]) | (order[compared].isna() & before[compared].isna())
    close = (order.created - before.created) <= pd.Timedelta(seconds=options["near_seconds"])
    same_problem = (order[options["same_problem"]] == before[options["same_problem"]]).all(axis=1)
    near = same_problem & close & (equal.mean(axis=1) >= options["near_alike"])
    near |= near.shift(-1, fill_value=False)        # flag both rows of the pair
    return near.reindex(d.index) & ~d.duplicated(keep=False)


def hours_open(d, options) -> pd.Series:
    created, closed = (pd.to_datetime(d[column], format="ISO8601", errors="coerce") for column in options["dates"])
    return (closed - created).dt.total_seconds() / 3600


# ---------- checking ----------

def check_batch(d: pd.DataFrame, schema: dict, normal: Normal) -> list[Alert]:
    options, alerts = schema["statistics"], []
    for check, needed in CHECKS.items():
        if needed(options) <= set(d.columns):
            alerts += check(d, schema, normal)
    return alerts


def alert(problem, columns, bad, message, expected, fix) -> list[Alert]:
    rows = [int(row) for row in bad.index[bad]]
    return [Alert(problem, columns, rows, f"{len(rows):,} rows: {message}", expected, fix)] if rows else []


def missing_columns(d, schema, normal):
    """Compare the content of each new column with the missing one, to tell renamed from dropped."""
    alerts = []
    extra = [column for column in d if column not in schema["columns"]]
    for column in (column for column in schema["columns"] if column not in d):
        likeness = {name: looks_like(d[name].dropna(), column, normal) for name in extra}
        best = max(likeness, key=likeness.get, default=None)
        found = (f"was probably renamed to {best}, whose values match {likeness[best]:.0%}"
                 if best and likeness[best] > 0.5 else "is missing and no new column looks like it")
        alerts.append(Alert("a", [column], list(d.index), f"Column {column} {found}", f"a column named {column}",
                            "Rename it back, or ask the sender why it was removed"))
    return alerts


def looks_like(values, column, normal) -> float:
    if column in normal.shapes:                     # dates and numbers: compare the format, not the value
        return shape(values).isin(normal.shapes[column]).mean()
    return values.isin(normal.values[column]).mean()


def odd_shapes(d, schema, normal):
    options, alerts = schema["statistics"], []
    for column in (column for column in options["shape_columns"] if column in d):
        shapes = shape(d[column].dropna())
        odd = shapes.map(normal.shapes[column]).fillna(0) < options["rare_shape"]
        if odd.any():
            whole = odd.mean() > options["whole_column"]
            usual = max(normal.shapes[column], key=normal.shapes[column].get)
            alerts += alert("b" if whole else "c", [column], odd,
                            f"{column} has a new format, such as '{d[column][odd.index[odd][0]]}'"
                            + ("" if whole else f", starting at row {odd.index[odd][0]}"),
                            f"the shape {usual} (9 is a number, A is letters)", "Convert these values to the usual format")
    return alerts


def far_numbers(d, schema, normal):
    options, alerts = schema["statistics"], []
    for column in options["number_columns"]:
        numbers = pd.to_numeric(d[column], errors="coerce")
        distance = ((numbers - normal.numbers["mean"][column]) / normal.numbers["std"][column]).abs()
        bad = distance > options["number_far"]
        alerts += alert("d", [column], bad, f"{column} is far from normal, such as {numbers[bad].max()}",
                        f"about {normal.numbers['mean'][column]:.2f}", "Check whether latitude and longitude are swapped")
    return alerts


def exact_copies(d, schema, normal):
    return alert("e", ["unique_key"], d.duplicated(keep=False), "identical to another row", "no identical rows",
                 "Keep one copy")


def more_near_copies_than_usual(d, schema, normal):
    options = schema["statistics"]
    near = near_copies(d, options)
    if near.mean() <= normal.near["mean"] + options["unusual_day"] * normal.near["std"]:
        return []
    return alert("f", options["same_problem"], near, f"same problem and place within {options['near_seconds']} seconds; "
                 f"that is {near.mean():.1%} of the batch", f"about {normal.near['mean']:.1%} on a normal day",
                 "Check whether complaints were sent twice")


def more_blanks_than_usual(d, schema, normal):
    options, alerts = schema["statistics"], []
    by = options["blanks_by"]
    today = blank_shares(d, options, pd.Series("today", index=d.index))
    usual = normal.blanks.reindex(today.index).dropna()
    limit = usual["mean"] + (options["unusual_day"] * usual["std"]).clip(lower=options["smallest_jump"])
    for group, column in usual.index[today[usual.index] > limit]:
        alerts += alert("g", [column], (d[by] == group) & d[column].isna(),
                        f"{column} is blank in {today[group, column]:.0%} of {group}'s rows",
                        f"about {usual['mean'][group, column]:.0%} for {group}", "Ask this agency why the values stopped")
    return alerts


def closed_too_fast(d, schema, normal):
    options = schema["statistics"]
    shortest = d[options["blanks_by"]].map(normal.shortest)
    return alert("h", options["dates"], hours_open(d, options) < shortest.clip(upper=0),
                 "closed before it was created, and by more than is normal for the agency",
                 "a closed date after the created date", "Correct the closed date with the agency")


def rare_pairs(d, schema, normal):
    options, alerts = schema["statistics"], []
    for problem, (first, second) in options["pairs"].items():
        if not {first, second} <= set(d.columns):
            continue
        common = normal.pairs[problem]
        chance = pd.Series(common.reindex(pd.MultiIndex.from_frame(d[[first, second]])).fillna(0).to_numpy(), d.index)
        known = d[first].isin(common.index.unique(0)) & d[second].isin(common.index.unique(1))
        bad = known & (chance < options["rare_pair"])
        example = " with ".join(d.loc[bad, [first, second]].iloc[0]) if bad.any() else ""
        alerts += alert(problem, [first, second], bad, f"{first} and {second} almost never go together: {example}",
                        "a pair that is common in past data", "Check which of the two values is wrong")
    return alerts


def status_unlike_text(d, schema, normal):
    options = schema["statistics"]
    column, closed = options["status"]
    texts = pd.Series(d[options["text"]].dropna().unique())
    if texts.empty:
        return []
    chance = d[options["text"]].map(dict(zip(texts, normal.status_model.predict_proba(texts)[:, 1])))
    is_closed, sure = d[column] == closed, options["sure_status"]
    bad = (is_closed & (chance < 1 - sure)) | (~is_closed & d[column].notna() & (chance > sure))
    example = f"'{d[column][bad].iloc[0]}' with '{d[options['text']][bad].iloc[0][:90]}'" if bad.any() else ""
    return alert("k", [column, options["text"]], bad, f"the text usually goes with another status: {example}",
                 "a status that fits the text", "Confirm whether the work is finished")


def new_names_and_numbers(d, schema, normal):
    """Texts repeat, so a capitalised word, number or email never seen before may be personal."""
    column = schema["statistics"]["text"]

    def is_new(text):
        return any(word not in normal.words and re.search(r"[A-Z]|\d|@", word) for word in words_in(text))

    bad = d[column].isin([text for text in d[column].dropna().unique() if is_new(text)])
    return alert("l", [column], bad, "the text has a name, number or email never seen before", "a standard text",
                 "Check for personal data")


# Each check, and the columns it cannot work without
CHECKS = {
    missing_columns: lambda o: set(),
    odd_shapes: lambda o: set(),
    far_numbers: lambda o: set(o["number_columns"]),
    exact_copies: lambda o: set(),
    more_near_copies_than_usual: lambda o: {*o["same_problem"], o["dates"][0]},
    more_blanks_than_usual: lambda o: {o["blanks_by"]},
    closed_too_fast: lambda o: {*o["dates"], o["blanks_by"]},
    rare_pairs: lambda o: set(),
    status_unlike_text: lambda o: {o["status"][0], o["text"]},
    new_names_and_numbers: lambda o: {o["text"]},
}
