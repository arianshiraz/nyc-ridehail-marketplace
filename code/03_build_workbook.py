"""Build data/project_data_workbook.xlsx: every dataset used, with source, date and evidence level.

One sheet per dataset. Values taken from a source are blue; Excel formulas are black. Each data
sheet starts with three lines giving the source, the download date and the evidence level, then
the table from row 5. The trip records themselves are too large for a workbook; the Trip_Files
sheet lists each monthly file with its size, row count and checksum. After saving, the workbook is
recalculated in Excel through COM automation and scanned for formula errors; the script stops if
any are found.

Run: py -3 code/03_build_workbook.py   (needs Excel and pywin32; run 02 and 04 first)
"""
from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLS = ROOT / "data" / "classification"
INV = ROOT / "data" / "inventory"
MODEL = ROOT / "data" / "model_inputs"
OUT = ROOT / "data" / "project_data_workbook.xlsx"
FONT, BLUE, BLACK = "Arial", "0000FF", "000000"
HEAD_FILL = PatternFill("solid", start_color="1F3864")
H = 5  # header row of every data sheet


def header(ws, row, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF")
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="top")


def meta(ws, source, when, evidence):
    for i, (k, v) in enumerate([("Source", source), ("Date", when), ("Evidence", evidence)], start=1):
        ws.cell(row=i, column=1, value=k).font = Font(name=FONT, bold=True)
        ws.cell(row=i, column=2, value=v).font = Font(name=FONT, italic=True)


def table(ws, df, widths=None, urls=None, black=None):
    """Write df with its header at row H; source values blue, columns in `black` black."""
    black = black or set()
    for c, col in enumerate(df.columns, start=1):
        ws.cell(row=H, column=c, value=col)
    header(ws, H, len(df.columns))
    for r, row in enumerate(df.itertuples(index=False), start=H + 1):
        for c, v in enumerate(row, start=1):
            if isinstance(v, float) and pd.isna(v):
                v = None
            col = df.columns[c - 1]
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name=FONT, color=BLACK if col in black else BLUE)
            if urls and col in urls and isinstance(v, str) and v.startswith("http"):
                cell.hyperlink = v
                cell.font = Font(name=FONT, color=BLUE, underline="single")
    for c, col in enumerate(df.columns, start=1):
        ws.column_dimensions[get_column_letter(c)].width = (widths or {}).get(col, 14)
    ws.freeze_panes = ws.cell(row=H + 1, column=1)
    ws.auto_filter.ref = f"A{H}:{get_column_letter(len(df.columns))}{H + len(df)}"
    return H + len(df)  # last data row


def col_letter(df, name):
    return get_column_letter(list(df.columns).index(name) + 1)


def readme(wb, sheets):
    ws = wb.active
    ws.title = "README"
    lines = [("Tolls, fuel costs and pricing in New York City's ride-hail market: data workbook", True),
             (f"Built {date.today().isoformat()} by code/03_build_workbook.py from data/raw, data/classification "
              "and data/inventory. Do not edit by hand; edit the sources and rebuild.", False),
             ("The research design was frozen on 20 November 2026 (git tag design-frozen-2026-11-20) before any "
              "trip records were downloaded. The zone classification follows the frozen rule, with Amendment 1.", False),
             ("", False), ("Legend", True),
             ("Blue text: values taken from a source, or written by a script from a source. Black text: Excel formulas.", False),
             ("Evidence 'primary': the agency's own file. No secondary sources are used in this workbook.", False),
             ("", False), ("Sheets", True)]
    for text, bold in lines:
        ws.append([text])
        ws.cell(row=ws.max_row, column=1).font = Font(name=FONT, bold=bold, size=12 if bold else 10)
    for name, desc in sheets:
        ws.append([name, desc])
        ws.cell(row=ws.max_row, column=1).font = Font(name=FONT, bold=True)
        ws.cell(row=ws.max_row, column=2).font = Font(name=FONT)
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 120


