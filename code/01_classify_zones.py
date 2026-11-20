"""Classify TLC taxi zones for test 2 (research design, section 5).

Rule (frozen 20 November 2026): a zone is in the Congestion Relief Zone (CRZ)
if its centroid lies in Manhattan south of 60th Street; Manhattan zones with
centroids between 60th and 96th Streets form a buffer; the three airport
zones are reported separately. All other zones are the comparison group.

Geometry:
- Zone polygons from the TLC shapefile (NAD83 New York Long Island State
  Plane, US feet, EPSG:2263). The centroid is the polygon centroid in those
  planar coordinates.
- 60th and 96th Streets are the NYC street centerline segments named
  "E 60 ST"/"W 60 ST" and "E 96 ST"/"W 96 ST" in Manhattan, projected to
  EPSG:2263. Each street is summarised by a straight line fitted to all its
  vertices (first principal axis). A centroid's signed distance from that
  line is positive on the north side (towards higher street numbers).

Amendment 1 (20 November 2026, research design section 9): zones 103, 104
and 105 (Governor's, Ellis and Liberty Islands) have no road connection to
Manhattan and are left out of tests 1 and 2. Column `group` keeps the frozen
rule; column `group_amended` applies Amendment 1 and is the main version.

Cross-check: the MTA's list of taxi zones in the Central Business District
(data.ny.gov dataset yfdc-w5jh). Disagreements are reported, not overridden.

Inputs (data/raw, not committed): tlc_zones/taxi_zones.zip,
tlc_zones/taxi_zone_lookup.csv, nyc_centerline/streets_60_96_manhattan.geojson,
mta_cbd/cbd_taxi_zones_yfdc-w5jh.csv.
Output: data/classification/zone_classification.csv
"""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import shapefile
from pyproj import Transformer
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "classification" / "zone_classification.csv"

AIRPORTS = {1, 132, 138}
ISLANDS = {103, 104, 105}  # Amendment 1
NEAR_FT = 1000  # centroids closer than this to a street line are flagged


def read_zones():
    z = zipfile.ZipFile(RAW / "tlc_zones" / "taxi_zones.zip")
    prj = z.read("taxi_zones/taxi_zones.prj").decode()
    assert "StatePlane_New_York_Long_Island" in prj and "Feet" in prj, prj
    r = shapefile.Reader(
        shp=io.BytesIO(z.read("taxi_zones/taxi_zones.shp")),
        shx=io.BytesIO(z.read("taxi_zones/taxi_zones.shx")),
        dbf=io.BytesIO(z.read("taxi_zones/taxi_zones.dbf")))
    zones = {}
    for sr in r.iterShapeRecords():
        rec = sr.record.as_dict()
        zid = int(rec["LocationID"])
        assert zid not in zones, f"duplicate LocationID {zid}"
        geom = shape(sr.shape.__geo_interface__)
        zones[zid] = {"zone": rec["zone"], "borough": rec["borough"],
                      "centroid": geom.centroid}
    assert len(zones) == 263, len(zones)
    return zones


def street_lines():
    to_sp = Transformer.from_crs("EPSG:4326", "EPSG:2263", always_xy=True)
    g = json.loads((RAW / "nyc_centerline" /
                    "streets_60_96_manhattan.geojson").read_text(encoding="utf-8"))
    pts = {"60": [], "96": []}
    for f in g["features"]:
        name = f["properties"]["full_street_name"]
        key = "60" if "60" in name else "96"
        geom = f["geometry"]
        lines = geom["coordinates"] if geom["type"] == "MultiLineString" \
            else [geom["coordinates"]]
        for line in lines:
            for lon, lat in line:
                pts[key].append(to_sp.transform(lon, lat))
    fitted = {}
    for key, p in pts.items():
        a = np.array(p)
        mean = a.mean(axis=0)
        _, _, vt = np.linalg.svd(a - mean)
        d = vt[0] / np.linalg.norm(vt[0])
        if d[0] < 0:          # point the direction west to east
            d = -d
        normal = np.array([-d[1], d[0]])  # left of eastward = north side
        resid = np.abs((a - mean) @ normal)
        fitted[key] = {"mean": mean, "normal": normal, "n": len(a),
                       "max_resid_ft": float(resid.max())}
    return fitted


def signed(line, pt):
    return float((np.array([pt.x, pt.y]) - line["mean"]) @ line["normal"])


def mta_list():
    with open(RAW / "mta_cbd" / "cbd_taxi_zones_yfdc-w5jh.csv",
              encoding="utf-8", newline="") as fh:
        return {int(row["Taxi Zone"]) for row in csv.DictReader(fh)}


def lookup():
    with open(RAW / "tlc_zones" / "taxi_zone_lookup.csv",
              encoding="utf-8", newline="") as fh:
        return {int(r["LocationID"]): r for r in csv.DictReader(fh)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    zones, lines, mta, lk = read_zones(), street_lines(), mta_list(), lookup()
    for k, ln in lines.items():
        print(f"{k}th Street: {ln['n']} vertices, largest distance from "
              f"fitted line {ln['max_resid_ft']:.0f} ft")
    rows = []
    for zid in sorted(zones):
        z = zones[zid]
        d60, d96 = signed(lines["60"], z["centroid"]), signed(lines["96"], z["centroid"])
        if zid in AIRPORTS:
            group = "airport"
        elif z["borough"] != "Manhattan":
            group = "comparison"
        elif d60 <= 0:
            group = "crz"
        elif d96 < 0:
            group = "buffer"
        else:
            group = "comparison"
        notes = []
        if z["borough"] == "Manhattan":
            if abs(d60) < NEAR_FT:
                notes.append("centroid within 1,000 ft of 60th Street line")
            if abs(d96) < NEAR_FT:
                notes.append("centroid within 1,000 ft of 96th Street line")
        in_mta = zid in mta
        if (group == "crz") != in_mta:
            notes.append("disagrees with MTA CBD taxi-zone list")
        assert lk[zid]["Zone"] == z["zone"], (zid, lk[zid]["Zone"], z["zone"])
        rows.append({
            "location_id": zid, "borough": z["borough"], "zone": z["zone"],
            "service_zone": lk[zid]["service_zone"],
            "centroid_x_ft": round(z["centroid"].x, 1),
            "centroid_y_ft": round(z["centroid"].y, 1),
            "dist_north_of_60th_ft": round(d60, 1),
            "dist_north_of_96th_ft": round(d96, 1),
            "group": group,
            "group_amended": "excluded_island" if zid in ISLANDS else group,
            "in_mta_cbd_list": int(in_mta),
            "note": "; ".join(notes)})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r["group"]] = counts.get(r["group"], 0) + 1
    print("groups (frozen rule):", counts)
    amended = {}
    for r in rows:
        amended[r["group_amended"]] = amended.get(r["group_amended"], 0) + 1
    print("groups (Amendment 1):", amended)
    crz_amended = {r["location_id"] for r in rows if r["group_amended"] == "crz"}
    print("Amendment 1 matches MTA list:", crz_amended == mta)
    print("MTA list:", len(mta), "zones;", "missing from shapefile:",
          sorted(mta - set(zones)))
    for r in rows:
        if r["note"]:
            print(r["location_id"], r["zone"], r["group"],
                  r["dist_north_of_60th_ft"], r["dist_north_of_96th_ft"], "|", r["note"])
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
