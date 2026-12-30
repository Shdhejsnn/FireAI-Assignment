"""The final checker: rules and statistics on every row, Gemini only on texts used in a new way.

Try it on one day: .venv/bin/python -m project_b.pipeline 10-03
"""
import sys
from typing import Literal

import pandas as pd
from pydantic import BaseModel

from common.llm import ask
from project_b.data import read_month
from project_b.detectors import rules, statistical
from project_b.detectors.base import Alert

INSTRUCTIONS = """Each numbered text explains what a city department did about one resident's complaint.
For each text choose:
finished: the department did its part. It inspected, fixed, found nothing, took action, referred the complaint to
  someone else, cannot help, called it a duplicate, or explains what will happen under a long-term program.
not_finished: nothing has been done yet for this complaint. It is waiting, scheduled, queued, or still being looked into.
unclear: the text does not say, such as "see our website".
Answer for every number.
"""


class Verdict(BaseModel):
    number: int
    work: Literal["finished", "not_finished", "unclear"]


class Verdicts(BaseModel):
    verdicts: list[Verdict]


class Pipeline:
    def __init__(self, schema: dict):
        self.schema = schema
        self.normal = statistical.learn(schema)
        self.verdicts = {}              # text -> verdict, so each text is paid for once
        self.cost_usd = 0.0
        self.seconds = 0.0              # time spent waiting for Gemini
        self.requests = 0

    def check(self, d: pd.DataFrame) -> list[Alert]:
        chosen = self.schema["pipeline"]
        alerts = [alert for alert in rules.check_batch(d, self.schema) if chosen[alert.problem] == "rules"]
        alerts += [alert for alert in statistical.check_batch(d, self.schema, self.normal)
                   if chosen[alert.problem] == "statistics"]
        personal = {row for alert in alerts if alert.problem == "l" for row in alert.rows}
        return sorted(alerts + self.check_status(d.drop(index=personal)), key=lambda alert: alert.problem)

    def check_status(self, d: pd.DataFrame) -> list[Alert]:
        judge = self.schema["judge"]
        text, status = judge["text"], judge["status"]
        if not {text, status} <= set(d.columns):
            return []
        closed = d[status] == judge["finished"]
        usual = pd.Series([pair in self.normal.usual_status for pair in zip(d[text], closed)], d.index)
        new = d[text].notna() & d[status].notna() & ~usual
        self.judge_new_texts(sorted(set(d[text][new]) - self.verdicts.keys()))
        work = d[text].map(self.verdicts)
        bad = new & ((closed & (work == "not_finished")) | (~closed & (work == "finished")))
        if not bad.any():
            return []
        first = d[bad].iloc[0]
        return [Alert("k", [status, text], [int(row) for row in d.index[bad]],
                      f"{bad.sum():,} rows: {status} is '{first[status]}' but the text says '{first[text][:90]}'",
                      "a status and a text that agree", "Confirm whether the work is finished")]

    def judge_new_texts(self, texts: list[str]) -> None:
        size = self.schema["judge"]["texts_per_request"]
        for start in range(0, len(texts), size):
            group = texts[start:start + size]
            reply = ask("judge_text", INSTRUCTIONS, "\n".join(f"{n}. {text}" for n, text in enumerate(group)), Verdicts)
            self.cost_usd += reply.cost_usd
            self.seconds += reply.seconds
            self.requests += 1
            for verdict in reply.data.verdicts if reply.data else []:
                if 0 <= verdict.number < len(group):
                    self.verdicts[group[verdict.number]] = verdict.work


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "10-03"
    month = read_month(int(day[:2]))
    batch = month[month.created_date.str.startswith(f"2023-{day}")].reset_index(drop=True)
    print(f"{len(batch):,} complaints on 2023-{day}")
    for alert in Pipeline(rules.load_schema("nyc311")).check(batch):
        print(f"\n[{alert.problem}] {alert.message}\n    Expected: {alert.expected}\n    Next step: {alert.fix}")
