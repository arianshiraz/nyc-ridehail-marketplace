"""Chicago ride-hail (Transportation Network Providers) daily totals for test 4's comparison.

The City of Chicago portal cannot aggregate a month of trips within its time limit (a one-day
query takes about four minutes), so the comparison uses one fixed day per month, the second
Wednesday, January 2022 to December 2024. For each day: trips with positive miles and fare,
and the sums of fare (rounded to $2.50 per trip at source), trip miles, additional charges
and trip seconds. Datasets: 2tdj-ffvb (2022), ukxa-jdd7 (2023), aesv-xzh6 (2024).
Output: data/raw/chicago_tnp/tnp_second_wednesdays_2022_2024.csv (one row per day, with the query URL)
Usage: py -3 code/00b_download_chicago.py   (days already written are skipped)
"""
import calendar
import csv
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "chicago_tnp" / "tnp_second_wednesdays_2022_2024.csv"
DATASETS = {2022: "2tdj-ffvb", 2023: "ukxa-jdd7", 2024: "aesv-xzh6"}


def second_wednesday(y, m):
    wednesdays = [d for d in range(1, calendar.monthrange(y, m)[1] + 1) if date(y, m, d).weekday() == 2]
    return date(y, m, wednesdays[1])


def query(day):
    nxt = day + timedelta(days=1)
    q = ("SELECT count(trip_id) AS n_trips, sum(fare) AS sum_fare, sum(trip_miles) AS sum_miles, "
         "sum(additional_charges) AS sum_additional_charges, sum(trip_seconds) AS sum_seconds "
         f"WHERE trip_miles > 0 AND fare > 0 AND trip_start_timestamp >= '{day}T00:00:00' "
         f"AND trip_start_timestamp < '{nxt}T00:00:00'")
    url = f"https://data.cityofchicago.org/resource/{DATASETS[day.year]}.csv?" + urllib.parse.urlencode({"$query": q})
    for attempt in range(5):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-download/1.0"}),
                                         timeout=900).read().decode()
            return {"day": str(day), "month": day.strftime("%Y-%m"), "dataset": DATASETS[day.year],
                    **next(csv.DictReader(io.StringIO(raw))), "query_url": url}
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            print(f"{day} attempt {attempt + 1} failed: {e}", flush=True)
            time.sleep(120)
    raise SystemExit(f"{day}: all attempts failed")


def main():
    have = set()
    if OUT.exists():
        with open(OUT, encoding="utf-8") as fh:
            have = {r["day"] for r in csv.DictReader(fh)}
    days = [second_wednesday(y, m) for y in DATASETS for m in range(1, 13)]
    new = not OUT.exists()
    with open(OUT, "a", newline="", encoding="utf-8") as fh:
        w = None
        for d in days:
            if str(d) in have:
                continue
            t0 = time.time()
            r = query(d)
            if w is None:
                w = csv.DictWriter(fh, fieldnames=list(r))
                if new:
                    w.writeheader()
            w.writerow(r)
            fh.flush()
            print(d, r["n_trips"], f"{time.time() - t0:.0f} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
