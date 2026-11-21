"""Check the downloaded trip files and write an inventory (no outcome values read).

For each monthly file in TRIPS_DIR: recompute SHA-256 and compare it with
download_log.csv, and read the parquet footer only (row count, row groups,
column names and types). The inventory goes to data/inventory/trip_files.csv
and the column list by month to data/inventory/trip_file_columns.csv.

Usage: py -3 code/02_check_trip_files.py
"""
import csv
import hashlib
import os
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
TRIPS_DIR = Path(os.environ.get(
    "TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
OUT = ROOT / "data" / "inventory"
EXPECTED = 52  # September 2021 to December 2025


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    with open(TRIPS_DIR / "download_log.csv", encoding="utf-8", newline="") as fh:
        log = {}
        for r in csv.DictReader(fh):
            log[r["file"]] = r          # a later line for the same file wins
    files = sorted(TRIPS_DIR.glob("fhvhv_tripdata_*.parquet"))
    rows, cols, problems = [], [], []
    for p in files:
        meta = pq.ParquetFile(p).metadata
        schema = pq.read_schema(p)
        sha = sha256(p)
        entry = log.get(p.name)
        ok = entry is not None and entry["sha256"] == sha and int(entry["bytes"]) == p.stat().st_size
        if not ok:
            problems.append(p.name)
        month = p.stem.split("_")[-1]
        rows.append({"month": month, "file": p.name, "bytes": p.stat().st_size,
                     "rows": meta.num_rows, "row_groups": meta.num_row_groups,
                     "columns": meta.num_columns,
                     "server_last_modified": entry["last_modified"] if entry else "",
                     "downloaded_utc": entry["downloaded_utc"] if entry else "",
                     "sha256": sha, "sha256_matches_log": int(ok)})
        for i, f in enumerate(schema):
            cols.append({"month": month, "position": i + 1, "column": f.name, "type": str(f.type)})
        print(month, meta.num_rows, "rows", "ok" if ok else "CHECK", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("trip_files.csv", rows), ("trip_file_columns.csv", cols)):
        with open(OUT / name, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    print(f"{len(files)} of {EXPECTED} files; {sum(r['rows'] for r in rows):,} rows; "
          f"checksum problems: {problems or 'none'}")
    if len(files) != EXPECTED or problems:
        raise SystemExit("inventory incomplete or checksums differ")


if __name__ == "__main__":
    main()
