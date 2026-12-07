"""Solve the matching linear programme for every 15-minute bin (research design, section 4).

For one bin, with d(j) requests and s(i) freed vehicles by zone:

    minimise   sum_j u(j) + lam * sum_ij c(i,j) g(i,j)
    subject to sum_i g(i,j) + u(j) = d(j)   for every zone j   (demand rows)
               sum_j g(i,j)        <= s(i)   for every zone i   (supply rows)
               g, u >= 0,

where g(i,j) is allowed for i != j only if the pair had at least 20 trips in the pre-period
and a median trip time of at most 15 minutes, and for i == j always, at zero cost
(Amendment 2; option --within rule applies the 20-trip rule within zones too).
lam = 1/10 per minute in the main specification (1/5 and 1/20 as robustness).

The constraint matrix depends only on the travel-time table, so one HiGHS model is built per
configuration and only the row bounds change from bin to bin (warm-started dual simplex).

Output per bin and zone (zones with a request or a freed vehicle):
  d, s, matched (requests in j served), unmatched u(j), idle (vehicles freed in i not used),
  empty_min (minutes of empty travel of the vehicles serving j),
  value_request = dual of the demand row (change in the objective per extra request in j),
  value_vehicle = minus the dual of the supply row (fall in the objective per extra vehicle in i).
Duals of a degenerate LP are not unique; HiGHS reports one optimal set.

Usage:
  py -3 code/05_match.py --selftest
  py -3 code/05_match.py --matrix 2023 --start 2023-10-02 --end 2023-10-09 [--lam 0.1] [--within always|rule]
Output: DERIVED_DIR/match/<config>/month=YYYY-MM/<start>_<end>.parquet
"""
import argparse
import os
import time
from pathlib import Path

import highspy
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DERIVED = Path(os.environ.get("DERIVED_DIR", "E:/research-data/nyc-ridehail-marketplace/derived"))
MODEL = ROOT / "data" / "model_inputs"
Z = 263
REACH_MIN, MIN_TRIPS = 15.0, 20
INF = highspy.kHighsInf


def arcs_from_table(tt, within="always"):
    """Allowed (origin, destination, minutes) arcs, zones numbered 1..263."""
    ok = (tt["trips"] >= MIN_TRIPS) & (tt["median_minutes"] <= REACH_MIN) & (tt["origin_zone"] != tt["dest_zone"])
    a = tt.loc[ok, ["origin_zone", "dest_zone", "median_minutes"]].to_numpy()
    if within == "always":
        selfz = np.arange(1, Z + 1)
    else:
        s = tt[(tt["origin_zone"] == tt["dest_zone"]) & (tt["trips"] >= MIN_TRIPS)]
        selfz = s["origin_zone"].to_numpy()
    self_arcs = np.column_stack([selfz, selfz, np.zeros(len(selfz))])
    a = np.vstack([self_arcs, a])
    return a[:, 0].astype(int), a[:, 1].astype(int), a[:, 2].astype(float)


class Matcher:
    """One HiGHS model; rows 0..Z-1 demand of zones 1..Z, rows Z..2Z-1 supply of zones 1..Z."""

    def __init__(self, orig, dest, minutes, lam):
        self.orig, self.dest, self.minutes, self.lam = orig, dest, minutes, lam
        na = len(orig)
        ncol = na + Z
        cost = np.concatenate([lam * minutes, np.ones(Z)])
        # CSC matrix: arc k has +1 in demand row dest-1 and +1 in supply row Z+orig-1; u_j has +1 in row j-1
        starts, index, value = [0], [], []
        for k in range(na):
            index += [dest[k] - 1, Z + orig[k] - 1]
            value += [1.0, 1.0]
            starts.append(len(index))
        for j in range(Z):
            index.append(j)
            value.append(1.0)
            starts.append(len(index))
        lp = highspy.HighsLp()
        lp.num_col_, lp.num_row_ = ncol, 2 * Z
        lp.col_cost_ = cost
        lp.col_lower_ = np.zeros(ncol)
        lp.col_upper_ = np.full(ncol, INF)
        lp.row_lower_ = np.concatenate([np.zeros(Z), np.full(Z, -INF)])
        lp.row_upper_ = np.zeros(2 * Z)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = np.array(starts, dtype=np.int32)
        lp.a_matrix_.index_ = np.array(index, dtype=np.int32)
        lp.a_matrix_.value_ = np.array(value)
        self.h = highspy.Highs()
        self.h.setOptionValue("output_flag", False)
        self.h.setOptionValue("solver", "simplex")
        self.h.passModel(lp)
        self.rows = np.arange(2 * Z, dtype=np.int32)
        self.na = na

    def solve(self, d, s):
        """d, s: arrays of length Z (zones 1..Z). Returns per-zone outputs and the objective."""
        lower = np.concatenate([d, np.full(Z, -INF)]).astype(float)
        upper = np.concatenate([d, s]).astype(float)
        self.h.changeRowsBounds(2 * Z, self.rows, lower, upper)
        self.h.run()
        if self.h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(f"LP not optimal: {self.h.modelStatusToString(self.h.getModelStatus())}")
        sol = self.h.getSolution()
        x = np.asarray(sol.col_value)
        g, u = np.clip(x[: self.na], 0, None), np.clip(x[self.na:], 0, None)
        dual = np.asarray(sol.row_dual)
        matched = np.bincount(self.dest - 1, weights=g, minlength=Z)
        used = np.bincount(self.orig - 1, weights=g, minlength=Z)
        empty = np.bincount(self.dest - 1, weights=g * self.minutes, minlength=Z)
        obj = self.h.getInfo().objective_function_value
        return {"matched": matched, "unmatched": u, "idle": s - used, "empty_min": empty,
                "value_request": dual[:Z], "value_vehicle": -dual[Z:]}, obj, g


