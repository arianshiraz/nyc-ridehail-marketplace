"""Zone-level table for the maps (code/figures.R): test 2 group and test 3 exposure by taxi zone.

exposure_min: empty travel per matched request in September to November 2021 (request-weighted
mean of e(z,b), main matching configuration), the X(z) of test 3 before standardising.
requests_sepnov2021: requests in the zone over the same months.
Output: output/tables/map_zones.csv
"""
import importlib.util
from pathlib import Path

import duckdb
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
spec = importlib.util.spec_from_file_location("test3", HERE / "09_test3.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


def main():
    c = pd.read_csv(ROOT / "data" / "classification" / "zone_classification.csv")
    c = c[["location_id", "borough", "zone", "group_amended"]].rename(
        columns={"location_id": "zone_id", "zone": "zone_name"})
    x = T.exposure(T.MAIN).rename(columns={"zone": "zone_id", "x_raw": "exposure_min"})
    src = (T.DERIVED / "match" / T.MAIN / "*" / "*.parquet").as_posix()
    d = duckdb.sql(f"""SELECT zone AS zone_id, sum(d) AS requests_sepnov2021
                       FROM read_parquet('{src}', hive_partitioning = true)
                       WHERE bin >= TIMESTAMP '2021-09-01' AND bin < TIMESTAMP '2021-12-01'
                       GROUP BY zone""").df()
    m = c.merge(x, on="zone_id", how="left").merge(d, on="zone_id", how="left")
    m["requests_sepnov2021"] = m["requests_sepnov2021"].fillna(0).astype(int)
    m["in_test3"] = (m["exposure_min"].notna() & (m["group_amended"] != "airport")).astype(int)
    out = ROOT / "output" / "tables" / "map_zones.csv"
    m.to_csv(out, index=False, float_format="%.4f")
    print(f"wrote {out.relative_to(ROOT)}: {len(m)} zones, {m['in_test3'].sum()} in test 3")


if __name__ == "__main__":
    main()