def sources(wb):
    ws = wb.create_sheet("Sources")
    meta(ws, "data/raw/README.md", "Downloads of 20 and 21 November 2026", "primary")
    rows = [
        ("tlc_zones/taxi_zones.zip", "NYC Taxi and Limousine Commission", "Taxi zone shapefile (263 zones)",
         "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip", "2026-11-20"),
        ("tlc_zones/taxi_zone_lookup.csv", "NYC Taxi and Limousine Commission", "Taxi zone lookup (265 rows)",
         "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv", "2026-11-20"),
        ("mta_cbd/cbd_taxi_zones_yfdc-w5jh.csv", "Metropolitan Transportation Authority",
         "MTA Central Business District Taxi Zones (data.ny.gov yfdc-w5jh)", "https://data.ny.gov/d/yfdc-w5jh", "2026-11-20"),
        ("mta_cbd/cbd_geofence_srxy-5nxn.geojson", "Metropolitan Transportation Authority",
         "MTA Central Business District Geofence (data.ny.gov srxy-5nxn)", "https://data.ny.gov/d/srxy-5nxn", "2026-11-20"),
        ("nyc_centerline/streets_60_96_manhattan.geojson", "NYC Department of City Planning",
         "Street centerline, Manhattan E/W 60 ST and E/W 96 ST (NYC Open Data inkn-q76z)",
         "https://data.cityofnewyork.us/d/inkn-q76z", "2026-11-20"),
        ("eia_fuel/EMM_EPMR_PTE_Y35NY_DPGw.xls", "US Energy Information Administration",
         "Weekly New York City regular all formulations retail gasoline price, series EMM_EPMR_PTE_Y35NY_DPG",
         "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMM_EPMR_PTE_Y35NY_DPG&f=W", "2026-11-20"),
        ("nyserda_fuel/gasoline_retail_prices_weekly_nqur-w4p7.csv", "NYSERDA (from AAA daily prices)",
         "Gasoline Retail Prices Weekly Average by Region (data.ny.gov nqur-w4p7)", "https://data.ny.gov/d/nqur-w4p7", "2026-11-20"),
        ("E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv/fhvhv_tripdata_YYYY-MM.parquet",
         "NYC Taxi and Limousine Commission", "High Volume For-Hire Vehicle trip records, 2021-09 to 2025-12 (52 files; see Trip_Files)",
         "https://d37ci6vzurychx.cloudfront.net/trip-data/", "2026-11-20 to 2026-11-21"),
    ]
    df = pd.DataFrame(rows, columns=["file", "publisher", "dataset", "url", "downloaded"])
    df["evidence"] = "primary"
    table(ws, df, widths={"file": 48, "publisher": 30, "dataset": 70, "url": 60, "downloaded": 20}, urls={"url"})


def zones(wb):
    ws = wb.create_sheet("Zone_Lookup")
    meta(ws, "TLC taxi_zone_lookup.csv", "Downloaded 20 November 2026", "primary")
    table(ws, pd.read_csv(RAW / "tlc_zones" / "taxi_zone_lookup.csv"),
          widths={"Zone": 40, "service_zone": 16})

    ws = wb.create_sheet("MTA_CBD_Zones")
    meta(ws, "MTA Central Business District Taxi Zones, data.ny.gov yfdc-w5jh (polygons omitted)",
         "Downloaded 20 November 2026", "primary")
    m = pd.read_csv(RAW / "mta_cbd" / "cbd_taxi_zones_yfdc-w5jh.csv")[["Taxi Zone"]].sort_values("Taxi Zone")
    table(ws, m.rename(columns={"Taxi Zone": "taxi_zone"}))

    ws = wb.create_sheet("Zone_Classification")
    meta(ws, "data/classification/zone_classification.csv, built by code/01_classify_zones.py from the TLC "
             "shapefile and NYC street centerlines (frozen rule; group_amended applies Amendment 1)",
         "Built 20 November 2026", "primary (derived from primary geometry)")
    z = pd.read_csv(CLS / "zone_classification.csv")
    z["note"] = z["note"].fillna("")
    z["agrees_with_mta"] = None
    last = table(ws, z, widths={"zone": 40, "note": 50, "group_amended": 16}, black={"agrees_with_mta"})
    g, m_ = col_letter(z, "group_amended"), col_letter(z, "in_mta_cbd_list")
    a = col_letter(z, "agrees_with_mta")
    for r in range(H + 1, last + 1):
        ws[f"{a}{r}"] = f'=IF(({g}{r}="crz")=({m_}{r}=1),"yes","no")'
        ws[f"{a}{r}"].font = Font(name=FONT, color=BLACK)
    return z, last


