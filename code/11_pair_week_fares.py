"""Zone-pair by week fare panel for test 1 (research design section 5).

From the trip records of January 2024 to December 2025 with the section 4 filter, by company
(HV0003 Uber, HV0005 Lyft), pickup zone, drop-off zone and week (Monday to Sunday, by request time):
  trips, and the sums of base_passenger_fare, driver_pay, and the rider's total before tips
  = base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee
    + cbd_congestion_fee (the last is absent before 2025 and counted as zero).
Output: DERIVED_DIR/pair_week_fares.parquet
"""
import os
from pathlib import Path

import duckdb

DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
TRIPS_DIR = Path(os.environ.get("TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
KEEP = """PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263
          AND trip_miles > 0 AND trip_time > 0 AND base_passenger_fare > 0
          AND coalesce(access_a_ride_flag, '') <> 'Y'"""


def main():
    files = [(TRIPS_DIR / f"fhvhv_tripdata_{y}-{m:02d}.parquet").as_posix()
             for y in (2023, 2024, 2025, ) for m in range(1, 13) if (y, m) >= (2023, 12)]
    con = duckdb.connect()
    con.execute(f"SET memory_limit='9GB'; SET threads=8; SET temp_directory='{(DERIVED / 'duckdb_tmp').as_posix()}';")
    out = DERIVED / "pair_week_fares.parquet"
    con.execute(f"""
        COPY (
          SELECT hvfhs_license_num AS company, PULocationID AS pu, DOLocationID AS dz,
                 date_trunc('week', request_datetime) AS week,
                 count(*) AS trips,
                 sum(base_passenger_fare) AS base_fare,
                 sum(driver_pay) AS driver_pay,
                 sum(base_passenger_fare + coalesce(tolls, 0) + coalesce(bcf, 0) + coalesce(sales_tax, 0)
                     + coalesce(congestion_surcharge, 0) + coalesce(airport_fee, 0)
                     + coalesce(cbd_congestion_fee, 0)) AS rider_total,
                 sum(coalesce(cbd_congestion_fee, 0)) AS cbd_fee
          FROM read_parquet({files}, union_by_name = true)
          WHERE {KEEP} AND hvfhs_license_num IN ('HV0003', 'HV0005')
            AND request_datetime >= TIMESTAMP '2024-01-01' AND request_datetime < TIMESTAMP '2025-12-29'
          GROUP BY ALL
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(con.sql(f"""SELECT company, count(*) AS rows, sum(trips) AS trips, count(DISTINCT (pu, dz)) AS pairs,
                             min(week), max(week) FROM read_parquet('{out.as_posix()}') GROUP BY 1""").df().to_string(index=False))


if __name__ == "__main__":
    main()
