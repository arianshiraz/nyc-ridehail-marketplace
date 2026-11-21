"""Download TLC high-volume for-hire vehicle trip records, September 2021 to
December 2025 (52 monthly parquet files, about 24 GB).

The files are too large for the repository drive, so they are stored in
TRIPS_DIR (environment variable; default E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv).
Existing files whose size matches the server's Content-Length are skipped;
a partial download (.part) is resumed with an HTTP range request, and each
file is retried up to 10 times.
Each completed download is logged to download_log.csv in TRIPS_DIR with the
URL, size, the server's Last-Modified date, download time and SHA-256.

Usage: py -3 code/00_download_trips.py [first YYYY-MM] [last YYYY-MM]
"""
import csv
import hashlib
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_{}.parquet"
TRIPS_DIR = Path(os.environ.get(
    "TRIPS_DIR", "E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv"))
UA = {"User-Agent": "research-download/1.0"}


def months(first, last):
    y, m = map(int, first.split("-"))
    ly, lm = map(int, last.split("-"))
    while (y, m) <= (ly, lm):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def head(url):
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"]), r.headers.get("Last-Modified", "")


def fetch(url, dest, size):
    """Download to a .part file, resuming from its current length if present."""
    part = dest.with_suffix(".parquet.part")
    start = part.stat().st_size if part.exists() else 0
    if start > size:
        part.unlink()
        start = 0
    headers = dict(UA)
    if start:
        headers["Range"] = f"bytes={start}-"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        if start and r.status != 206:      # server ignored the range: restart
            start = 0
        with open(part, "ab" if start else "wb") as f:
            for chunk in iter(lambda: r.read(1 << 20), b""):
                f.write(chunk)
    got = part.stat().st_size
    if got != size:
        raise IOError(f"{dest.name}: have {got} of {size} bytes")
    h = hashlib.sha256()
    with open(part, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    part.replace(dest)
    return h.hexdigest()


def main(first="2021-09", last="2025-12"):
    TRIPS_DIR.mkdir(parents=True, exist_ok=True)
    log = TRIPS_DIR / "download_log.csv"
    new_log = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new_log:
            w.writerow(["file", "url", "bytes", "last_modified", "downloaded_utc", "sha256"])
        for ym in months(first, last):
            url = BASE.format(ym)
            dest = TRIPS_DIR / f"fhvhv_tripdata_{ym}.parquet"
            size, modified = head(url)
            if dest.exists() and dest.stat().st_size == size:
                print(f"{ym}: present, skipped", flush=True)
                continue
            for attempt in range(1, 11):
                try:
                    t0 = time.time()
                    sha = fetch(url, dest, size)
                    break
                except Exception as e:  # network errors: retry up to 10 times
                    print(f"{ym}: attempt {attempt} failed: {e}", flush=True)
                    if attempt == 10:
                        raise
                    time.sleep(min(30 * attempt, 300))
            w.writerow([dest.name, url, size, modified,
                        datetime.now(timezone.utc).isoformat(timespec="seconds"), sha])
            fh.flush()
            print(f"{ym}: {size / 1e6:.0f} MB in {time.time() - t0:.0f} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