def coverage(wb, z, zlast):
    ws = wb.create_sheet("Coverage")
    meta(ws, "Formulas on Zone_Classification and MTA_CBD_Zones", "Rebuilt with the workbook", "formulas")
    g, ga, a = col_letter(z, "group"), col_letter(z, "group_amended"), col_letter(z, "agrees_with_mta")
    rng = lambda c: f"Zone_Classification!${c}${H + 1}:${c}${zlast}"
    ws.cell(row=H, column=1, value="group")
    ws.cell(row=H, column=2, value="zones, frozen rule")
    ws.cell(row=H, column=3, value="zones, Amendment 1")
    header(ws, H, 3)
    groups = ["crz", "excluded_island", "buffer", "airport", "comparison"]
    for i, grp in enumerate(groups, start=H + 1):
        ws.cell(row=i, column=1, value=grp).font = Font(name=FONT)
        ws.cell(row=i, column=2, value=f'=COUNTIF({rng(g)},A{i})').font = Font(name=FONT, color=BLACK)
        ws.cell(row=i, column=3, value=f'=COUNTIF({rng(ga)},A{i})').font = Font(name=FONT, color=BLACK)
    t = H + len(groups) + 1
    ws.cell(row=t, column=1, value="total").font = Font(name=FONT, bold=True)
    for c in (2, 3):
        L = get_column_letter(c)
        ws.cell(row=t, column=c, value=f"=SUM({L}{H + 1}:{L}{t - 1})").font = Font(name=FONT, color=BLACK, bold=True)
    checks = [("zones in the MTA list", "=COUNT(MTA_CBD_Zones!A6:A100)"),
              ("zones where Amendment 1 disagrees with the MTA list", f'=COUNTIF({rng(a)},"no")')]
    for k, (label, f) in enumerate(checks, start=t + 2):
        ws.cell(row=k, column=1, value=label).font = Font(name=FONT)
        ws.cell(row=k, column=2, value=f).font = Font(name=FONT, color=BLACK)
    ws.column_dimensions["A"].width = 50
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 20


