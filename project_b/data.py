"""Read the saved 2023 complaints. Every value stays text, exactly as New York City published it."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent.parent / "data"
MONTHS = range(1, 13)


def read_month(month: int) -> pd.DataFrame:
    return pd.read_parquet(DATA / f"2023-{month:02d}.parquet")


def pack_months() -> None:
    """Turn the 365 downloaded files into 12 small ones that fit in the repo."""
    for month in MONTHS:
        days = sorted((DATA / "raw").glob(f"2023-{month:02d}-*.csv.gz"))
        table = pd.concat([pd.read_csv(day, dtype="str") for day in days], ignore_index=True)
        table.to_parquet(DATA / f"2023-{month:02d}.parquet", compression="zstd", compression_level=9, index=False)


if __name__ == "__main__":
    pack_months()
