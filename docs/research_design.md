# Tolls, fuel costs and pricing in New York City's ride-hail market

Research design

**Status:** draft of 17 November 2026, not frozen. No trip outcome data have been downloaded or examined. The design and the exposure measures are frozen, with a dated commit, before any outcome is analysed. Later changes are logged as dated amendments.

## 1. Questions

Two cost shocks reach New York City's app-based rides through different channels.

- **The congestion fee.** From 5 January 2025, every high-volume for-hire trip (Uber and Lyft) that enters, starts or ends in Manhattan's Congestion Relief Zone (south of and including 60th Street) carries a $1.50 per-trip charge paid by the passenger. Taxis pay $0.75. Private cars pay a daily toll, which also changes traffic speeds in the zone.
- **Fuel costs.** Drivers pay for fuel. In New York City the platforms do not set driver pay freely: the Taxi and Limousine Commission (TLC) sets a minimum pay per mile and per minute, adjusted each year for inflation. When fuel prices rose in March 2022, Uber and Lyft added fuel surcharges across the United States but not in New York City, citing the city's minimum pay rule. The TLC then raised the per-mile rate by 23.9% from 19 December 2022, citing drivers' operating costs.

The project asks three questions. Question 2 carries the main pre-specified tests (section 7).

1. **Incidence.** Who bears each cost: riders (the total paid), drivers (driver pay) or the platforms (the difference between the two)? How fast does each adjust?
2. **Market efficiency.** Did the fee and changes in fuel costs change how well drivers and riders line up across the city: waiting times, trips served, and the balance between supply and demand measured with an optimal transport model of the matching problem?
3. **Prices and the value of supply.** The optimal transport model gives the marginal value of an extra driver in each zone and time. Do the platforms' price differences across zones and hours follow these values?

## 2. Institutional facts and their sources

Each item is to be read in the primary source before it is cited in a paper.

