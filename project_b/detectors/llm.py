"""Ask Gemini to review some rows for all 12 problems with one prompt."""
from typing import Literal

import pandas as pd
from pydantic import BaseModel

from common.llm import Reply, ask
from project_b.detectors.base import Alert

INSTRUCTIONS = """You check a batch of data before it reaches a dashboard. Report only real data mistakes of these kinds:
a: a usual column is missing or was renamed (rows: leave empty, it affects all of them)
b: a column's values changed type or format in the whole batch, such as a date sent as a number
c: the date format changes partway through the batch
d: latitude and longitude are swapped
e: a row is an exact copy of another row, including the key (list every copy)
f: a row is a near copy of another row: another key, but only the time or a few letters differ (list both rows)
g: a column that is normally filled, such as status, borough, incident_zip or complaint_type, is blank in several rows
   of the same agency
h: closed before it was created
i: the ZIP code does not belong to the borough
j: the descriptor does not fit the complaint type
k: the resolution text contradicts the status: Closed, but the text says the work has not happened yet; or not
   Closed, but the text says the work was done
l: the resolution text has a private person's name, phone or email (the city's own office contacts are fine)

Data is usually messy but correct. Go through the kinds one at a time and check every row for each. Do not report a row unless you are confident. Most batches have no mistakes.
Give one finding per kind of mistake and list every row number it affects, using the row column.
message: what is wrong, naming the column and one example value. expected: what a correct value looks like.
fix: what a person should do next. Keep each to one short sentence.
"""


class Finding(BaseModel):
    problem: Literal["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l"]
    columns: list[str]
    rows: list[int]
    message: str
    expected: str
    fix: str


class Review(BaseModel):
    findings: list[Finding]


def review(rows: pd.DataFrame, schema: dict) -> tuple[list[Alert], Reply]:
    """Return an alert per kind of mistake Gemini reports, and the reply details."""
    about = schema["llm"]
    message = "\n".join([about["about"], "Usual columns: " + ", ".join(schema["columns"]),
                         "A normal row: " + str(about["normal_row"]), "\nRows to check:",
                         rows.to_csv(sep="|", index_label="row", na_rep="")])
    reply = ask("review_batch", INSTRUCTIONS, message, Review)
    alerts = []
    for finding in reply.data.findings if reply.data else []:
        real_rows = [row for row in finding.rows if row in rows.index]       # ignore row numbers it made up
        if finding.problem == "a":
            real_rows = list(rows.index)
        if real_rows:
            alerts.append(Alert(finding.problem, finding.columns, real_rows, finding.message, finding.expected, finding.fix))
    return alerts, reply
