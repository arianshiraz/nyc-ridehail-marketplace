"""Question 3 (secondary): prices and the value of supply (research design section 5).

For each pickup zone and 15-minute request bin of 2024 (the pre-fee year):
  y = log of the trip-weighted mean base fare per mile = log( mean over trips of fare_i / miles_i )
  x = the demand dual of the matching model (value_request; main configuration, 2023 travel times)
  y = a(zone) + h(hour of week) + b x + e,   prediction b > 0.
Unweighted (no weights are specified), errors clustered by zone, wild cluster restricted bootstrap
(Webb weights, 9,999 draws, seed 20261117). Zone effects are nested in the zone clusters, so the
pair-effects routine of code/inference.py applies with zone as the 'pair' and hour of week as 'week'.
Check, not pre-specified: y = log(sum fare / sum miles) for the same cells.
Trips: section 4 filter, Uber and Lyft and any other high-volume company, requested in 2024.
Output: DERIVED_DIR/zone_bin_fares_2024.parquet, output/tables/q3_main.csv
"""
import importlib.util
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
TRIPS_DIR = Path(os.environ.get("TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
TAB = ROOT / "output" / "tables"
spec = importlib.util.spec_from_file_location("inference", HERE / "inference.py")
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)
KEEP = """PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263
          AND trip_miles > 0 AND trip_time > 0 AND base_passenger_fare > 0
          AND coalesce(access_a_ride_flag, '') <> 'Y'"""
CFG = "m2023_lam10_within-always"


def build():
    out = DERIVED / "zone_bin_fares_2024.parquet"
    if out.exists():
        return out
    files = [(TRIPS_DIR / f"fhvhv_tripdata_{y}-{m:02d}.parquet").as_posix()
             for y, m in [(2023, 12)] + [(2024, k) for k in range(1, 13)] + [(2025, 1)]]
    con = duckdb.connect()
    con.execute(f"SET memory_limit='9GB'; SET threads=8; SET temp_directory='{(DERIVED / 'duckdb_tmp').as_posix()}';")
    con.execute(f"""
        COPY (
          SELECT PULocationID AS zone, time_bucket(INTERVAL '15 minutes', request_datetime) AS bin,
                 count(*) AS trips, avg(base_passenger_fare / trip_miles) AS mean_fare_per_mile,
                 sum(base_passenger_fare) AS fare, sum(trip_miles) AS miles
          FROM read_parquet({files}, union_by_name = true)
          WHERE {KEEP} AND request_datetime >= TIMESTAMP '2024-01-01' AND request_datetime < TIMESTAMP '2025-01-01'
          GROUP BY ALL
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    return out


def main():
    fares = pd.read_parquet(build())
    src = (DERIVED / "match" / CFG / "*" / "*.parquet").as_posix()
    duals = duckdb.sql(f"""SELECT bin, zone, value_request FROM read_parquet('{src}', hive_partitioning = true)
                           WHERE bin >= TIMESTAMP '2024-01-01' AND bin < TIMESTAMP '2025-01-01' AND d > 0""").df()
    d = fares.merge(duals, on=["zone", "bin"], how="inner")
    d["how"] = d["bin"].dt.dayofweek * 24 + d["bin"].dt.hour
    rows = []
    for label, y in [("main: log trip-weighted mean fare per mile", np.log(d["mean_fare_per_mile"])),
                     ("check (not pre-specified): log total fare / total miles", np.log(d["fare"] / d["miles"]))]:
        r = I.fe_pairs(y.to_numpy(), d["value_request"].to_numpy(), np.ones(len(d)), d["zone"].to_numpy(),
                       d["how"].to_numpy(), d["zone"].to_numpy())
        r.update({"label": label, "mean_y": float(y.mean()), "sd_x": float(d["value_request"].std()),
                  "mean_x": float(d["value_request"].mean()), "cells": len(d),
                  "share_x_at_1": float((d["value_request"] > 0.999).mean()),
                  "share_x_at_0": float((d["value_request"] < 0.001).mean())})
        r["effect_of_1sd_x_pct"] = 100 * (np.exp(r["coef"] * r["sd_x"]) - 1)
        rows.append(r)
        print(label, {k: round(r[k], 5) if isinstance(r[k], float) else r[k]
                      for k in ("coef", "se_cluster", "p_t", "p_wcr_boot", "cells", "effect_of_1sd_x_pct")}, flush=True)
    pd.DataFrame(rows).to_csv(TAB / "q3_main.csv", index=False, float_format="%.6g")
    # distribution of the dual across cells (descriptive)
    q = d["value_request"].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).rename("value_request")
    q.to_csv(TAB / "q3_dual_quantiles.csv", float_format="%.4f")
    print(q.round(3).to_dict(), "share at 1:", rows[0]["share_x_at_1"], "share at 0:", rows[0]["share_x_at_0"])


if __name__ == "__main__":
    main()
