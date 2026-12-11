"""Test 1 (replication): incidence of the congestion fee (research design section 5, Amendment 1).

Zone pair by week, complete weeks from the week of 1 January 2024 to the week of 22 December 2025,
separately for Uber (HV0003) and Lyft (HV0005), weighted by trips:

  Y(pair,w) = a(pair) + d(w) + b * Liable(pair) * Post(w) + e

Liable: pickup or drop-off zone in the congestion zone (Amendment 1 classification).
Post(w) = 1 from the week of 6 January 2025. Outcomes per trip: base fare, driver pay,
platform margin (base fare minus driver pay) and the rider's total before tips.
Full pass-through to riders: b = 0 for base fare and driver pay, b = 1.50 for the rider's total.
Errors clustered by pickup zone (every pair lies in one pickup zone); wild cluster restricted
bootstrap, Webb weights, 9,999 draws, seed 20261117. Checks: Lyft without the weeks of its
January 2025 rider credit (6 January to 2 February 2025), drop-off-zone clustering, and the
frozen classification. Output: output/tables/test1_main.csv, test1_checks.csv
"""
import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
TAB = ROOT / "output" / "tables"
spec = importlib.util.spec_from_file_location("inference", HERE / "inference.py")
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)

POST = pd.Timestamp("2025-01-06")
LYFT_CREDIT = (pd.Timestamp("2025-01-06"), pd.Timestamp("2025-01-27"))  # weeks starting on these Mondays
COMPANIES = {"HV0003": "Uber", "HV0005": "Lyft"}
OUTCOMES = ["base_fare", "driver_pay", "margin", "rider_total"]


def load():
    d = pd.read_parquet(DERIVED / "pair_week_fares.parquet")
    d = d[(d["week"] >= pd.Timestamp("2024-01-01")) & (d["week"] <= pd.Timestamp("2025-12-22"))].copy()
    for o in ("base_fare", "driver_pay", "rider_total", "cbd_fee"):
        d[o] = d[o] / d["trips"]
    d["margin"] = d["base_fare"] - d["driver_pay"]
    d["pair"] = d["pu"].astype(int) * 1000 + d["dz"].astype(int)
    return d


def run(d, crz, outcome, label, cluster="pu", boot=True):
    liable = d["pu"].isin(crz) | d["dz"].isin(crz)
    x = (liable & (d["week"] >= POST)).astype(float).to_numpy()
    r = I.fe_pairs(d[outcome].to_numpy(), x, d["trips"].to_numpy(), d["pair"].to_numpy(),
                   d["week"].to_numpy(), d[cluster].to_numpy(), boot=boot)
    pre = d[liable & (d["week"] < POST)]
    r.update({"label": label, "outcome": outcome, "cluster": cluster,
              "pre_mean_liable": np.average(pre[outcome], weights=pre["trips"]),
              "trips": int(d["trips"].sum())})
    r["coef_pct_of_pre_mean"] = 100 * r["coef"] / r["pre_mean_liable"]
    return r


def main():
    c = pd.read_csv(ROOT / "data" / "classification" / "zone_classification.csv")
    crz = set(c.loc[c["group_amended"] == "crz", "location_id"])
    crz_frozen = set(c.loc[c["group"] == "crz", "location_id"])
    d = load()
    main_rows, checks = [], []
    for code, name in COMPANIES.items():
        dc = d[d["company"] == code]
        for o in OUTCOMES:
            main_rows.append({"company": name, **run(dc, crz, o, "main")})
            print(name, o, round(main_rows[-1]["coef"], 4), round(main_rows[-1]["se_cluster"], 4),
                  main_rows[-1]["p_wcr_boot"], flush=True)
        for o in OUTCOMES:
            checks.append({"company": name, **run(dc, crz, o, "clustered by drop-off zone", cluster="dz")})
            checks.append({"company": name, **run(dc, crz_frozen, o, "frozen classification (Amendment 1 alternative)")})
        # fee actually charged per trip after the start, liable vs not (descriptive)
    lyft = d[(d["company"] == "HV0005") & ~d["week"].between(*LYFT_CREDIT)]
    for o in OUTCOMES:
        checks.append({"company": "Lyft", **run(lyft, crz, o, "without the weeks of Lyft's January 2025 credit")})
    pd.DataFrame(main_rows).to_csv(TAB / "test1_main.csv", index=False, float_format="%.6g")
    pd.DataFrame(checks).to_csv(TAB / "test1_checks.csv", index=False, float_format="%.6g")
    # mean CBD fee per trip after the start, by company and liability (descriptive check of the data)
    post = d[d["week"] >= POST].copy()
    post["liable"] = post["pu"].isin(crz) | post["dz"].isin(crz)
    fee = post.groupby(["company", "liable"]).apply(lambda g: np.average(g["cbd_fee"], weights=g["trips"])).rename("cbd_fee_per_trip")
    fee.reset_index().to_csv(TAB / "test1_fee_charged.csv", index=False, float_format="%.6g")
    print(fee, flush=True)


if __name__ == "__main__":
    main()
