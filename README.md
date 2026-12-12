# Tolls, fuel costs and pricing in New York City's ride-hail market

New York City's Uber and Lyft trips face two cost shocks that reach them through different channels: a $1.50 per-trip congestion fee paid by riders from January 2025, and fuel costs paid by drivers, whose minimum pay is set by the city. This project asks who bears the fee, and whether the fee and fuel costs change how well drivers and riders are matched across the city, using an optimal transport model of the matching problem on the city's public trip records (948 million trips, September 2021 to December 2025).

> **Status:** research design frozen on 20 November 2026 ([`docs/research_design.md`](docs/research_design.md), git tag `design-frozen-2026-11-20`), before any trip outcome data were downloaded; three dated amendments, three correction notes and a note on the Chicago data since (section 9). All pre-specified tests run from 7 to 11 December 2026; results in [`docs/results.md`](docs/results.md).

## Main results

**The fee did not improve matching in the congestion zone.** The design predicted that the share of requests the matching model leaves unmatched would fall in the congestion zone, because the fee removes mostly short trips inside it. Instead it rose by 0.41 percentage points relative to the rest of the city (zone-clustered standard error 0.14; wild cluster bootstrap p = 0.007; Holm-adjusted p = 0.014), from a pre-fee level of 13.8%. There is no change at the fee's start: most of the estimate comes from October to December 2025, and without those months it is +0.23 points (p = 0.15). Riders' observed waits fell by about 11 seconds over the same period.

![Unmatched requests in the congestion zone relative to the rest of the city](output/figures/fig1_test2_eventstudy.png)

**Riders paid more than the fee.** Per liable trip, the rider's total rose $4.01 at Uber and $1.85 at Lyft, against a fee of $1.50. Uber raised its base fare by $2.33 (7.4%), of which $0.63 went to drivers and $1.70 to the platform; Lyft raised its base fare by $0.48 and driver pay did not change.

**Fuel prices: no detectable effect on matching.** Zones that rely more on vehicles freed in neighbouring zones show a rise in the unmatched share when petrol is dearer, as predicted, but the estimate is not distinguishable from zero (bootstrap p = 0.30). In monthly totals, driver pay and fares per mile rose with petrol in early 2022 and kept rising after petrol fell 40% to December 2024. The December 2022 pay increase that the design relied on never took effect (correction note and Amendment 3).

![Study zones and exposure to empty driving](output/figures/fig3_maps.png)

Full results, robustness checks, the secondary outcomes and their limits: [`docs/results.md`](docs/results.md).

## Pipeline

| Script | What it does |
|---|---|
| `code/00_download_trips.py` | Downloads the 52 monthly trip-record files (September 2021 to December 2025) to a folder outside the repository, logging size, server date and SHA-256 |
| `code/00b_download_chicago.py` | Attempted download of Chicago ride-hail totals for test 4's comparison; the City of Chicago portal timed out and the attempt was stopped |
| `code/01_classify_zones.py` | Assigns each taxi zone to the congestion zone, the 60th to 96th Street buffer, the airports or the comparison group, and checks the result against the MTA's list ([`data/classification/`](data/classification/README.md)) |
| `code/02_check_trip_files.py` | Checks every trip file against its logged SHA-256 and writes an inventory of rows and columns from the file footers ([`data/inventory/`](data/inventory/)) |
| `code/03_build_workbook.py` | Builds [`data/project_data_workbook.xlsx`](data/project_data_workbook.xlsx): one sheet per dataset, recalculated in Excel |
| `code/04_build_cells.py` | Applies the trip filter and builds the model inputs: requests and freed vehicles by taxi zone and 15-minute bin, and zone-to-zone travel times for September to November of 2021, 2023, 2024 and 2025 ([`data/model_inputs/`](data/model_inputs/README.md)) |
| `code/05_match.py` | The matching linear programme for one 15-minute bin, solved with HiGHS: unmatched requests, idle vehicles, empty travel and the value of an extra request or vehicle by zone; `--selftest` checks a three-zone example with a known solution |
| `code/06_run_matching.py` | Runs the matching model for every bin in each configuration the design needs (main, robustness and amendment alternatives) |
| `code/07_zone_week.py` | Aggregates the matching results to the zone-week outcomes of section 4 and computes the observed median wait from the trip records |
| `code/inference.py` | Fixed-effects regressions with zone-clustered errors and the wild cluster restricted bootstrap, including weighted zone-pair effects (both checked against a brute-force bootstrap) |
| `code/08_test2.py` | Test 2: main estimate, monthly event study, placebo, robustness and secondary outcomes |
| `code/09_test3.py` | Test 3 (Amendment 3): main and frozen regressions, permutation placebo, robustness, secondary outcomes, and the Holm adjustment across tests 2 and 3 |
| `code/10_map_tables.py` | Zone table for the maps: test 2 group, test 3 exposure and requests by taxi zone |
| `code/11_pair_week_fares.py` | Zone-pair by week fares, driver pay and rider totals by company, 2024 and 2025 (for test 1) |
| `code/12_test1.py` | Test 1: who pays the congestion fee, by company, with weighted zone-pair and week effects |
| `code/13_test4.py` | Test 4 (descriptive): monthly driver pay and base fare per mile in New York against the petrol price |
| `code/14_q3.py` | Question 3: fare per mile against the value of an extra request in the matching model, 2024 |
| `code/figures.R` | Figures in `output/figures/` from the tables in `output/tables/` |

Requirements: [`requirements.txt`](requirements.txt) for Python; R with ggplot2, tidyplots, ggdist, sf, patchwork and ggrepel for the figures. Raw data sources: [`data/raw/README.md`](data/raw/README.md). The trip records and the matching results are too large for the repository and are rebuilt by the scripts.

## Data terms

The repository contains tables derived from public data and, in the data workbook, some source values as published. The sources and their terms:

- NYC Taxi and Limousine Commission trip records and taxi zone files: public data sets under New York City's Open Data Law (Administrative Code, Title 23, Chapter 5), which makes them available without registration, licence requirement or restrictions on their use. TLC states that it makes no representations as to the accuracy of the trip data.
- Metropolitan Transportation Authority, Central Business District taxi zones, and NYSERDA weekly gasoline prices (compiled by NYSERDA from AAA daily prices): published on data.ny.gov under the OPEN-NY Terms of Use, which allow reuse without attribution or pre-approval.
- US Energy Information Administration, weekly New York City regular gasoline prices: public domain. Source: U.S. Energy Information Administration, series EMM_EPMR_PTE_Y35NY_DPG (downloaded 20 November 2026).

Sources, URLs and download dates for every file: [`data/raw/README.md`](data/raw/README.md).

## Author and license

Arian Nasrollahi Shiraz. Code is released under the [MIT License](LICENSE). Downloaded data are not committed.
