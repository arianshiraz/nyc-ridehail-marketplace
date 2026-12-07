"""Test 2 (main): the congestion fee and market efficiency (research design section 5, with
Amendments 1 and 2).

Zone-week panel of complete weeks from the week of 1 January 2024 to the week of 22 December
2025. Congestion-zone zones (Amendment 1 classification) against the comparison zones;
the 60th to 96th Street buffer, the airports and the island zones are left out.

  Y(z,w) = a(z) + d(w) + b * CRZ(z) * Post(w) + e,   Post(w) = 1 from the week of 6 January 2025.

Primary outcome: unmatched share. Zone-clustered errors; wild cluster restricted bootstrap
(Webb weights, 9,999 draws, seed 20261117). Unweighted, as the design specifies no weights.

Also: monthly event study (December 2024 reference, month of a week = month of its Monday);
placebo start on 1 July 2024 with 2024 weeks only; robustness with period-specific travel
times, lam = 1/5 and 1/20, the 20-trip rule within zones, and the frozen classification;
secondary outcomes; the buffer and the airports each against the comparison zones.

Output: output/tables/test2_*.csv
"""
import csv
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

FIRST, LAST = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-12-22")
POST = pd.Timestamp("2025-01-06")
PLACEBO_POST, PLACEBO_LAST = pd.Timestamp("2024-07-01"), pd.Timestamp("2024-12-23")
MAIN = "m2023_lam10_within-always"
SECONDARY = ["idle_share", "empty_travel", "observed_wait_min", "value_request", "value_vehicle"]


def classes():
    c = pd.read_csv(ROOT / "data" / "classification" / "zone_classification.csv")
    return c.set_index("location_id")


def panel(cfg):
    z = pd.read_parquet(DERIVED / "zone_week" / f"{cfg}.parquet")
    z = z[(z["complete_week"] == 1) & (z["week"] >= FIRST) & (z["week"] <= LAST)].copy()
    w = pd.read_parquet(DERIVED / "zone_week" / "observed_wait.parquet")
    z = z.merge(w[["zone", "week", "observed_wait_min"]], on=["zone", "week"], how="left")
    return z


def estimate(z, treated_zones, control_zones, outcome, post=POST, boot=True, label=""):
    d = z[z["zone"].isin(set(treated_zones) | set(control_zones))].dropna(subset=[outcome])
    x = (d["zone"].isin(treated_zones) & (d["week"] >= post)).astype(float).to_numpy()
    r = I.fe_ols(d[outcome].to_numpy(), x[:, None], ["treated_x_post"], d["zone"].to_numpy(),
                 d["week"].to_numpy(), d["zone"].to_numpy(), boot=("treated_x_post",) if boot else ())[0]
    pre_t = d[d["zone"].isin(treated_zones) & (d["week"] < post)][outcome].mean()
    r.update({"label": label, "outcome": outcome, "treated_zones": int(d.loc[d["zone"].isin(treated_zones), "zone"].nunique()),
              "control_zones": int(d.loc[~d["zone"].isin(treated_zones), "zone"].nunique()),
              "weeks": int(d["week"].nunique()), "pre_mean_treated": pre_t})
    return r


def event_study(z, treated, control, outcome):
    d = z[z["zone"].isin(set(treated) | set(control))].dropna(subset=[outcome]).copy()
    d["month"] = d["week"].dt.to_period("M")
    months = [m for m in sorted(d["month"].unique()) if str(m) != "2024-12"]
    tr = d["zone"].isin(treated).to_numpy()
    X = np.column_stack([(tr & (d["month"] == m).to_numpy()).astype(float) for m in months])
    names = [str(m) for m in months]
    res = I.fe_ols(d[outcome].to_numpy(), X, names, d["zone"].to_numpy(), d["week"].to_numpy(), d["zone"].to_numpy())
    rows = [{"month": r["term"], "coef": r["coef"], "se_cluster": r["se_cluster"],
             "ci_low": r["coef"] - 1.96 * r["se_cluster"], "ci_high": r["coef"] + 1.96 * r["se_cluster"]} for r in res]
    rows.append({"month": "2024-12", "coef": 0.0, "se_cluster": 0.0, "ci_low": 0.0, "ci_high": 0.0})
    return pd.DataFrame(rows).sort_values("month")


def write(rows, name):
    TAB.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(TAB / name, index=False, quoting=csv.QUOTE_MINIMAL, float_format="%.6g")
    return df


def main():
    c = classes()
    crz = c.index[c["group_amended"] == "crz"].tolist()
    comp = c.index[c["group_amended"] == "comparison"].tolist()
    z = panel(MAIN)

    main_rows = [estimate(z, crz, comp, "unmatched_share", label="main")]
    write(main_rows, "test2_main.csv")
    print("main:", {k: main_rows[0][k] for k in ("coef", "se_cluster", "p_t", "p_wcr_boot", "n", "clusters")}, flush=True)

    ev = event_study(z, crz, comp, "unmatched_share")
    ev.to_csv(TAB / "test2_eventstudy.csv", index=False, float_format="%.6g")

    zp = z[z["week"] <= PLACEBO_LAST]
    write([estimate(zp, crz, comp, "unmatched_share", post=PLACEBO_POST, label="placebo start 2024-07-01, 2024 only")],
          "test2_placebo.csv")

    rob = []
    for cfg, label in [("periodtt_lam10_within-always", "travel times after the fee (pre-specified robustness)"),
                       ("m2023_lam5_within-always", "lam = 1/5"),
                       ("m2023_lam20_within-always", "lam = 1/20"),
                       ("m2023_lam10_within-rule", "20-trip rule within zones (Amendment 2 alternative)")]:
        rob.append(estimate(panel(cfg), crz, comp, "unmatched_share", label=label))
    crz_frozen = c.index[c["group"] == "crz"].tolist()
    rob.append(estimate(z, crz_frozen, comp, "unmatched_share", label="frozen classification (Amendment 1 alternative)"))
    write(rob, "test2_robustness.csv")

    sec = [estimate(z, crz, comp, o, label="secondary outcome") for o in SECONDARY]
    buf = c.index[c["group_amended"] == "buffer"].tolist()
    air = c.index[c["group_amended"] == "airport"].tolist()
    sec.append(estimate(z, buf, comp, "unmatched_share", label="buffer zones against comparison"))
    sec.append(estimate(z, air, comp, "unmatched_share", label="airport zones against comparison"))
    write(sec, "test2_secondary.csv")
    print("done", flush=True)


if __name__ == "__main__":
    main()
