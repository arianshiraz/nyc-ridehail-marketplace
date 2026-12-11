"""Test 4 (secondary, descriptive): pass-through of fuel costs (research design section 5).

Monthly series, January 2022 to December 2024 (by request month):
  New York (TLC records, section 4 filter), all high-volume trips and by company:
    driver pay per mile = sum driver_pay / sum trip_miles, base fare per mile = sum base fare / sum miles
  Chicago (Transportation Network Providers trips, totals for the second Wednesday of each month,
  code/00b_download_chicago.py): fare per mile = sum fare / sum trip_miles (fares rounded to $2.50
  per trip; no driver pay or company in the Chicago data), additional charges per trip
  Fuel: monthly mean of the EIA weekly retail price of regular gasoline, New York City and Chicago.
Pay-rule breaks marked: 1 March 2022 (+5.3%), 1 February 2023 (+6.39%), 1 March 2024 (+3.49%);
the 19 December 2022 increase did not take effect (correction note in the design).
Output: output/tables/test4_monthly.csv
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


def chicago_monthly():
    c = pd.read_csv(RAW / "chicago_tnp" / "tnp_second_wednesdays_2022_2024.csv")
    c = c.set_index("month").sort_index()
    out = pd.DataFrame(index=c.index)
    out["chi_day"] = c["day"]
    out["chi_trips"] = c["n_trips"]
    out["chi_fare_per_mile"] = c["sum_fare"] / c["sum_miles"]
    out["chi_additional_per_trip"] = c["sum_additional_charges"] / c["n_trips"]
    out["chi_miles_per_trip"] = c["sum_miles"] / c["n_trips"]
    return out


def main():
    m = nyc_monthly()
    m = m.join(eia_monthly(RAW / "eia_fuel" / "EMM_EPMR_PTE_Y35NY_DPGw.xls", "fuel_nyc"))
    m = m.join(eia_monthly(RAW / "eia_fuel_chicago" / "EMM_EPMR_PTE_YORD_DPGw.xls", "fuel_chicago"))
    chi = RAW / "chicago_tnp" / "tnp_second_wednesdays_2022_2024.csv"
    if chi.exists() and chi.stat().st_size > 0:
        m = m.join(chicago_monthly())
    m = m.reset_index()
    m.to_csv(ROOT / "output" / "tables" / "test4_monthly.csv", index=False, float_format="%.5g")
    print(m.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