def fuel(wb):
    ws = wb.create_sheet("Fuel_EIA_Weekly")
    meta(ws, "EIA, Weekly New York City Regular All Formulations Retail Gasoline Prices (dollars per gallon), "
             "series EMM_EPMR_PTE_Y35NY_DPG. f_w = 100 x ln(price) is the fuel measure of test 3.",
         "Downloaded 20 November 2026", "primary")
    e = pd.read_excel(RAW / "eia_fuel" / "EMM_EPMR_PTE_Y35NY_DPGw.xls", sheet_name="Data 1", skiprows=2)
    e.columns = ["week", "price_usd_per_gal"]
    e["week"] = pd.to_datetime(e["week"]).dt.date
    e["f_100_ln_price"] = None
    last = table(ws, e, widths={"week": 14, "price_usd_per_gal": 18, "f_100_ln_price": 16}, black={"f_100_ln_price"})
    for r in range(H + 1, last + 1):
        ws[f"C{r}"] = f"=100*LN(B{r})"
        ws[f"C{r}"].font = Font(name=FONT, color=BLACK)
        ws[f"A{r}"].number_format = "yyyy-mm-dd"
        ws[f"C{r}"].number_format = "0.00"
    eia_last = last

    ws = wb.create_sheet("Fuel_NYSERDA_Weekly")
    meta(ws, "NYSERDA, Gasoline Retail Prices Weekly Average by Region (data.ny.gov nqur-w4p7), "
             "column 'New York City Average ($/gal)'; weekly averages of AAA daily prices",
         "Downloaded 20 November 2026", "primary")
    n = pd.read_csv(RAW / "nyserda_fuel" / "gasoline_retail_prices_weekly_nqur-w4p7.csv", parse_dates=["Date"])
    n = n[["Date", "New York City Average ($/gal)"]].rename(
        columns={"Date": "week", "New York City Average ($/gal)": "price_usd_per_gal"}).sort_values("week")
    n["week"] = n["week"].dt.date
    last = table(ws, n, widths={"week": 14, "price_usd_per_gal": 18})
    for r in range(H + 1, last + 1):
        ws[f"A{r}"].number_format = "yyyy-mm-dd"
    nys_last = last

    ws = wb.create_sheet("Fuel_Monthly_Compare")
    meta(ws, "Formulas: monthly means of the two weekly series (weeks dated within the month)",
         "Rebuilt with the workbook", "formulas")
    heads = ["month", "eia_mean", "nyserda_mean", "nyserda_minus_eia", "difference_pct_of_eia"]
    for c, hname in enumerate(heads, start=1):
        ws.cell(row=H, column=c, value=hname)
    header(ws, H, len(heads))
    months = pd.date_range("2021-09-01", "2025-12-01", freq="MS")
    E, N = f"Fuel_EIA_Weekly!$A${H + 1}:$A${eia_last}", f"Fuel_NYSERDA_Weekly!$A${H + 1}:$A${nys_last}"
    EV, NV = f"Fuel_EIA_Weekly!$B${H + 1}:$B${eia_last}", f"Fuel_NYSERDA_Weekly!$B${H + 1}:$B${nys_last}"
    for r, mth in enumerate(months, start=H + 1):
        ws.cell(row=r, column=1, value=mth.date()).number_format = "yyyy-mm"
        ws.cell(row=r, column=1).font = Font(name=FONT)
        f = {2: f'=AVERAGEIFS({EV},{E},">="&A{r},{E},"<"&EDATE(A{r},1))',
             3: f'=AVERAGEIFS({NV},{N},">="&A{r},{N},"<"&EDATE(A{r},1))',
             4: f"=C{r}-B{r}", 5: f"=D{r}/B{r}"}
        for c, v in f.items():
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name=FONT, color=BLACK)
            cell.number_format = "0.0%" if c == 5 else "0.000"
    end = H + len(months)
    ws.cell(row=end + 2, column=1, value="correlation").font = Font(name=FONT, bold=True)
    ws.cell(row=end + 2, column=2, value=f"=CORREL(B{H + 1}:B{end},C{H + 1}:C{end})").font = Font(name=FONT, color=BLACK)
    ws.cell(row=end + 3, column=1, value="mean difference").font = Font(name=FONT, bold=True)
    ws.cell(row=end + 3, column=2, value=f"=AVERAGE(D{H + 1}:D{end})").font = Font(name=FONT, color=BLACK)
    for c in range(1, 6):
        ws.column_dimensions[get_column_letter(c)].width = 18
    ws.freeze_panes = ws.cell(row=H + 1, column=1)


def trips(wb):
    ws = wb.create_sheet("Trip_Files")
    meta(ws, "data/inventory/trip_files.csv, written by code/02_check_trip_files.py from the parquet footers and "
             "download_log.csv (no trip values read)", "Downloaded 20 and 21 November 2026", "primary")
    t = pd.read_csv(INV / "trip_files.csv", dtype={"month": str})
    last = table(ws, t, widths={"file": 32, "sha256": 66, "server_last_modified": 30, "downloaded_utc": 24})
    tot = last + 2
    ws.cell(row=tot, column=1, value="total").font = Font(name=FONT, bold=True)
    for name in ("bytes", "rows"):
        L = col_letter(t, name)
        ws[f"{L}{tot}"] = f"=SUM({L}{H + 1}:{L}{last})"
        ws[f"{L}{tot}"].font = Font(name=FONT, color=BLACK, bold=True)
        ws[f"{L}{tot}"].number_format = "#,##0"
    L = col_letter(t, "sha256_matches_log")
    ws[f"{L}{tot}"] = f"=MIN({L}{H + 1}:{L}{last})"
    ws[f"{L}{tot}"].font = Font(name=FONT, color=BLACK, bold=True)
    ws.cell(row=tot + 1, column=1, value="files").font = Font(name=FONT, bold=True)
    ws.cell(row=tot + 1, column=2, value=f"=COUNTA(B{H + 1}:B{last})").font = Font(name=FONT, color=BLACK)

    ws = wb.create_sheet("Trip_Columns")
    meta(ws, "data/inventory/trip_file_columns.csv: column names and types in each monthly file (parquet schema)",
         "Read 21 November 2026", "primary")
    table(ws, pd.read_csv(INV / "trip_file_columns.csv", dtype={"month": str}),
          widths={"column": 26, "type": 22})


