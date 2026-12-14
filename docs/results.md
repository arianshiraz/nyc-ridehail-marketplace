# Results

Results of the pre-specified tests in [`research_design.md`](research_design.md), frozen on 20 November 2026, with Amendments 1 to 3 and the correction notes in its section 9. Each section is dated and appears in the order the tests were run. Tables are in `output/tables/`, figures in `output/figures/`.

## Summary

- **Test 2 (main), the fee and matching.** After the fee started, the share of requests the matching model leaves unmatched rose by 0.41 percentage points in the congestion zone relative to the rest of the city (bootstrap p = 0.007; Holm-adjusted p = 0.014), against the predicted fall. There is no change at the fee's start; most of the estimate comes from October to December 2025. The observed wait fell by about 11 seconds.
- **Test 3 (main), fuel costs and matching.** In zones that rely more on vehicles from neighbouring zones, the unmatched share rises with the petrol price, as predicted, but the estimate is not distinguishable from zero (bootstrap p = 0.30; Holm-adjusted p = 0.30).
- **Test 1, who pays the fee.** Riders of liable trips paid more than the $1.50 fee: the rider's total rose $4.01 per trip at Uber and $1.85 at Lyft. Uber's base fare rose 7.4%, of which drivers received about a quarter; Lyft's drivers gained nothing.
- **Question 3, prices and scarcity.** Fares per mile are 0.64% higher per standard deviation of the model's value of an extra request with the pre-specified measure, and not at all when fares and miles are summed first, so the link most likely reflects the mix of trips taken when vehicles are scarce.
- **Test 4, fuel pass-through (descriptive).** Pay and fares per mile rose with petrol in early 2022 and kept rising after petrol fell; month-to-month changes are unrelated to the petrol price. The Chicago comparison could not be retrieved.


## Where the tests look (added 11 December 2026)

![Study zones for test 2 and exposure for test 3](../output/figures/fig3_maps.png)

Panel A shows the zones test 2 compares: the 38 zones in the congestion zone, in Manhattan south of 60th Street, against 207 zones elsewhere in the city, with the 12 buffer zones between 60th and 96th Streets, the two airports and three island zones kept out of the comparison. Panel B shows the exposure measure of test 3, the minutes of empty travel per matched request in September to November 2021. Most zones are below one minute, because most requests are served by vehicles freed in the same zone, which the design counts as costless. The highest values are in parks, cemeteries and other quiet zones, such as Green-Wood Cemetery (5.6 minutes), Broad Channel (5.2) and Great Kills Park (5.0), where few trips end and requests are served by vehicles from neighbouring zones. Across zones, exposure falls as the number of requests rises (correlation with the log of requests -0.72), so test 3 compares quiet zones with busy ones as much as distant zones with central ones.

## Test 2: the congestion fee and market efficiency (run 7 December 2026)

**Main result.** After the fee started, the share of requests that the matching model leaves unmatched rose in the congestion zone relative to the rest of the city, against the prediction of a fall. The difference-in-differences estimate is +0.41 percentage points (zone-clustered standard error 0.14; t-distribution p = 0.005; wild cluster restricted bootstrap p = 0.007, 9,999 draws). Before the fee the unmatched share in the congestion zone averaged 13.8%, so the rise is about 3% of its level. The sample has 38 zones in the congestion zone and 207 comparison zones over 104 weeks (25,449 zone-weeks). The test is two-sided, so it rejects no effect, and it still does after the Holm adjustment across the two main tests (adjusted p = 0.014).

![Event study of the unmatched share](../output/figures/fig1_test2_eventstudy.png)

**Timing.** The monthly event study does not show a change at the fee's start. Relative to December 2024, the months of 2024 average +0.30 points and January to September 2025 average +0.50 points, with every interval covering zero; October to December 2025 average +1.18 points, and November and December 2025 are the only months whose intervals exclude zero. Leaving out October to December 2025, which is not a pre-specified check, gives +0.23 points (standard error 0.15; bootstrap p = 0.15). The significant main estimate therefore rests mostly on the last three months of the sample, and these data do not say what changed then. December 2024 is a low month for the congestion zone relative to the others, which shifts every event-study coefficient up by the same amount but does not affect the main estimate.

**Placebo.** A false start on 1 July 2024, estimated on 2024 weeks only, gives -0.21 points (standard error 0.19; bootstrap p = 0.30).

**Travel times after the fee (pre-specified robustness).** Recomputing the outcome with travel times from September to November 2024 before the fee and September to November 2025 after it gives +0.25 points (standard error 0.33; bootstrap p = 0.49). The design predicted a more negative estimate than the main one, because this version includes faster traffic in the zone; the point estimate is 0.16 points lower, but the difference is far inside the sampling error, so the data cannot separate a travel-time effect.

