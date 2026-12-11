# Tolls, fuel costs and pricing in New York City's ride-hail market

New York City's Uber and Lyft trips face two cost shocks that reach them through different channels: a $1.50 per-trip congestion fee paid by riders from January 2025, and fuel costs paid by drivers, whose minimum pay is set by the city. This project measures who bears each cost and whether they change how well drivers and riders are matched across the city, using an optimal transport model of the matching problem on the city's public trip records.

> **Status:** research design frozen on 20 November 2026 ([`docs/research_design.md`](docs/research_design.md), git tag `design-frozen-2026-11-20`), before any trip outcome data were downloaded.

## Pipeline

| Script | What it does |
|---|---|
| `code/00_download_trips.py` | Downloads the 52 monthly trip-record files (September 2021 to December 2025) to a folder outside the repository, logging size, server date and SHA-256 |
| `code/01_classify_zones.py` | Assigns each taxi zone to the congestion zone, the 60th to 96th Street buffer, the airports or the comparison group, and checks the result against the MTA's list ([`data/classification/`](data/classification/README.md)) |
| `code/02_check_trip_files.py` | Checks every trip file against its logged SHA-256 and writes an inventory of rows and columns from the file footers ([`data/inventory/`](data/inventory/)) |
| `code/04_build_cells.py` | Applies the trip filter and builds the model inputs: requests and freed vehicles by taxi zone and 15-minute bin, and zone-to-zone travel times for September to November of 2021, 2023, 2024 and 2025 ([`data/model_inputs/`](data/model_inputs/README.md)) |
| `code/05_match.py` | The matching linear programme for one 15-minute bin, solved with HiGHS: unmatched requests, idle vehicles, empty travel and the value of an extra request or vehicle by zone; `--selftest` checks a three-zone example with a known solution |
| `code/06_run_matching.py` | Runs the matching model for every bin in each configuration the design needs (main, robustness and amendment alternatives) |
| `code/07_zone_week.py` | Aggregates the matching results to the zone-week outcomes of section 4 (unmatched share, idle share, empty travel, values of a request and a vehicle) and computes the observed median wait from the trip records |
| `code/inference.py` | Two-way fixed-effects regressions with zone-clustered errors and the wild cluster restricted bootstrap (checked against a brute-force bootstrap) |
| `code/08_test2.py` | Test 2: main estimate, monthly event study, placebo, robustness and secondary outcomes ([`docs/results.md`](docs/results.md)) |
| `code/09_test3.py` | Test 3 (Amendment 3): main and frozen regressions, permutation placebo, robustness, secondary outcomes, and the Holm adjustment across tests 2 and 3 |
| `code/10_map_tables.py` | Zone table for the maps: test 2 group, test 3 exposure and requests by taxi zone |
| `code/11_pair_week_fares.py` | Zone-pair by week fares, driver pay and rider totals by company, 2024 and 2025 (for test 1) |
| `code/12_test1.py` | Test 1: who pays the congestion fee, by company, with weighted zone-pair and week effects |
| `code/00b_download_chicago.py` | Attempted download of Chicago ride-hail totals for test 4's comparison; the City of Chicago portal timed out and the attempt was stopped |
| `code/13_test4.py` | Test 4 (descriptive): monthly driver pay and base fare per mile in New York against the petrol price |
| `code/14_q3.py` | Question 3: fare per mile against the value of an extra request in the matching model, 2024 |
| `code/figures.R` | Figures in `output/figures/` from the tables in `output/tables/` |
| `code/03_build_workbook.py` | Builds [`data/project_data_workbook.xlsx`](data/project_data_workbook.xlsx): one sheet per dataset, recalculated in Excel |

Requirements: [`requirements.txt`](requirements.txt) for Python; R with ggplot2, tidyplots, ggdist, sf, patchwork and ggrepel for the figures. Raw data sources: [`data/raw/README.md`](data/raw/README.md).

## Author and license

Arian Nasrollahi Shiraz. Code is released under the [MIT License](LICENSE). Downloaded data are not committed.
