"""Aggregate the matching results to zone-week outcomes (research design, section 4).

Weeks run Monday to Sunday. For zone z and week w, over the 15-minute bins b of the week:
  unmatched_share = sum_b u(z,b) / sum_b d(z,b)            primary outcome of tests 2 and 3
  idle_share      = sum_b v(z,b) / sum_b s(z,b)
  empty_travel    = request-weighted mean of e(z,b), where e(z,b) = empty minutes / matched
                    requests in the bin; bins with no matched request have no e and are left out
  value_request, value_vehicle = request-weighted means of the demand and supply duals
Also kept: the sums of d, s, u, v, matched and empty minutes, the number of bins, and
empty_per_match = sum empty minutes / sum matched (a matched-weighted alternative, not pre-specified).
A week counts as complete if all seven days fall inside the configuration's months.

Observed wait (option --wait): median minutes from request_datetime to pickup_datetime of the
trips requested in zone z in week w, from the trip records with the section 4 filter, as the design
specifies (observed_wait_min). 1.1% of kept trips record the pickup before the request (median gap
8 minutes); an alternative median without them (observed_wait_min_nonneg) and their count are kept.

Usage:
  py -3 code/07_zone_week.py <configuration folder>      e.g. m2023_lam10_within-always
  py -3 code/07_zone_week.py --wait
Output: DERIVED_DIR/zone_week/<configuration>.parquet, DERIVED_DIR/zone_week/observed_wait.parquet
"""
import os
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
TRIPS_DIR = Path(os.environ.get("TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
OUT = DERIVED / "zone_week"
KEEP = """PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263
          AND trip_miles > 0 AND trip_time > 0 AND base_passenger_fare > 0
          AND coalesce(access_a_ride_flag, '') <> 'Y'"""


def zone_week(cfg):
    src = (DERIVED / "match" / cfg / "*" / "*.parquet").as_posix()
    con = duckdb.connect()
    df = con.sql(f"""
        WITH b AS (
          SELECT *, date_trunc('week', bin) AS week,
                 CASE WHEN matched > 0 THEN empty_min / matched END AS e
          FROM read_parquet('{src}', hive_partitioning = true))
        SELECT zone, week, count(*) AS bins_with_activity,
               sum(d) AS d, sum(s) AS s, sum(unmatched) AS u, sum(idle) AS v,
               sum(matched) AS matched, sum(empty_min) AS empty_min,
               sum(unmatched) / nullif(sum(d), 0) AS unmatched_share,
               sum(idle) / nullif(sum(s), 0) AS idle_share,
               sum(d * e) FILTER (WHERE e IS NOT NULL) / nullif(sum(d) FILTER (WHERE e IS NOT NULL), 0) AS empty_travel,
               sum(empty_min) / nullif(sum(matched), 0) AS empty_per_match,
               sum(d * value_request) / nullif(sum(d), 0) AS value_request,
               sum(d * value_vehicle) / nullif(sum(d), 0) AS value_vehicle,
               min(month) AS first_month, max(month) AS last_month
        FROM b GROUP BY zone, week ORDER BY week, zone""").df()
    months = sorted({p.name.split("=")[1] for p in (DERIVED / "match" / cfg).glob("month=*")})
    first = pd.Timestamp(months[0] + "-01")
    end = pd.Timestamp(months[-1] + "-01") + pd.offsets.MonthBegin(1)
    df["complete_week"] = ((df["week"] >= first) & (df["week"] + pd.Timedelta(days=7) <= end)).astype(int)
    df = df.drop(columns=["first_month", "last_month"])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / f"{cfg}.parquet", index=False)
    print(f"{cfg}: {len(df)} zone-weeks, {df['week'].nunique()} weeks "
          f"({df.loc[df.complete_week == 1, 'week'].nunique()} complete), months {months[0]} to {months[-1]}")
    return df


def observed_wait():
    glob = (TRIPS_DIR / "fhvhv_tripdata_*.parquet").as_posix()
    tmp = DERIVED / "duckdb_tmp"
    con = duckdb.connect()
    con.execute(f"SET memory_limit='9GB'; SET threads=6; SET temp_directory='{tmp.as_posix()}';")
    OUT.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        COPY (
          SELECT PULocationID AS zone, date_trunc('week', request_datetime) AS week, count(*) AS trips,
                 median(date_diff('second', request_datetime, pickup_datetime)) / 60.0 AS observed_wait_min,
                 count(*) FILTER (WHERE pickup_datetime < request_datetime) AS trips_pickup_before_request,
                 median(date_diff('second', request_datetime, pickup_datetime))
                   FILTER (WHERE pickup_datetime >= request_datetime) / 60.0 AS observed_wait_min_nonneg
          FROM read_parquet('{glob}', union_by_name = true)
          WHERE {KEEP}
          GROUP BY 1, 2 ORDER BY 2, 1
        ) TO '{(OUT / "observed_wait.parquet").as_posix()}' (FORMAT parquet)""")
    print("observed wait written")


if __name__ == "__main__":
    if sys.argv[1] == "--wait":
        observed_wait()
    else:
        zone_week(sys.argv[1])
