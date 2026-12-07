"""Run the matching model (code/05_match.py) for every configuration the design needs, month by month.

Configurations (research design sections 4, 5 and 7, Amendments 1 and 2):
  fuel   main      2021 travel times, lam 1/10, within-zone matches always allowed, 2021-09 to 2024-12
  fee    main      2023 travel times, lam 1/10, within always,                       2024-01 to 2025-12
  fee    periodtt  2024 travel times for weeks before 6 January 2025, 2025 travel times from then
                   (robustness of test 2), lam 1/10, within always,                  2024-01 to 2025-12
  both   lam 1/5 and lam 1/20 (robustness), and the 20-trip rule within zones (Amendment 2 alternative)

A month already written for a configuration is skipped. Usage: py -3 code/06_run_matching.py
"""
import importlib.util
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("match", HERE / "05_match.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

FEE_SWITCH = "2025-01-06"  # first week with Post(w) = 1
RUNS = [
    # (configuration folder, travel-time table or 'periodtt', lam, within, first month, last month)
    ("m2023_lam10_within-always", 2023, 0.1, "always", "2024-01", "2025-12"),
    ("m2021_lam10_within-always", 2021, 0.1, "always", "2021-09", "2024-12"),
    ("periodtt_lam10_within-always", "periodtt", 0.1, "always", "2024-01", "2025-12"),
    ("m2023_lam5_within-always", 2023, 0.2, "always", "2024-01", "2025-12"),
    ("m2023_lam20_within-always", 2023, 0.05, "always", "2024-01", "2025-12"),
    ("m2021_lam5_within-always", 2021, 0.2, "always", "2021-09", "2024-12"),
    ("m2021_lam20_within-always", 2021, 0.05, "always", "2021-09", "2024-12"),
    ("m2023_lam10_within-rule", 2023, 0.1, "rule", "2024-01", "2025-12"),
    ("m2021_lam10_within-rule", 2021, 0.1, "rule", "2021-09", "2024-12"),
]


def done(cfg, month):
    folder = M.DERIVED / "match" / cfg / f"month={month}"
    return folder.exists() and any(folder.glob("*.parquet"))


def main():
    for cfg, matrix, lam, within, first, last in RUNS:
        for p in pd.period_range(first, last, freq="M"):
            month = p.strftime("%Y-%m")
            if done(cfg, month):
                continue
            start = p.start_time.strftime("%Y-%m-%d")
            end = (p + 1).start_time.strftime("%Y-%m-%d")
            if matrix == "periodtt":
                pieces = [(2024, start, min(end, FEE_SWITCH)), (2025, max(start, FEE_SWITCH), end)]
                pieces = [x for x in pieces if x[1] < x[2]]
            else:
                pieces = [(matrix, start, end)]
            for mat, a, b in pieces:
                M.run(mat, a, b, lam, within, cfg_name=cfg)
    print("all configurations done", flush=True)


if __name__ == "__main__":
    main()