| Fact | Source |
|---|---|
| $1.50 per-trip charge for high-volume for-hire trips, $0.75 for taxis and other for-hire vehicles, from 5 January 2025 | TLC Industry Notice 24-10; MTA, "Taxis and For-Hire Vehicles" (https://new.mta.info/tolls/congestion-relief-zone/taxi-fhv-tolls) |
| The trip records carry the charge in a `cbd_congestion_fee` field from January 2025 | TLC data dictionary, High Volume FHV trip records, 18 March 2025 |
| Minimum driver pay raised 5.3% in March 2022 (inflation formula); per-mile rate +23.93% and per-minute rate +7.42% from 19 December 2022 | TLC Industry Notice 22-03; TLC adopted rule on driver pay, 15 November 2022 |
| Uber's and Lyft's 2022 fuel surcharges excluded New York City | Uber newsroom, "New fuel surcharge"; NPR, 14 March 2022 |
| About 12% of licensed for-hire vehicles electric by 31 January 2025; about 20% of high-volume trips dispatched to them | TLC "Electrification in Motion" report (2024); New York City Council hearing, 19 March 2025 (secondary) |

## 3. Data

- **Trips:** TLC High Volume FHV trip records, February 2019 to the latest month, one row per completed trip: company, request, pickup and drop-off times, pickup and drop-off taxi zone (263 zones), miles and time, base fare, tolls, taxes and fees (including the congestion fee from 2025), tips and driver pay.
- **Limits of the trip data:** the time the driver arrived is recorded only for wheelchair-accessible trips, so the wait is measured from request to pickup. There is no driver identifier, so drivers' empty miles between trips cannot be followed and supply has to be modelled. Requests that were never completed do not appear.
- **Fuel prices:** weekly retail price of regular gasoline for New York City from the US Energy Information Administration (metropolitan-area definition) and from NYSERDA (city survey based on AAA prices). Only time-series variation is available, because there are no public station-level prices.
- **Travel times:** zone-to-zone median travel time from the trip records in a pre-period.
- **Electric vehicles:** aggregate shares from TLC reports. The trip records do not identify the vehicle.
- **Possible comparison city:** Chicago publishes ride-hail trip records with fares and tips, but with times rounded to 15 minutes and fares to $2.50.

## 4. Market model

The city is divided into cells (taxi zone by time bin). In each cell, demand is the number of requests and supply is the number of vehicles freed by drop-offs in the previous bin. For each bin, a linear programme moves supply to demand at minimum cost while penalising unmatched demand, following the graph-based equilibrium metric of Zhou et al. (2021) as described by Lyft's marketplace team:

minimise over γ ≥ 0: Σ_j | d_j − Σ_i γ_ij | + λ Σ_ij c_ij γ_ij, subject to Σ_j γ_ij ≤ s_i,

where d_j is demand in zone j, s_i supply in zone i, c_ij the travel time from i to j and λ the weight on travel cost. The solution gives, for each zone and bin, the local supply-demand gap, the expected empty travel per matched trip, and the dual values: the marginal value of one more vehicle or one more request in that zone. Aggregating the gaps gives demand-side and supply-side balance indices for the city or for groups of zones. The problem is convex. Restricting moves to zones within a travel-time limit keeps it sparse enough to solve for every bin.

## 5. Tests (draft; tests 2 and 3 are the main tests)

1. **Incidence of the congestion fee (replication).** Compare trips liable for the fee with other trips, before and after 5 January 2025, for the rider's total, the base fare, driver pay and the platform's margin, per trip and per mile, with fixed effects for zone pairs and weeks. Full pass-through to riders means the fee appears in the rider's total with no offsetting change in the base fare.
2. **The fee and market efficiency.** For zones inside and near the congestion zone against the rest of the city, an event study around January 2025 of requests, waits, travel speed, the balance indices and the dual values. Travel speed is reported separately because the car toll can shorten trips and waits on its own.
3. **Fuel costs and market efficiency.** Zones differ in how much empty travel their supply needs, measured in a pre-period by the expected empty travel per matched trip from the model. Regress weekly zone outcomes on the fuel price interacted with this exposure, with zone and week fixed effects, so that citywide shocks such as general inflation drop out. The two pay-rule changes of 2022 give dated breaks: if the December 2022 increase compensated drivers for fuel, the effect of fuel should shrink after it.
4. **Pass-through of fuel costs (secondary).** Driver pay per mile and base fare per mile against the fuel price, month by month, with breaks at the pay-rule changes. With one city and one fuel price series this test is descriptive.

Standard errors are clustered by zone and by week, with wild cluster bootstrap p-values. Placebo dates test each event study.

## 6. Threats

- The congestion fee was announced for June 2024, paused, and reinstated with a lower toll from January 2025, so riders and drivers may have adjusted in advance.
- Driver pay rules and fuel prices moved together in 2022, so the dated breaks in test 3 rely on the exact rule dates.
- Electric vehicles reduce the fuel exposure of part of the fleet over time, and the trip records cannot separate them.
- Supply is inferred from drop-offs. Drivers who log on, log off or wait without a trip are not observed.
- Recovery from COVID-19 dominates 2020 and 2021, which argues for starting the fuel analysis in 2021 or later.

## 7. Design choices (decided 17 November 2026)

1. **Main question:** market efficiency (question 2). Its pre-specified main tests are tests 2 and 3 below. Question 1 for the congestion fee becomes a replication of published work (section 8); fuel-cost incidence (test 4) and question 3 are secondary.
2. **Cells:** taxi zones by 15-minute bins.
3. **Supply:** vehicles freed by drop-offs in the previous 15-minute bin.
4. **Model limits:** a freed vehicle can serve requests up to 15 minutes of travel away. The weight on travel is set so that one unmatched request counts the same as 10 minutes of empty travel; 5 and 20 minutes are robustness checks.
5. **Windows:** congestion fee, January 2024 to December 2025 (a full year either side of 5 January 2025, so seasons can be compared); fuel, January 2022 to December 2024 (after the recovery from COVID-19, covering the 2022 price spike and both pay-rule changes).
6. **Fuel price series:** the US Energy Information Administration's weekly New York City retail price of regular gasoline is the main series; NYSERDA's weekly series is a robustness check.
7. **Comparison city:** Chicago is used only for one descriptive comparison of fuel-cost pass-through, where the platforms added a fuel surcharge in 2022, not for the main tests.

Still to write before freezing: the exact outcome definitions, the pre-periods for travel times and exposure, the predicted signs, and the inference for each test.

## 8. Literature (checked 17 November 2026)

Verified against the paper or its official abstract page:

- Zhou, F., S. Luo, X. Qie, J. Ye and H. Zhu (2021), "Graph-Based Equilibrium Metrics for Dynamic Supply-Demand Systems With Applications to Ride-sourcing Platforms", *Journal of the American Statistical Association* 116(536), 1688-1699 (arXiv:2102.05805). Defines the metric as the optimal value of an unbalanced transport problem solved as a linear programme.
- Chin, A. and Z. Qin (2023), "A Unified Representation Framework for Rideshare Marketplace Equilibrium and Efficiency", arXiv:2302.14358. The supply-side and demand-side version (SD-GEM) described in Lyft's engineering post, with tests for efficiency gains.

Found but read only through search summaries (to read in full before citing):

- Zhang, Sang and Wu, "Congestion Pricing in New York City: Effects on Ride-Hailing, Transit, and Welfare" (SSRN 5549128; a journal version appears in *Transportation Research Part A*, 2026). Uses TLC trip records and Lyft's temporary $1.50 rider credit in January 2025: Uber trips fell up to about 6%, Lyft trips rose during the credit, base fares and platform revenue per trip rose while driver pay gained little.
- Pandey, Guler and Gayah (2026), *Findings*: Uber and Lyft trips fell about 6% in the first 14 weeks (as cited by a public code repository; not yet located).
- A study in *Transportation Research Part A* (2024) of the 2019 ride-hail surcharge below 96th Street: trips fell, traffic speeds barely changed.
- Koustas, Parrott and Reich (2020), "New York City's Gig Driver Pay Standard: Effects on Drivers, Passengers, and the Companies", and Parrott and Reich (2018), the analysis behind the minimum pay rule.
- Weinandy and Ryan (2021), *Journal of Industry, Competition and Trade*: fuel prices reduce ride-hail trips more than taxi trips because ride-hail drivers can cut supply.

Implication for the design: the volume and fare effects of the congestion fee, including who bears it, are already studied with the same trip records. What the found literature does not do is measure the fee's or fuel costs' effect on how well supply and demand line up (the optimal transport measures and their dual values), or how fuel costs pass through under a regulated minimum pay rule. Question 1 for the congestion fee becomes a replication and a check; the contribution lies in question 2, in fuel-cost incidence under the pay rule, and in question 3.
