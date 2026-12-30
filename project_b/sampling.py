"""Choose the few rows Gemini sees. It is too slow and costly to send every row of every batch."""
import numpy as np
import pandas as pd

from project_b.injector import Planted


def sample_for_review(planted: Planted, bad_rows: int, all_rows: int, seed: int) -> pd.DataFrame:
    """Return up to `bad_rows` planted rows mixed with untouched ones, in their original order.

    Copies are sent together with the row they were copied from, or nobody could spot them.
    """
    rng = np.random.default_rng(seed)
    table = planted.table
    bad = rng.choice(planted.rows, min(bad_rows, len(planted.rows)), replace=False) if planted.rows else np.array([], int)
    if planted.note.startswith("copied"):
        same = ["complaint_type", "descriptor", "latitude", "closed_date"]
        twins = table.index[pd.MultiIndex.from_frame(table[same]).isin(pd.MultiIndex.from_frame(table.loc[bad, same]))]
        bad = np.union1d(bad, twins)[:all_rows]
    others = table.index.difference(planted.rows if len(planted.rows) < len(table) else bad).difference(bad)
    return table.loc[np.sort(np.concatenate([bad, rng.choice(others, all_rows - len(bad), replace=False)]))]
