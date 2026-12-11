"""Test 3 (main): fuel costs and market efficiency (research design section 5, Amendment 3).

Zone-week panel of complete weeks from the week of 3 January 2022 to the week of 23 December 2024,
all zones except the three airports. Exposure X(z) is the empty travel per matched request in
zone z in September to November 2021 (request-weighted mean of e(z,b) over the bins of those
months, from the same matching configuration), standardised across the zones in the sample.
Fuel f(w) = 100 * ln(EIA weekly New York City regular gasoline price), dated by the Monday of
the week.

Main (Amendment 3):  Y = a(z) + d(w) + g1 * X * f + e,        prediction g1 > 0
Frozen version:      Y = a(z) + d(w) + g1 * X * f + g2 * X * f * After(w) + e,
                     After(w) = 1 from the week of 19 December 2022 (a pay change that did not happen)
Secondary break:     the main model plus X * f * 1[w >= week of 28 February 2022] (pay +5.3% on 1 March 2022)

Inference as in test 2. Placebo: X permuted across zones 1,000 times (seed 20261117).
Robustness: NYSERDA fuel series; lam = 1/5 and 1/20; 20-trip rule within zones.
Output: output/tables/test3_*.csv, and output/tables/main_tests_holm.csv with test 2.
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
RAW = ROOT / "data" / "raw"
TAB = ROOT / "output" / "tables"
spec = importlib.util.spec_from_file_location("inference", HERE / "inference.py")
I = importlib.util.module_from_spec(spec)
spec.loader.exec_module(I)

FIRST, LAST = pd.Timestamp("2022-01-03"), pd.Timestamp("2024-12-23")
AFTER = pd.Timestamp("2022-12-19")
MARCH22 = pd.Timestamp("2022-02-28")
AIRPORTS = {1, 132, 138}
MAIN = "m2021_lam10_within-always"
SECONDARY = ["idle_share", "empty_travel", "observed_wait_min", "value_request"]
SEED, PERMS = 20261117, 1000


def fuel(series="eia"):
    if series == "eia":
        e = pd.read_excel(RAW / "eia_fuel" / "EMM_EPMR_PTE_Y35NY_DPGw.xls", sheet_name="Data 1", skiprows=2)
        e.columns = ["week", "price"]
    else:
        e = pd.read_csv(RAW / "nyserda_fuel" / "gasoline_retail_prices_weekly_nqur-w4p7.csv", parse_dates=["Date"])
        e = e[["Date", "New York City Average ($/gal)"]].rename(columns={"Date": "week", "New York City Average ($/gal)": "price"})
    e["week"] = pd.to_datetime(e["week"])
    assert (e["week"].dt.dayofweek == 0).all(), f"{series} weeks are not dated by Monday"
    e["f"] = 100 * np.log(e["price"])
    return e[["week", "f"]]


def exposure(cfg):
    src = (DERIVED / "match" / cfg / "*" / "*.parquet").as_posix()
    x = duckdb.sql(f"""
        SELECT zone, sum(d * empty_min / matched) / sum(d) AS x_raw
        FROM read_parquet('{src}', hive_partitioning = true)
        WHERE matched > 0 AND bin >= TIMESTAMP '2021-09-01' AND bin < TIMESTAMP '2021-12-01'
        GROUP BY zone""").df()
    return x[~x["zone"].isin(AIRPORTS)]


def panel(cfg, series="eia"):
    z = pd.read_parquet(DERIVED / "zone_week" / f"{cfg}.parquet")
    z = z[(z["complete_week"] == 1) & (z["week"] >= FIRST) & (z["week"] <= LAST) & ~z["zone"].isin(AIRPORTS)]
    w = pd.read_parquet(DERIVED / "zone_week" / "observed_wait.parquet")
    z = z.merge(w[["zone", "week", "observed_wait_min"]], on=["zone", "week"], how="left")
    z = z.merge(exposure(cfg), on="zone", how="inner").merge(fuel(series), on="week", how="left")
    assert z["f"].notna().all(), "missing fuel price for a week"
    return z


def standardise(d):
    xz = d.groupby("zone")["x_raw"].first()
    return (d["x_raw"] - xz.mean()) / xz.std(ddof=0)


def estimate(z, outcome, form="main", boot=True, label=""):
    d = z.dropna(subset=[outcome]).copy()
    d["X"] = standardise(d)
    xf = (d["X"] * d["f"]).to_numpy()
    cols, names = [xf], ["X_x_f"]
    if form == "frozen":
        cols.append(xf * (d["week"] >= AFTER).to_numpy())
        names.append("X_x_f_x_after_dec2022")
    if form == "march2022":
        cols.append(xf * (d["week"] >= MARCH22).to_numpy())
        names.append("X_x_f_x_after_mar2022")
    res = I.fe_ols(d[outcome].to_numpy(), np.column_stack(cols), names, d["zone"].to_numpy(),
                   d["week"].to_numpy(), d["zone"].to_numpy(), boot=tuple(names) if boot else ())
    for r in res:
        r.update({"label": label, "outcome": outcome, "form": form, "zones": int(d["zone"].nunique()),
                  "weeks": int(d["week"].nunique()), "outcome_mean": d[outcome].mean(),
                  "x_raw_mean_min": d.groupby("zone")["x_raw"].first().mean(),
                  "x_raw_sd_min": d.groupby("zone")["x_raw"].first().std(ddof=0)})
    return res


def permutation(z, outcome="unmatched_share"):
    d = z.dropna(subset=[outcome]).copy()
    d["X"] = standardise(d)
    zones = np.sort(d["zone"].unique())
    xz = d.groupby("zone")["X"].first().reindex(zones).to_numpy()
    zi = np.searchsorted(zones, d["zone"].to_numpy())
    P = I._Proj(I.fe_design(d["zone"].to_numpy(), d["week"].to_numpy()))
    yt = P.resid(d[outcome].to_numpy())
    f = d["f"].to_numpy()

    def g1(xvec):
        xt = P.resid(xvec[zi] * f)
        return xt @ yt / (xt @ xt)

    actual = g1(xz)
    rng = np.random.default_rng(SEED)
    perm = np.array([g1(rng.permutation(xz)) for _ in range(PERMS)])
    return actual, perm


def main():
    TAB.mkdir(parents=True, exist_ok=True)
    z = panel(MAIN)
    main_res = estimate(z, "unmatched_share", "main", label="main (Amendment 3)")
    frozen = estimate(z, "unmatched_share", "frozen", label="frozen specification")
    pd.DataFrame(main_res + frozen).to_csv(TAB / "test3_main.csv", index=False, float_format="%.6g")
    print("main:", {k: main_res[0][k] for k in ("coef", "se_cluster", "p_t", "p_wcr_boot", "n", "clusters")}, flush=True)

    actual, perm = permutation(z)
    p_perm = float((np.abs(perm) >= abs(actual)).mean())
    pd.DataFrame({"draw": np.arange(PERMS), "g1_permuted": perm}).to_csv(TAB / "test3_permutation_draws.csv", index=False, float_format="%.6g")
    pd.DataFrame([{"g1_actual": actual, "permutations": PERMS, "p_permutation": p_perm,
                   "perm_p2_5": np.percentile(perm, 2.5), "perm_p97_5": np.percentile(perm, 97.5)}]).to_csv(
        TAB / "test3_permutation.csv", index=False, float_format="%.6g")

    rob = estimate(z, "unmatched_share", "march2022", label="secondary break, March 2022")
    rob += estimate(panel(MAIN, "nyserda"), "unmatched_share", label="NYSERDA fuel series")
    for cfg, label in [("m2021_lam5_within-always", "lam = 1/5"), ("m2021_lam20_within-always", "lam = 1/20"),
                       ("m2021_lam10_within-rule", "20-trip rule within zones (Amendment 2 alternative)")]:
        rob += estimate(panel(cfg), "unmatched_share", label=label)
    pd.DataFrame(rob).to_csv(TAB / "test3_robustness.csv", index=False, float_format="%.6g")

    sec = []
    for o in SECONDARY:
        sec += estimate(z, o, label="secondary outcome")
    pd.DataFrame(sec).to_csv(TAB / "test3_secondary.csv", index=False, float_format="%.6g")

    # Holm adjustment across the two main tests
    t2 = pd.read_csv(TAB / "test2_main.csv").iloc[0]
    ps = pd.DataFrame([{"test": "test 2: CRZ x Post", "coef": t2["coef"], "p_wcr_boot": t2["p_wcr_boot"]},
                       {"test": "test 3: X x f (Amendment 3)", "coef": main_res[0]["coef"], "p_wcr_boot": main_res[0]["p_wcr_boot"]}])
    order = ps["p_wcr_boot"].sort_values().index
    m, running = len(ps), 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * ps.loc[idx, "p_wcr_boot"]))
        ps.loc[idx, "p_holm"] = running
    ps.to_csv(TAB / "main_tests_holm.csv", index=False, float_format="%.6g")
    print(ps.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
