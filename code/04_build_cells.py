"""Build the matching model's inputs (research design, section 4).

1. Trip filter: all HVFHV trips with pickup and drop-off zones in 1-263, positive trip_miles,
   trip_time and base_passenger_fare, excluding trips with access_a_ride_flag = 'Y'
   (MTA paratransit). The flag is blank for part of the records; only 'Y' is excluded.
2. Cells: zone z by 15-minute bin b (naive local timestamps as published).
   d(z,b) = trips requested in bin b (request_datetime) with pickup in z.
   s(z,b) = trips that ended in bin b-1 (dropoff_datetime) with drop-off in z.
   All 52 monthly files are read together, so a request or drop-off recorded in a
   neighbouring month's file is counted in its own bin. Bins from 2021-09-01 00:00 to
   2025-12-31 23:45 are kept; the first bin has no supply because no August 2021 file is used.
3. Travel times: for each period (September to November of 2021, 2023, 2024 and 2025, by
   request_datetime), the median trip_time in minutes of trips from zone i to zone j, with
   the trip count. Pairs with fewer than 20 trips are marked unreachable.

Outputs:
  DERIVED_DIR/cells/month=YYYY-MM/*.parquet   (bin, zone, d, s; cells with d or s > 0)
  data/model_inputs/travel_times_sepnov{year}.csv
  data/inventory/trip_filters.csv   counts removed by each filter, by file
  data/inventory/cell_summary.csv   cells and totals by month (checks only)
DERIVED_DIR defaults to E:/research-data/nyc-ridehail-marketplace/derived.

Usage: py -3 code/04_build_cells.py
"""
import os
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
TRIPS_DIR = Path(os.environ.get("TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
INV = ROOT / "data" / "inventory"
MODEL = ROOT / "data" / "model_inputs"
GLOB = (TRIPS_DIR / "fhvhv_tripdata_*.parquet").as_posix()
PERIOD_YEARS = (2021, 2023, 2024, 2025)
MIN_TRIPS = 20

KEEP = """PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263
          AND trip_miles > 0 AND trip_time > 0 AND base_passenger_fare > 0
          AND coalesce(access_a_ride_flag, '') <> 'Y'"""


def main():
    t0 = time.time()
    tmp = DERIVED / "duckdb_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    INV.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='9GB'; SET threads=8; SET temp_directory='{tmp.as_posix()}'; "
                "SET preserve_insertion_order=false;")
    trips = f"read_parquet('{GLOB}', filename=true, union_by_name=true)"

    # 1. filter counts by file (each criterion counted on its own; a trip can fail several)
    con.execute(f"""
        COPY (
          SELECT regexp_extract(filename, '(\\d{{4}}-\\d{{2}})') AS file_month,
                 count(*) AS rows_in_file,
                 count(*) FILTER (WHERE NOT (PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263)) AS zone_outside_1_263,
                 count(*) FILTER (WHERE NOT trip_miles > 0 OR trip_miles IS NULL) AS miles_not_positive,
                 count(*) FILTER (WHERE NOT trip_time > 0 OR trip_time IS NULL) AS time_not_positive,
                 count(*) FILTER (WHERE NOT base_passenger_fare > 0 OR base_passenger_fare IS NULL) AS fare_not_positive,
                 count(*) FILTER (WHERE access_a_ride_flag = 'Y') AS access_a_ride,
                 count(*) FILTER (WHERE {KEEP}) AS kept
          FROM {trips} GROUP BY 1 ORDER BY 1
        ) TO '{(INV / "trip_filters.csv").as_posix()}' (HEADER, DELIMITER ',')""")
    print(f"filters done {time.time() - t0:.0f} s", flush=True)

    # 2. cells
    cells_dir = DERIVED / "cells"
    con.execute(f"""
        COPY (
          WITH k AS (SELECT request_datetime, dropoff_datetime, PULocationID, DOLocationID
                     FROM {trips} WHERE {KEEP}),
          d AS (SELECT time_bucket(INTERVAL '15 minutes', request_datetime) AS bin,
                       PULocationID AS zone, count(*)::INTEGER AS d
                FROM k GROUP BY ALL),
          s AS (SELECT time_bucket(INTERVAL '15 minutes', dropoff_datetime) + INTERVAL '15 minutes' AS bin,
                       DOLocationID AS zone, count(*)::INTEGER AS s
                FROM k GROUP BY ALL)
          SELECT coalesce(d.bin, s.bin) AS bin, coalesce(d.zone, s.zone)::SMALLINT AS zone,
                 coalesce(d.d, 0) AS d, coalesce(s.s, 0) AS s,
                 strftime(coalesce(d.bin, s.bin), '%Y-%m') AS month
          FROM d FULL OUTER JOIN s ON d.bin = s.bin AND d.zone = s.zone
          WHERE coalesce(d.bin, s.bin) >= TIMESTAMP '2021-09-01'
            AND coalesce(d.bin, s.bin) <  TIMESTAMP '2026-01-01'
        ) TO '{cells_dir.as_posix()}' (FORMAT parquet, PARTITION_BY (month), OVERWRITE_OR_IGNORE, COMPRESSION zstd)""")
    print(f"cells done {time.time() - t0:.0f} s", flush=True)

    cells = f"read_parquet('{(cells_dir / '*' / '*.parquet').as_posix()}', hive_partitioning=true)"
    con.execute(f"""
        COPY (
          SELECT month, count(*) AS cells, count(DISTINCT bin) AS bins, count(DISTINCT zone) AS zones,
                 sum(d) AS total_d, sum(s) AS total_s
          FROM {cells} GROUP BY 1 ORDER BY 1
        ) TO '{(INV / "cell_summary.csv").as_posix()}' (HEADER, DELIMITER ',')""")

    # 3. travel-time matrices
    for y in PERIOD_YEARS:
        out = MODEL / f"travel_times_sepnov{y}.csv"
        con.execute(f"""
            COPY (
              SELECT PULocationID AS origin_zone, DOLocationID AS dest_zone,
                     count(*) AS trips,
                     round(median(trip_time) / 60.0, 3) AS median_minutes,
                     (count(*) >= {MIN_TRIPS})::INTEGER AS reachable
              FROM {trips}
              WHERE {KEEP}
                AND request_datetime >= TIMESTAMP '{y}-09-01'
                AND request_datetime <  TIMESTAMP '{y}-12-01'
              GROUP BY 1, 2 ORDER BY 1, 2
            ) TO '{out.as_posix()}' (HEADER, DELIMITER ',')""")
        print(f"travel times {y} done {time.time() - t0:.0f} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
