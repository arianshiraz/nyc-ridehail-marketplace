# Raw data: provenance

Raw downloads are not committed. Each collection is archived with checksums in `_data_archive/nyc-ridehail-marketplace/<date>/` (outside this repository). Files are never edited; a correction means a new download.

## Zone geography (downloaded 20 November 2026)

| Folder / file | Source | URL |
|---|---|---|
| `tlc_zones/taxi_zones.zip` | NYC Taxi and Limousine Commission, taxi zone shapefile (263 zones, NAD83 New York Long Island State Plane, US feet) | https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip |
| `tlc_zones/taxi_zone_lookup.csv` | TLC taxi zone lookup table (265 rows, including 264 "Unknown" and 265 "Outside of NYC") | https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv |
| `mta_cbd/cbd_taxi_zones_yfdc-w5jh.csv` and `_metadata.json` | Metropolitan Transportation Authority, "MTA Central Business District Taxi Zones", data.ny.gov dataset yfdc-w5jh: the taxi zones the MTA treats as inside the Central Business District | https://data.ny.gov/d/yfdc-w5jh |
| `mta_cbd/cbd_geofence_srxy-5nxn.geojson` and `_metadata.json` | MTA, "MTA Central Business District Geofence: Beginning June 2024", data.ny.gov dataset srxy-5nxn | https://data.ny.gov/d/srxy-5nxn |
| `nyc_centerline/streets_60_96_manhattan.geojson` | NYC Department of City Planning street centerline (NYC Open Data dataset inkn-q76z), Manhattan segments named E/W 60 ST and E/W 96 ST | https://data.cityofnewyork.us/d/inkn-q76z |
| `nyc_centerline/cscl_metadata.json` | Metadata of the centerline dataset | as above |

The centerline file was retrieved through the Socrata API with the filter `boroughcode='1' AND full_street_name in('E  60 ST','W  60 ST','E  96 ST','W  96 ST')` (the source names contain two spaces).

## Fuel prices (downloaded 20 November 2026)

| Folder / file | Source | URL |
|---|---|---|
| `eia_fuel/EMM_EPMR_PTE_Y35NY_DPGw.xls` | US Energy Information Administration, "Weekly New York City Regular All Formulations Retail Gasoline Prices" (dollars per gallon), series EMM_EPMR_PTE_Y35NY_DPG; weeks of 5 June 2000 to 16 November 2026 (1,381 rows). Main fuel series. | https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMM_EPMR_PTE_Y35NY_DPG&f=W |
| `nyserda_fuel/gasoline_retail_prices_weekly_nqur-w4p7.csv` and `nqur-w4p7_metadata.json` | NYSERDA, "Gasoline Retail Prices Weekly Average by Region: Beginning January 2017", data.ny.gov dataset nqur-w4p7, column "New York City Average ($/gal)"; weekly averages of AAA daily prices, 2 January 2017 to 26 October 2026 (511 rows). Robustness series. | https://data.ny.gov/d/nqur-w4p7 |

## Trip records (downloaded 20 and 21 November 2026)

TLC High Volume For-Hire Vehicle trip records, one parquet file per month from September 2021 to December 2025: 52 files, 24.6 GB, 991,493,780 rows. Source: `https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_YYYY-MM.parquet`, downloaded by `code/00_download_trips.py`.

The files are too large for this drive and are kept unchanged outside the repository, in `E:/research-data/nyc-ridehail-marketplace/tlc_hvfhv/` (set by the `TRIPS_DIR` environment variable). `download_log.csv` in that folder records each file's URL, size, the server's Last-Modified date, the download time and SHA-256. `code/02_check_trip_files.py` recomputes the SHA-256 of every file (all 52 match the log) and writes the inventory in `data/inventory/`. Instead of a zip copy, the checksums and logs are archived in `_data_archive/nyc-ridehail-marketplace/2026-11-21_trip_checksums/`.

Every month has the fields the design uses. From February 2023 the storage types change (zone IDs from 64-bit to 32-bit integers, text fields to large strings); the column names stay the same. `cbd_congestion_fee` appears from January 2025.

## Chicago comparison for test 4 (downloaded from 11 December 2026)

| Folder / file | Source | URL |
|---|---|---|
| `eia_fuel_chicago/EMM_EPMR_PTE_YORD_DPGw.xls` | US Energy Information Administration, "Weekly Chicago Regular All Formulations Retail Gasoline Prices" (dollars per gallon), series EMM_EPMR_PTE_YORD_DPG; weeks of 5 June 2000 to 7 December 2026 | https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EMM_EPMR_PTE_YORD_DPG&f=W |
| `chicago_tnp/<id>_metadata.json` | City of Chicago, "Transportation Network Providers - Trips" for 2022 (2tdj-ffvb), 2023 (ukxa-jdd7) and 2024 (aesv-xzh6): dataset descriptions and column definitions | https://data.cityofchicago.org/d/2tdj-ffvb, https://data.cityofchicago.org/d/ukxa-jdd7, https://data.cityofchicago.org/d/aesv-xzh6 |
| `chicago_tnp/tnp_second_wednesdays_2022_2024.csv` | Totals from the same datasets for the second Wednesday of each month, January 2022 to December 2024: trips with positive miles and fare, and the sums of fare, trip miles, additional charges and trip seconds. Each row keeps the exact query URL. Written by `code/00b_download_chicago.py`. | as above |

The Chicago records have no driver pay and no company field; fares are rounded to the nearest $2.50 and trip start times to 15 minutes (column definitions in the metadata files). The portal could not total a full month or year within its time limit (a one-day query took about four minutes), so the comparison uses one fixed day per month. This sampling is a data choice for a descriptive comparison and is not in the pre-specified design.

## Literature

`literature/` holds copies of papers read for the design. They are not data and are not redistributed.