def model_inputs(wb):
    ws = wb.create_sheet("Trip_Filters")
    meta(ws, "data/inventory/trip_filters.csv, written by code/04_build_cells.py: trips removed by each filter of "
             "research design section 4, by monthly file (a trip can fail several filters)",
         "Built 23 November 2026", "primary (counts from the TLC files)")
    f = pd.read_csv(INV / "trip_filters.csv", dtype={"file_month": str})
    f["kept_share"] = None
    last = table(ws, f, widths={"file_month": 12}, black={"kept_share"})
    k, n, ks = col_letter(f, "kept"), col_letter(f, "rows_in_file"), col_letter(f, "kept_share")
    for r in range(H + 1, last + 1):
        ws[f"{ks}{r}"] = f"={k}{r}/{n}{r}"
        ws[f"{ks}{r}"].font = Font(name=FONT, color=BLACK)
        ws[f"{ks}{r}"].number_format = "0.00%"
    tot = last + 2
    ws.cell(row=tot, column=1, value="total").font = Font(name=FONT, bold=True)
    for c in range(2, len(f.columns)):
        L = get_column_letter(c)
        ws[f"{L}{tot}"] = f"=SUM({L}{H + 1}:{L}{last})"
        ws[f"{L}{tot}"].font = Font(name=FONT, color=BLACK, bold=True)
        ws[f"{L}{tot}"].number_format = "#,##0"
    ws[f"{ks}{tot}"] = f"={k}{tot}/{n}{tot}"
    ws[f"{ks}{tot}"].font = Font(name=FONT, color=BLACK, bold=True)
    ws[f"{ks}{tot}"].number_format = "0.00%"
    kept_total = f"Trip_Filters!{k}{tot}"

    ws = wb.create_sheet("Cell_Summary")
    meta(ws, "data/inventory/cell_summary.csv, written by code/04_build_cells.py: zone by 15-minute cells with "
             "requests (d) or freed vehicles (s), by month of the bin", "Built 23 November 2026",
         "primary (counts from the TLC files)")
    c = pd.read_csv(INV / "cell_summary.csv", dtype={"month": str})
    c["expected_bins"] = None
    last = table(ws, c, widths={"month": 10}, black={"expected_bins"})
    m, eb = col_letter(c, "month"), col_letter(c, "expected_bins")
    for r in range(H + 1, last + 1):
        ws[f"{eb}{r}"] = f'=DAY(EOMONTH(DATEVALUE({m}{r}&"-01"),0))*96'
        ws[f"{eb}{r}"].font = Font(name=FONT, color=BLACK)
    tot = last + 2
    ws.cell(row=tot, column=1, value="total").font = Font(name=FONT, bold=True)
    for name in ("cells", "total_d", "total_s"):
        L = col_letter(c, name)
        ws[f"{L}{tot}"] = f"=SUM({L}{H + 1}:{L}{last})"
        ws[f"{L}{tot}"].font = Font(name=FONT, color=BLACK, bold=True)
        ws[f"{L}{tot}"].number_format = "#,##0"
    d = col_letter(c, "total_d")
    rows = [("trips kept by the filter (Trip_Filters)", f"={kept_total}"),
            ("requests counted in cells minus trips kept", f"={d}{tot}-{kept_total}")]
    for i, (label, fml) in enumerate(rows, start=tot + 2):
        ws.cell(row=i, column=1, value=label).font = Font(name=FONT)
        ws.cell(row=i, column=2, value=fml).font = Font(name=FONT, color=BLACK)
        ws.cell(row=i, column=2).number_format = "#,##0"
    ws.column_dimensions["A"].width = 44

    ws = wb.create_sheet("Travel_Times_Summary")
    meta(ws, "data/model_inputs/travel_times_sepnov{year}.csv, written by code/04_build_cells.py: median trip time "
             "by origin and destination zone, September to November of each year; summary computed by this script",
         "Built 23 November 2026", "primary (derived from the TLC files)")
    rows = []
    for y in (2021, 2023, 2024, 2025):
        t = pd.read_csv(MODEL / f"travel_times_sepnov{y}.csv")
        r = t[t["reachable"] == 1]
        other = r[(r["median_minutes"] <= 15) & (r["origin_zone"] != r["dest_zone"])]
        selfp = r[r["origin_zone"] == r["dest_zone"]]
        rows.append({"period": f"Sep-Nov {y}", "zone_pairs_observed": len(t), "trips": int(t["trips"].sum()),
                     "pairs_with_20_plus_trips": len(r), "trips_in_those_pairs": int(r["trips"].sum()),
                     "other_zone_pairs_allowed": len(other),
                     "zones_with_20_plus_trips_within": len(selfp),
                     "median_of_pair_medians_min": round(float(r["median_minutes"].median()), 2)})
    t = pd.DataFrame(rows)
    t["share_of_trips_in_20_plus_pairs"] = None
    last = table(ws, t, widths={"period": 14}, black={"share_of_trips_in_20_plus_pairs"})
    a, b, sh = col_letter(t, "trips_in_those_pairs"), col_letter(t, "trips"), col_letter(t, "share_of_trips_in_20_plus_pairs")
    for r in range(H + 1, last + 1):
        ws[f"{sh}{r}"] = f"={a}{r}/{b}{r}"
        ws[f"{sh}{r}"].font = Font(name=FONT, color=BLACK)
        ws[f"{sh}{r}"].number_format = "0.00%"


