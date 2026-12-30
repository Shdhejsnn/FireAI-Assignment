"""Download NYC 311 requests created in 2023, one compressed CSV per day.

Safe to re-run: days that are already saved are skipped.
"""
import gzip
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from project_b.data import pack_months

URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
OUT = Path(__file__).parent.parent / "data" / "raw"
COLUMNS = [
    "unique_key", "created_date", "closed_date", "agency", "complaint_type",
    "descriptor", "location_type", "incident_zip", "incident_address", "city",
    "borough", "community_board", "status", "resolution_description",
    "open_data_channel_type", "latitude", "longitude",
]
ROW_LIMIT = 50_000   # a normal day has about 9,000 rows
WORKERS = 4          # parallel requests; kept low to be polite to the server
TIMEOUT = 60         # seconds without data before we give up on a request
ATTEMPTS = 6


def fetch_day(day: date) -> bytes:
    """Return one day's rows as gzip-compressed CSV."""
    query = urllib.parse.urlencode({
        "$select": ",".join(COLUMNS),
        "$where": f"created_date >= '{day}' and created_date < '{day + timedelta(days=1)}'",
        "$limit": ROW_LIMIT,
    })
    request = urllib.request.Request(f"{URL}?{query}", headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        body = response.read()
        is_gzip = response.headers.get("Content-Encoding") == "gzip"
    return body if is_gzip else gzip.compress(body)


def save_day(day: date) -> str:
    target = OUT / f"{day}.csv.gz"
    if target.exists():
        return f"{day} already saved"
    for attempt in range(1, ATTEMPTS + 1):
        try:
            body = fetch_day(day)
            gzip.decompress(body)                 # raises if the file was cut short
            partial = target.with_suffix(".part")
            partial.write_bytes(body)
            partial.rename(target)                # only complete files get the final name
            return f"{day} saved, {len(body):,} bytes"
        except (OSError, EOFError) as error:      # network errors are OSErrors
            time.sleep(2 * attempt)
            message = f"{day} FAILED: {error}"
    return message


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    days = [date(2023, 1, 1) + timedelta(days=n) for n in range(365)]
    with ThreadPoolExecutor(WORKERS) as pool:
        for message in pool.map(save_day, days):
            print(message, flush=True)
    pack_months()
    print(f"{len(list(OUT.glob('*.csv.gz')))} of {len(days)} days saved")


if __name__ == "__main__":
    main()
