# Zone classification

`zone_classification.csv` assigns each of the 263 TLC taxi zones to a group for tests 1 and 2. It is built by `code/01_classify_zones.py` from the raw files listed in [`../raw/README.md`](../raw/README.md), following the rule in the research design (section 5), which was frozen on 20 November 2026. It was built on 20 November 2026, before any trip outcome data were downloaded.

## Rule

- `crz`: a Manhattan zone whose centroid lies south of 60th Street.
- `buffer`: a Manhattan zone whose centroid lies between 60th and 96th Streets. Left out of test 2 and reported separately.
- `airport`: Newark (1), JFK (132) and LaGuardia (138). Left out of tests 2 and 3 and reported separately.
- `comparison`: every other zone.

Column `group` applies this rule as frozen. Column `group_amended` applies Amendment 1 of the research design (20 November 2026): zones 103, 104 and 105 are `excluded_island` and left out of tests 1 and 2. `group_amended` is the main version; results are also reported with `group`.

Zones 264 ("Unknown") and 265 ("Outside of NYC") have no polygon and are dropped from all tests.

Centroids are computed in the shapefile's planar coordinates (US feet). Each street is a straight line fitted to its centerline vertices; no vertex lies more than 18 ft (60th Street) or 26 ft (96th Street) from its fitted line. `dist_north_of_60th_ft` and `dist_north_of_96th_ft` give each centroid's signed distance from those lines, positive to the north.

## Result and cross-check

| Group | Frozen rule (`group`) | Amendment 1 (`group_amended`) |
|---|---|---|
| `crz` | 41 | 38 |
| `excluded_island` | 0 | 3 |
| `buffer` | 12 | 12 |
| `airport` | 3 | 3 |
| `comparison` | 207 | 207 |

`in_mta_cbd_list` marks the 38 zones in the MTA's own list of taxi zones in the Central Business District (data.ny.gov dataset yfdc-w5jh). The rule and the MTA list agree on all 38. The rule adds three zones the MTA list does not contain: 103, 104 and 105, which together form "Governor's Island/Ellis Island/Liberty Island". These islands lie south of 60th Street but have no road connection to the Manhattan street grid. Amendment 1 leaves them out, after which the congestion-zone group matches the MTA list zone for zone. Midtown North (163) is the only zone whose centroid lies within 1,000 ft of either street line; it is in the MTA list.

The buffer holds Central Park, Lenox Hill East and West, Lincoln Square East and West, Roosevelt Island, Upper East Side North and South, Upper West Side North and South, and Yorkville East and West.