**Other robustness checks.**

| Version | Estimate (points) | Standard error | Bootstrap p |
|---|---|---|---|
| Main (travel weight 1/10, 2023 travel times) | +0.41 | 0.14 | 0.007 |
| Travel weight 1/5 | +0.73 | 0.17 | below 0.001 |
| Travel weight 1/20 | +0.35 | 0.10 | 0.001 |
| 20-trip rule within zones (Amendment 2 alternative) | +0.41 | 0.14 | 0.005 |
| Frozen zone rule, island zones in the congestion zone (Amendment 1 alternative) | +0.40 | 0.14 | 0.007 |

The island zones have no requests in these weeks, so the frozen rule changes only the zone count (39 instead of 38). With a travel weight of 1/10, a match that needs more than 10 minutes of travel costs more than leaving the request unmatched and is never used, so the 15-minute limit of the design binds only with the weight of 1/20; with 1/5 matches across zones stop at 5 minutes, which leaves more requests unmatched.

**Secondary outcomes** (same regression):

| Outcome | Estimate | Standard error | Bootstrap p | Pre-fee mean, congestion zone |
|---|---|---|---|---|
| Idle share of freed vehicles | +0.18 points | 0.12 | 0.16 | 7.9% |
| Empty travel per matched request (minutes) | +0.033 | 0.009 | below 0.001 | 0.65 |
| Observed median wait (minutes) | -0.18 | 0.014 | below 0.001 | 3.74 |
| Value of an extra request | +0.0051 | 0.0020 | 0.015 | 0.654 |

The observed wait, measured from the trip records rather than the model, fell by about 11 seconds (5% of its level) in the congestion zone relative to the rest of the city. In the model, the value of an extra request and the value of an extra vehicle in the same zone are equal whenever a vehicle freed in the zone serves a request there, because a match within a zone costs nothing; in March 2024 they differ in 2 of the 740,887 zone-bins with a request. Under this design the two carry the same information, and only one is reported.

**Zones reported separately.** The 12 buffer zones (Manhattan between 60th and 96th Streets) show -0.51 points against the comparison zones (standard error 0.23; bootstrap p = 0.04). The 3 airport zones show +0.20 points (standard error 0.35); with three treated clusters this estimate is not informative.

**Limits.** The matching model holds travel times fixed in the main version and gives matches within a zone no cost, so its unmatched share measures the balance of requests and freed vehicles across zones, not service quality as riders experience it. The model's unmatched share rose while the observed wait fell. The estimates compare zones inside and outside the congestion zone; they do not identify the effect of the fee alone, because the car toll started on the same day and changed traffic in the same zones.

## Test 3: fuel costs and market efficiency (run 7 December 2026)

Test 3 follows Amendment 3: the December 2022 pay increase the frozen design relied on never took effect (correction note in the design, section 9), so the main regression has no break and the frozen version is reported alongside.

**Main result.** The estimate has the predicted sign but is not distinguishable from zero. The coefficient on exposure times fuel is +0.000122 (zone-clustered standard error 0.000102; t-distribution p = 0.23; wild cluster restricted bootstrap p = 0.30). Exposure is the empty travel per matched request in September to November 2021, which averages 1.01 minutes across zones with a standard deviation of 0.89 minutes; fuel is 100 times the log of the weekly price, which ranged from $2.91 to $4.98 a gallon within the sample (54 log points). At the point estimate, a change of that size would add 0.66 percentage points to the unmatched share of a zone one standard deviation more exposed than average, against a mean unmatched share of 13.0%; the 95% interval runs from -0.42 to +1.74 points. The sample has 256 zones (all but the three airports) over 156 weeks (39,936 zone-weeks).

**Holm adjustment across the two main tests.**

| Test | Estimate | Bootstrap p | Holm-adjusted p |
|---|---|---|---|
| Test 2: congestion zone x after the fee | +0.41 points | 0.007 | 0.014 |
| Test 3: exposure x fuel (Amendment 3) | +0.000122 | 0.30 | 0.30 |

**Permutation placebo.** Shuffling exposure across zones 1,000 times gives coefficients between -0.000062 and +0.000085 (2.5th to 97.5th percentiles); 4 of the 1,000 draws are as large in absolute value as the estimate (permutation p = 0.004). The two p-values answer different questions. The permutation test asks whether exposure matters at all, treating zones as exchangeable; the clustered errors and the bootstrap also allow each zone's unmatched share to drift over time in its own way. The most exposed zones are parks, cemeteries and other places with few trips of their own (Green-Wood Cemetery 5.6 minutes, Broad Channel 5.2, Great Kills Park 5.0), and zones in Staten Island (mean 1.67 minutes) and Queens (1.22) are more exposed than those in Manhattan (0.86), Brooklyn (0.78) and the Bronx (0.91). If such zones' unmatched shares moved differently from the rest over 2022 to 2024 for reasons that happen to track the fuel price, the permutation test would count that as a fuel effect. The bootstrap is the pre-specified inference for the main test.