def load_cells(start, end):
    months = pd.period_range(pd.Timestamp(start), pd.Timestamp(end) - pd.Timedelta(minutes=1), freq="M")
    parts = [pd.read_parquet(DERIVED / "cells" / f"month={m.strftime('%Y-%m')}") for m in months]
    c = pd.concat(parts, ignore_index=True)
    c = c[(c["bin"] >= pd.Timestamp(start)) & (c["bin"] < pd.Timestamp(end))]
    return c[["bin", "zone", "d", "s"]]


def run(matrix, start, end, lam=0.1, within="always", write=True, cfg_name=None):
    tt = pd.read_csv(MODEL / f"travel_times_sepnov{matrix}.csv")
    m = Matcher(*arcs_from_table(tt, within), lam)
    cells = load_cells(start, end)
    out, t0 = [], time.time()
    zones = np.arange(1, Z + 1)
    for b, grp in cells.groupby("bin", sort=True):
        d = np.zeros(Z)
        s = np.zeros(Z)
        d[grp["zone"].to_numpy() - 1] = grp["d"].to_numpy()
        s[grp["zone"].to_numpy() - 1] = grp["s"].to_numpy()
        res, obj, _ = m.solve(d, s)
        keep = (d > 0) | (s > 0)
        frame = pd.DataFrame({"bin": b, "zone": zones[keep].astype(np.int16), "d": d[keep].astype(np.int32),
                              "s": s[keep].astype(np.int32)})
        for k, v in res.items():
            frame[k] = v[keep].astype(np.float32)
        frame["objective"] = np.float32(obj)
        out.append(frame)
    res = pd.concat(out, ignore_index=True)
    secs = time.time() - t0
    cfg = cfg_name or f"m{matrix}_lam{round(1 / lam)}_within-{within}"
    if write:
        res["month"] = res["bin"].dt.strftime("%Y-%m")
        for mth, part in res.groupby("month"):
            folder = DERIVED / "match" / cfg / f"month={mth}"
            folder.mkdir(parents=True, exist_ok=True)
            part.drop(columns="month").to_parquet(folder / f"{start}_{end}.parquet", index=False)
    print(f"{cfg} {start} to {end}: {cells['bin'].nunique()} bins in {secs:.1f} s", flush=True)
    return res, m


def selftest():
    """Three-zone example with a known optimum, solved by HiGHS and checked against scipy."""
    from scipy.optimize import linprog
    global Z
    z_saved, Z = Z, 3
    try:
        # arcs: 1->2 takes 4 min, 2->3 takes 12 min (allowed but dearer than leaving unmatched at lam=0.1)
        orig, dest, minutes = np.array([1, 2, 3, 1, 2]), np.array([1, 2, 3, 2, 3]), np.array([0, 0, 0, 4.0, 12.0])
        m = Matcher(orig, dest, minutes, 0.1)
        d, s = np.array([1.0, 3.0, 2.0]), np.array([2.0, 1.0, 0.0])
        res, obj, g = m.solve(d, s)
        # by hand: zone 1 serves its own request (1 vehicle) and sends its other vehicle to zone 2 (cost 0.4);
        # zone 2's own vehicle serves zone 2; one request in zone 2 and both in zone 3 stay unmatched.
        # objective = 0.4 + 1 + 2 = 3.4
        assert abs(obj - 3.4) < 1e-9, obj
        assert np.allclose(res["unmatched"], [0, 1, 2]) and np.allclose(res["idle"], [0, 0, 0])
        # same LP with scipy
        na = len(orig)
        c = np.concatenate([0.1 * minutes, np.ones(3)])
        A_eq = np.zeros((3, na + 3))
        A_ub = np.zeros((3, na + 3))
        for k in range(na):
            A_eq[dest[k] - 1, k] = 1
            A_ub[orig[k] - 1, k] = 1
        A_eq[:, na:] = np.eye(3)
        r = linprog(c, A_ub=A_ub, b_ub=s, A_eq=A_eq, b_eq=d, method="highs")
        assert abs(r.fun - obj) < 1e-9
        print("selftest passed: objective 3.4, unmatched [0, 1, 2], value of a request",
              np.round(res["value_request"], 3), "value of a vehicle", np.round(res["value_vehicle"], 3))
    finally:
        Z = z_saved


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--matrix", type=int)
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--lam", type=float, default=0.1)
    ap.add_argument("--within", choices=["always", "rule"], default="always")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    else:
        run(a.matrix, a.start, a.end, a.lam, a.within)
