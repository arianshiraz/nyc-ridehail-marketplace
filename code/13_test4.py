"""Test 4 (secondary, descriptive): pass-through of fuel costs (research design section 5).

Monthly series, January 2022 to December 2024 (by request month):
  New York (TLC records, section 4 filter), all high-volume trips and by company:
    driver pay per mile = sum driver_pay / sum trip_miles, base fare per mile = sum base fare / sum miles
  Fuel: monthly mean of the EIA weekly retail price of regular gasoline, New York City.
The design's Chicago comparison could not be retrieved: the City of Chicago portal timed out on
totals for a year or a month; one test day returned after about four minutes, but the sample of one
day per month failed on its first day (code/00b_download_chicago.py, stopped 11 December 2026).
Pay-rule breaks marked: 1 March 2022 (+5.3%), 1 February 2023 (+6.39%), 1 March 2024 (+3.49%);
the 19 December 2022 increase did not take effect (correction note in the design).
Output: output/tables/test4_monthly.csv, test4_key_months.csv, test4_comovement.csv
"""
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
TRIPS_DIR = Path(os.environ.get("TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
KEEP = """PULocationID BETWEEN 1 AND 263 AND DOLocationID BETWEEN 1 AND 263
          AND trip_miles > 0 AND trip_time > 0 AND base_passenger_fare > 0
          AND coalesce(access_a_ride_flag, '') <> 'Y'"""


def eia_monthly(path, name):
    e = pd.read_excel(path, sheet_name="Data 1", skiprows=2)
    e.columns = ["week", "price"]
    e["month"] = pd.to_datetime(e["week"]).dt.to_period("M").astype(str)
    return e.groupby("month")["price"].mean().rename(name)


def nyc_monthly():
    files = [(TRIPS_DIR / f"fhvhv_tripdata_{y}-{m:02d}.parquet").as_posix()
             for y in (2021, 2022, 2023, 2024, 2025) for m in range(1, 13) if (2021, 12) <= (y, m) <= (2025, 1)]
    con = duckdb.connect()
    con.execute("SET threads=8")
    d = con.sql(f"""
        SELECT strftime(request_datetime, '%Y-%m') AS month, hvfhs_license_num AS company,
               count(*) AS trips, sum(trip_miles) AS miles, sum(driver_pay) AS driver_pay,
               sum(base_passenger_fare) AS base_fare
        FROM read_parquet({files}, union_by_name = true)
        WHERE {KEEP} AND request_datetime >= TIMESTAMP '2022-01-01' AND request_datetime < TIMESTAMP '2025-01-01'
          AND hvfhs_license_num IN ('HV0003', 'HV0005')
        GROUP BY ALL""").df()
    allc = d.groupby("month")[["trips", "miles", "driver_pay", "base_fare"]].sum().reset_index()
    allc["company"] = "all"
    d = pd.concat([d, allc])
    d["company"] = d["company"].replace({"HV0003": "uber", "HV0005": "lyft"})
    d["pay_per_mile"] = d["driver_pay"] / d["miles"]
    d["fare_per_mile"] = d["base_fare"] / d["miles"]
    w = d.pivot(index="month", columns="company", values=["pay_per_mile", "fare_per_mile", "trips"])
    w.columns = [f"nyc_{a}_{b}" for a, b in w.columns]
    return w


def main():
    m = nyc_monthly().join(eia_monthly(RAW / "eia_fuel" / "EMM_EPMR_PTE_Y35NY_DPGw.xls", "fuel_nyc")).reset_index()
    m.to_csv(ROOT / "output" / "tables" / "test4_monthly.csv", index=False, float_format="%.5g")
    # descriptive summary: levels at dates around the fuel peak and the pay-rule changes
    key = ["2022-01", "2022-02", "2022-03", "2022-06", "2023-01", "2023-02", "2024-02", "2024-03", "2024-12"]
    cols = ["fuel_nyc", "nyc_pay_per_mile_all", "nyc_fare_per_mile_all", "nyc_pay_per_mile_uber",
            "nyc_pay_per_mile_lyft", "nyc_fare_per_mile_uber", "nyc_fare_per_mile_lyft"]
    k = m.set_index("month").loc[key, cols]
    k.to_csv(ROOT / "output" / "tables" / "test4_key_months.csv", float_format="%.4f")
    # month-on-month log changes: co-movement of pay and fares with fuel (descriptive only)
    lc = np.log(m.set_index("month")[cols]).diff().dropna()
    corr = lc.corr()["fuel_nyc"].drop("fuel_nyc").rename("corr_with_fuel_monthly_log_change")
    corr.to_csv(ROOT / "output" / "tables" / "test4_comovement.csv", float_format="%.4f")
    print(k.round(3).to_string())
    print(corr.round(3).to_string())


if __name__ == "__main__":
    main()