![Permutation distribution and estimate](../output/figures/fig2_test3_permutation.png)

**Frozen specification.** With the break at the week of 19 December 2022, the coefficient on exposure times fuel is +0.000092 (bootstrap p = 0.59) and the break term is -0.000011 (bootstrap p = 0.47). As no pay change took place at that date, the break term has no pay interpretation.

**Robustness.**

| Version | Coefficient | Standard error | Bootstrap p |
|---|---|---|---|
| Main | +0.000122 | 0.000102 | 0.30 |
| With the March 2022 pay break (secondary) | +0.000114 | 0.000088 | 0.23 |
| NYSERDA fuel series | +0.000123 | 0.000108 | 0.34 |
| Travel weight 1/5 | +0.000006 | 0.000011 | 0.78 |
| Travel weight 1/20 | +0.000122 | 0.000091 | 0.25 |
| 20-trip rule within zones (Amendment 2 alternative) | +0.000118 | 0.000115 | 0.44 |

The March 2022 break term is +0.000008 (bootstrap p = 0.75). With a travel weight of 1/5 the model matches across zones only within 5 minutes, so exposure averages 0.007 minutes and carries almost no variation; that version cannot test the question.

**Secondary outcomes.** None is distinguishable from zero: idle share -0.000042 (bootstrap p = 0.44), empty travel +0.00032 minutes (p = 0.56), observed median wait +0.0018 minutes (p = 0.14), value of an extra request +0.000060 (p = 0.30).

**Limits.** Exposure comes from the matching model, which gives matches within a zone no travel cost, so it measures how much a zone relies on vehicles freed in neighbouring zones rather than total empty driving. Week effects absorb the fuel price itself, so the test speaks only to differences between zones; a citywide effect of fuel prices on matching is not identified here.

## Test 1: who pays the congestion fee (run 11 December 2026)

**Main result.** Riders of liable trips (pickup or drop-off in the congestion zone) paid more than the $1.50 fee, and the platforms, Uber especially, kept most of the difference. Relative to trips that are not liable, and within the same pickup and drop-off zones, the estimates per trip after the fee started are:

| Per trip | Uber | Lyft |
|---|---|---|
| Rider's total before tips | +$4.01 (0.12) | +$1.85 (0.05) |
| Base fare | +$2.33 (0.11), +7.4% | +$0.48 (0.05), +1.7% |
| Driver pay | +$0.63 (0.04), +2.8% | -$0.03 (0.03), -0.1% |
| Platform spread (base fare minus driver pay) | +$1.70 (0.08), +18.8% | +$0.51 (0.05), +7.7% |

Zone-clustered standard errors in brackets (clusters are pickup zones); percentages are of the pre-fee mean for liable trips. All bootstrap p-values are below 0.001 except Lyft's driver pay (p = 0.30). Uber's sample has 338 million trips in 65,417 zone pairs over 104 weeks, Lyft's 121 million in 63,857 pairs.

![Change per liable trip after the fee started](../output/figures/fig5_test1_incidence.png)

**Against full pass-through.** Full pass-through of the fee would leave the base fare and driver pay unchanged and raise the rider's total by $1.50. The data reject it for both platforms: the base fare rose, and the rider's total rose by $4.01 at Uber and $1.85 at Lyft. In the trip records the liable trips after the start carried a fee of $1.49 (Uber) and $1.47 (Lyft) on average; trips not classed as liable carried $0.04, the trips that only passed through the zone, which the records cannot identify. At Uber the rest of the rise in the rider's total is mostly the higher base fare and the sales tax and black car fund charges that scale with it; at Lyft the fee and the higher base fare together ($1.95) slightly exceed the estimated rise in the total, so the other charges fell a little. Of Uber's $2.33 rise in the base fare, $0.63 went to drivers and $1.70 to the platform; at Lyft drivers gained nothing.

**Comparison with Zhang, Sang and Wu (2025; journal version 2026, *Transportation Research Part A* 208, with the same results in its abstract; page numbers here refer to the SSRN version).** They estimate, for January to May 2025 against 2024 and by hour, base fares up by as much as 13 to 14% and driver pay by 2 to 8% at Uber, and smaller changes at Lyft (pp. 20-22). The estimates here, for a full year after the start and with zone-pair and week effects, point the same way and are smaller: Uber's base fare up 7.4% and driver pay 2.8%, Lyft's base fare up 1.7% and driver pay unchanged.