def recalc_and_check(path):
    import win32com.client
    xl = win32com.client.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    try:
        wb = xl.Workbooks.Open(str(path))
        xl.CalculateFull()
        wb.Save()
        wb.Close(SaveChanges=False)
    finally:
        xl.Quit()
    codes = {"#DIV/0!", "#N/A", "#NAME?", "#REF!", "#VALUE!", "#NUM!", "#NULL!"}
    errs, n = [], 0
    for ws in load_workbook(path, data_only=True).worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value in codes:
                    errs.append(f"{ws.title}!{c.coordinate}")
    for ws in load_workbook(path).worksheets:
        n += sum(1 for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    if errs:
        raise SystemExit(f"{len(errs)} formula errors, first: {errs[:10]}")
    print(f"recalculated in Excel: {n} formulas, 0 errors")


def main():
    sheets = [("Sources", "Every raw file: publisher, dataset, URL, download date, evidence level."),
              ("Zone_Lookup", "TLC taxi zone lookup: zone ID, borough, name, service zone."),
              ("MTA_CBD_Zones", "The 38 taxi zones in the MTA's Central Business District list."),
              ("Zone_Classification", "Each zone's centroid, distance from the 60th and 96th Street lines, group under the frozen rule and under Amendment 1; agreement with the MTA list (formula)."),
              ("Coverage", "Zone counts by group and agreement with the MTA list (formulas)."),
              ("Fuel_EIA_Weekly", "EIA weekly New York City regular gasoline price; f_w = 100 x ln(price) (formula)."),
              ("Fuel_NYSERDA_Weekly", "NYSERDA weekly New York City average gasoline price."),
              ("Fuel_Monthly_Compare", "Monthly means of both series, September 2021 to December 2025, their difference and correlation (formulas)."),
              ("Trip_Files", "Each monthly trip-record file: size, rows, row groups, columns, server date, SHA-256 and check against the download log."),
              ("Trip_Columns", "Column names and types in each monthly trip-record file."),
              ("Trip_Filters", "Trips removed by each filter of the design, by monthly file, and the share kept (formula)."),
              ("Cell_Summary", "Zone by 15-minute cells by month: count, requests (d), freed vehicles (s); check against trips kept (formulas)."),
              ("Travel_Times_Summary", "Zone-pair travel-time matrices for the four September to November periods: coverage and reachability.")]
    wb = Workbook()
    readme(wb, sheets)
    sources(wb)
    z, zlast = zones(wb)
    coverage(wb, z, zlast)
    fuel(wb)
    trips(wb)
    model_inputs(wb)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and c.font.name != FONT:
                    c.font = Font(name=FONT, bold=c.font.bold, italic=c.font.italic, color=c.font.color)
    wb.save(OUT)
    print("saved", OUT)
    recalc_and_check(OUT)


if __name__ == "__main__":
    main()
