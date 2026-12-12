# Matching model inputs

Built on 23 November 2026 by `code/04_build_cells.py` from the 52 monthly trip-record files, following section 4 of the research design (frozen on 20 November 2026), before any outcome of the pre-specified tests was computed.

## Trip filter

A trip is used if its pickup and drop-off zones are both in 1 to 263, its `trip_miles`, `trip_time` and `base_passenger_fare` are positive, and `access_a_ride_flag` is not "Y". The flag is blank for about half the records and "N" for most of the rest; only "Y" marks a paratransit trip.

Of 991,493,780 trips, 948,109,183 (95.6%) pass. The kept share is between 94.2% and 96.4% in every monthly file. Most removed trips have an unknown zone (264 or 265): 41,808,940 trips, 4.2%. Fares that are not positive remove 967,890 trips, paratransit 507,399, distances that are not positive 160,400 and times that are not positive 158; a trip can fail several filters. Counts by file are in [`../inventory/trip_filters.csv`](../inventory/trip_filters.csv).

## Cells (not committed)

One row per taxi zone and 15-minute bin with at least one request or freed vehicle: `d` is the number of trips requested in the bin with pickup in the zone, `s` the number of trips that ended in the zone in the previous bin. The 52 monthly partitions (174 MB of parquet) are kept with the trip files, in `E:/research-data/nyc-ridehail-marketplace/derived/cells/` (set by `DERIVED_DIR`), and are rebuilt by the script.

[`../inventory/cell_summary.csv`](../inventory/cell_summary.csv) gives the count of cells, bins and zones and the totals of `d` and `s` by month. Checks:

- Requests counted in cells total 948,107,309, which is 1,874 fewer than the trips kept: requests made in August 2021 whose trips are in the September 2021 file fall before the first bin.
- Every month has all its 15-minute bins except March of each year, which lacks 3: timestamps are local clock time, and the hour skipped when daylight saving time starts has (almost) no records. In November the repeated hour is counted once, so its bins hold two hours of trips.
- The first bin, 1 September 2021 00:00, has no freed vehicles because no August 2021 file is used.

## Travel times (committed)

`travel_times_sepnov{year}.csv` for 2021, 2023, 2024 and 2025: for each origin and destination zone, the number of trips requested from September to November of that year, the median `trip_time` in minutes, and `reachable` = 1 if the pair has at least 20 trips. The matching model allows a match between two different zones where the pair has at least 20 trips and a median of at most 15 minutes. A match within a zone is always allowed and has zero travel cost (design section 4 and Amendment 2).

| Period | Zone pairs | Pairs with 20+ trips | Share of trips in those pairs | Pairs of different zones where a match is allowed |
|---|---|---|---|---|
| Sep-Nov 2021 | 62,476 | 45,841 | 99.7% | 4,082 |
| Sep-Nov 2023 | 62,625 | 47,279 | 99.8% | 3,638 |
| Sep-Nov 2024 | 62,876 | 47,723 | 99.8% | 3,611 |
| Sep-Nov 2025 | 62,806 | 47,701 | 99.8% | 3,557 |

In addition, each of the 263 zones can be matched with itself. Under the 20-trip rule, 11 to 13 zones per period would lose that match; Amendment 2 of the research design (7 December 2026) keeps it, and results are also reported with the rule applied within zones.

The 2021 table is used for the fuel analysis (test 3), the 2023 table for the congestion-fee analysis (test 2), and the 2024 and 2025 tables for the robustness version of test 2.

The within-zone median trip is about 6 minutes in each period. The design's zero cost for matches within a zone therefore understates empty travel for those matches; this follows the frozen specification and is noted here for the results.

## Observed wait (zone-week, not committed)

`code/07_zone_week.py --wait` writes the median minutes from request to pickup by pickup zone and week (`DERIVED_DIR/zone_week/observed_wait.parquet`), over the trips that pass the filter above, as section 4 specifies. In 10,245,603 of those trips (1.1%; 6,741,113 Uber and 3,504,490 Lyft) the recorded pickup time is earlier than the request time, by a median of 8 minutes. The design does not address this, so the main measure keeps them. The file also holds their count per zone-week and an alternative median without them, for a check that is not pre-specified. Leaving them out raises the zone-week median by 0.03 minutes on average (median wait about 4.2 minutes), and by more than half a minute in 0.1% of zone-weeks.

## What the travel weight implies

With one unmatched request counted as 10 minutes of empty travel (lam = 1/10), a match that needs more than 10 minutes of travel costs more than leaving the request unmatched, so the optimum never uses it; the one-week check (2 to 8 October 2023) found no flow on such arcs. The 15-minute limit therefore binds only in the lam = 1/20 robustness version. With lam = 1/5 the effective limit is 5 minutes.