**Checks.** Clustering by drop-off zone instead gives standard errors of similar size and the same conclusions (Lyft driver pay p = 0.24). Without the four weeks of Lyft's January 2025 rider credit, Lyft's base fare rises $0.62, driver pay $0.05 (p = 0.08) and the rider's total $2.00. The frozen zone rule gives the same estimates, because the island zones have no trips.

**Limits.** The platform spread (base fare minus driver pay; `margin` in the tables) is not the platforms' profit margin: the trip records show neither incentives and promotions nor insurance, payment and other costs, so a wider spread means the platform keeps a larger share of the fare, which may or may not raise its profit. Zone-pair effects hold the route fixed but not the trip within it: if the fee removed shorter or quicker trips within a pair, part of the base-fare rise is a change in which trips remain, not in prices. The car toll began on the same day and sped up traffic in the zone, which would lower time-based fares, so it does not explain a rise. The design does not include an event study for test 1, so these estimates do not show when the changes appeared.

## Question 3: prices and the value of supply (run 11 December 2026)

**Main result.** Fares per mile are slightly higher where the matching model says an extra request is hardest to serve, as predicted, but the difference is small and does not survive a change in how fare per mile is averaged. In 8.5 million zone and 15-minute cells of 2024, with zone and hour-of-week effects, the coefficient of the log trip-weighted mean fare per mile on the value of an extra request is +0.0145 (zone-clustered standard error 0.0023; bootstrap p below 0.001). The value of a request ranges from 0 to 1 with a standard deviation of 0.44, so one standard deviation goes with fares 0.64% higher per mile, and moving from a cell where every request can be served (value 0) to one where an extra request goes unserved (value 1) goes with fares 1.5% higher.

**Check (not pre-specified).** Measuring fare per mile as total fare over total miles in the cell, which gives long trips more weight than the trip-weighted mean, gives -0.0003 (standard error 0.0022; bootstrap p = 0.90). The two measures differ only in how they weight trips of different length. The positive main estimate is therefore more likely a shift towards short trips when vehicles are scarce (short trips have a high fare per mile) than a higher price per mile for the same trip.

**The value of a request.** In 27% of cells an extra request has no value (it could be served by an idle vehicle) and in 32% its value is 1 (it would go unserved); the median is 0.70. The duals pile up at these two values because the matching problem has many tied solutions, and with zero-cost matching within a zone the value of a request equals the value of a vehicle in the same zone (test 2 section).

**Limits.** The platforms set prices before trips happen, on their own forecasts of supply and demand; the model's dual values are computed after the fact from completed trips and fixed travel times, so they measure scarcity only roughly. Neither measure separates price changes from changes in the mix of trips within a zone and hour.

## Test 4: pass-through of fuel costs, descriptive (run 11 December 2026)

![Pay and fares per mile against petrol prices](../output/figures/fig4_test4_pay_fuel.png)

**Main pattern.** Pay and fares per mile rose with petrol prices in the first half of 2022, then kept rising after petrol fell. From January to June 2022 the New York City petrol price rose 46% (from $3.36 to $4.90 a gallon), while driver pay per mile rose 16% (from $3.49 to $4.03) and the base fare per mile 16% (from $4.39 to $5.07), over months that include the 5.3% rise in the minimum pay rates on 1 March 2022. From June 2022 to December 2024 petrol fell 40% (to $2.93), while driver pay per mile rose a further 9% (to $4.40) and the base fare per mile 12% (to $5.70). Month to month, changes in pay and fares per mile are not correlated with changes in the petrol price (correlations between -0.03 and +0.06 for all trips and for each company).

**Pay-rule dates.** Driver pay per mile rose 6.4% from February to March 2022 (minimum rates +5.3% on 1 March), 6.0% from January to February 2023 (+6.39% on 1 February) and 2.1% from February to March 2024 (+3.49% on 1 March). The increase planned for 19 December 2022 did not take effect; pay per mile fell 9.5% from December 2022 to January 2023; the only other December in the series was followed by a fall of 5.3%.

**Chicago.** The design's comparison with Chicago, where the platforms added a fuel surcharge in 2022, could not be retrieved. The City of Chicago portal timed out when asked to total its trip records for a year or a month. A test query for one day (9 March 2022) returned after about four minutes, but a sample of one day per month then failed twice on its first day, and the attempt was stopped on 11 December 2026. The Chicago records would in any case have given fares only, rounded to $2.50 per trip, with no driver pay and no company.

**Limits.** These are monthly totals, without a comparison group or a model of costs. Pay per mile depends on the mix of trips (time per mile, airport and out-of-town trips) as well as on the pay rates, and the platforms pay above the minimum on many trips, so these series cannot show how much of a change in fuel costs reaches drivers or riders. The month-to-month correlations use 35 changes and are descriptive.
