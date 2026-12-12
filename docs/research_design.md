# Tolls, fuel costs and pricing in New York City's ride-hail market

Research design

**Status:** frozen on 20 November 2026 (git tag `design-frozen-2026-11-20`). No trip outcome data had been downloaded or examined at the freeze. Any later change is logged as a dated amendment in section 9, and results are reported under both the frozen and the amended specification.

## 1. Questions

Two cost shocks reach New York City's app-based rides through different channels.

- **The congestion fee.** From 5 January 2025, every high-volume for-hire trip (Uber and Lyft) that enters, starts or ends in Manhattan's Congestion Relief Zone (south of and including 60th Street) carries a $1.50 per-trip charge paid by the passenger. Taxis pay $0.75. Private cars pay a daily toll, which also changes traffic speeds in the zone.
- **Fuel costs.** Drivers pay for fuel. In New York City the platforms do not set driver pay freely: the Taxi and Limousine Commission (TLC) sets a minimum pay per mile and per minute, adjusted each year for inflation. When fuel prices rose in March 2022, Uber and Lyft added fuel surcharges across the United States but not in New York City, citing the city's minimum pay rule. The TLC then raised the per-mile rate by 23.9% from 19 December 2022, citing drivers' operating costs.

The project asks three questions. Question 2 carries the main pre-specified tests (section 5).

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

**Trips used.** All high-volume for-hire trips in the TLC records with pickup and drop-off in taxi zones 1 to 263, positive trip miles, trip time and base fare, excluding trips administered for the MTA's paratransit service (`access_a_ride_flag = Y`). Pooled and wheelchair-accessible trips are kept.

**Cells.** Taxi zone z by 15-minute bin b. Demand d(z,b) is the number of trips requested in bin b (by `request_datetime`) with pickup in zone z. Supply s(z,b) is the number of trips that ended in bin b−1 (by `dropoff_datetime`) with drop-off in zone z: vehicles freed and available in bin b.

**Travel times.** c(i,j) is the median `trip_time`, in minutes, of trips from zone i to zone j in a fixed pre-period: September to November 2021 for the fuel analysis and September to November 2023 for the congestion-fee analysis, so that travel times do not move with the shocks studied. Zone pairs with fewer than 20 trips in the pre-period count as unreachable. Matching within a zone has zero travel cost. For the robustness version of test 2 (section 5), weeks before the fee use travel times from September to November 2024 and weeks after it use travel times from September to November 2025, the same months one year either side of the fee; the 20-trip rule applies in each period.

**Matching problem.** For each bin, γ(i,j) ≥ 0 is the number of freed vehicles in zone i assigned to requests in zone j, allowed only when c(i,j) ≤ 15 minutes. The linear programme is

minimise Σ_j u(j) + λ Σ_i,j c(i,j) γ(i,j)
subject to Σ_i γ(i,j) + u(j) = d(j) for every j, Σ_j γ(i,j) ≤ s(i) for every i, u(j) ≥ 0,

with λ = 1/10 per minute, so that one unmatched request costs the same as 10 minutes of empty travel (λ = 1/5 and 1/20 as robustness). This is the unbalanced transport problem behind the graph-based equilibrium metric of Zhou et al. (2021), written as a matching problem: unmatched demand u(j) is penalised directly, and supply left idle is measured from the solution. It is solved with the HiGHS solver.

**Outputs per zone and bin.** Unmatched demand u(j); idle supply v(i) = s(i) − Σ_j γ(i,j); empty travel per matched request in zone j, e(j) = Σ_i c(i,j) γ(i,j) / Σ_i γ(i,j); and the dual values of the demand and supply constraints, the marginal value of one more request in j and of one more freed vehicle in i.

**Zone-week outcomes.** Weeks run Monday to Sunday.
- Unmatched share: Σ_b u(z,b) / Σ_b d(z,b). This is the primary outcome of both main tests.
- Idle share: Σ_b v(z,b) / Σ_b s(z,b).
- Empty travel: request-weighted mean of e(z,b), in minutes.
- Observed wait: median minutes from `request_datetime` to `pickup_datetime` of trips requested in zone z.
- Dual values: request-weighted mean of the demand and supply duals.

## 5. Tests

Tests 2 and 3 are the main tests, each with one primary outcome (the unmatched share). Each is a two-sided test at the 5% level, and the two are also reported with a Holm adjustment across them. All other outcomes and tests are secondary.

**Common inference.** Standard errors clustered by zone, with wild cluster restricted bootstrap p-values (Webb weights, 9,999 draws, seed 20261117). Airport zones (Newark 1, JFK 132, LaGuardia 138) are excluded from tests 2 and 3, because airport trips follow queues and fees of their own, and reported separately.

**Congestion-zone classification.** A taxi zone is in the Congestion Relief Zone if its centroid lies in Manhattan south of 60th Street, using the TLC zone shapefile. Manhattan zones with centroids between 60th and 96th Streets form a buffer that is excluded from test 2 and reported separately. The classification is made and committed before any outcome is computed.

**Test 1 (replication): incidence of the congestion fee.** Trips aggregated to zone pair by week, January 2024 to December 2025. A trip is liable if its pickup or drop-off zone is in the congestion zone (trips that only pass through cannot be identified). For each outcome Y (base fare per trip, driver pay per trip, platform margin per trip = base fare minus driver pay, and the rider's total before tips),

Y(pair,w) = α(pair) + δ(w) + β · Liable(pair) · Post(w) + ε,

where Post(w) = 1 from the week starting 6 January 2025, estimated separately for Uber and Lyft and weighted by trips. Full pass-through of the fee to riders means β for the base fare and for driver pay is zero, and β for the rider's total is $1.50. Results are compared with Zhang, Sang and Wu.

**Test 2 (main): the congestion fee and market efficiency.** Zone-week panel, January 2024 to December 2025, congestion-zone zones against the rest of the city outside the buffer and airports:

Y(z,w) = α(z) + δ(w) + β · CRZ(z) · Post(w) + ε.

Prediction: β < 0 for the unmatched share. The fee lowers ride-hail requests in the zone, mostly short and low-fare trips (Zhang, Sang and Wu 2025, pp. 18-19), while longer trips, which bring vehicles into the zone from elsewhere, are largely unaffected. Requests in the zone then fall more than the vehicles freed there, so each request has more freed vehicles nearby. With travel times held fixed, this prediction excludes any gain from faster traffic. An event study by month (December 2024 as reference) checks for movement before the fee. Placebo: the same regression with a false start on 1 July 2024, using 2024 data only.

*Robustness: travel times after the fee.* The same regression with the outcomes recomputed from the period-specific travel times (section 4). This version adds any change in travel times between the two periods, so it includes the effect of faster traffic in the zone, along with any citywide change in traffic that the week effects do not remove. Prediction: β more negative than in the main version. The gap between the two estimates is reported as the part of the efficiency change that comes from travel times. This version is not part of the Holm adjustment.

**Test 3 (main): fuel costs and market efficiency.** Zone-week panel, January 2022 to December 2024. Exposure X(z) is the empty travel per matched request in zone z in September to November 2021, standardised across zones. Fuel f(w) is 100 times the log of the EIA weekly New York City price of regular gasoline in week w.

Y(z,w) = α(z) + δ(w) + γ1 · X(z) · f(w) + γ2 · X(z) · f(w) · After(w) + ε,

where After(w) = 1 from the week starting 19 December 2022, when the per-mile minimum pay rose 23.9%. Week effects absorb every citywide change, including the fuel price itself. Predictions: γ1 > 0 for the unmatched share (when fuel is dearer, zones whose supply needs long empty trips lose more matches) and γ2 < 0 (the pay increase offsets part of the fuel cost). The March 2022 pay change is a secondary break. Placebo: X(z) is permuted at random across zones 1,000 times (seed 20261117), giving a permutation distribution for γ1.

**Test 4 (secondary): pass-through of fuel costs.** Monthly series, January 2022 to December 2024, of driver pay per mile and base fare per mile against the monthly mean fuel price, with breaks in March and December 2022. Descriptive only. Chicago's trip records give one comparison of the same series where the platforms added a fuel surcharge in 2022.

**Question 3 (secondary): prices and the value of supply.** For each zone and bin, the log of the trip-weighted mean base fare per mile of trips requested there is regressed on the demand dual value, with zone and hour-of-week fixed effects, in the pre-fee year 2024. Prediction: a positive coefficient, if platform prices rise where an extra request is hardest to serve.

## 6. Threats

- The congestion fee was announced for June 2024, paused, and reinstated with a lower toll from January 2025, so riders and drivers may have adjusted in advance.
- Driver pay rules and fuel prices moved together in 2022, so the dated breaks in test 3 rely on the exact rule dates.
- Electric vehicles reduce the fuel exposure of part of the fleet over time, and the trip records cannot separate them.
- Lyft credited riders $1.50, offsetting the fee, during January 2025, with each credit redeemable within one week; Uber gave no credit (Zhang, Sang and Wu 2025, p. 2). The paper gives no exact start and end dates, so test 1 reports Lyft with and without the weeks of 6 January to 2 February 2025.
- The toll raised traffic speeds in the zone: average speeds rose about 15% and travel times on trips to or within the zone fell about 8% (Cook et al. 2025, as summarised in Zhang, Sang and Wu 2025). Travel times in the matching model are fixed at the pre-period, so test 2 measures the change in where requests and freed vehicles are, not the effect of faster travel. A robustness version with travel times measured after the fee adds that effect (section 5).
- Supply is inferred from drop-offs. Drivers who log on, log off or wait without a trip are not observed.
- Recovery from COVID-19 dominates 2020 and 2021, which argues for starting the fuel analysis in 2021 or later.

## 7. Design choices (decided 17 and 20 November 2026)

1. **Main question:** market efficiency (question 2). Its pre-specified main tests are tests 2 and 3 (section 5). Question 1 for the congestion fee becomes a replication of published work (section 8); fuel-cost incidence (test 4) and question 3 are secondary.
2. **Cells:** taxi zones by 15-minute bins.
3. **Supply:** vehicles freed by drop-offs in the previous 15-minute bin.
4. **Model limits:** a freed vehicle can serve requests up to 15 minutes of travel away. The weight on travel is set so that one unmatched request counts the same as 10 minutes of empty travel; 5 and 20 minutes are robustness checks.
5. **Windows:** congestion fee, January 2024 to December 2025 (a full year either side of 5 January 2025, so seasons can be compared); fuel, January 2022 to December 2024 (after the recovery from COVID-19, covering the 2022 price spike and both pay-rule changes).
6. **Fuel price series:** the US Energy Information Administration's weekly New York City retail price of regular gasoline is the main series; NYSERDA's weekly series is a robustness check.
7. **Comparison city:** Chicago is used only for one descriptive comparison of fuel-cost pass-through, where the platforms added a fuel surcharge in 2022, not for the main tests.
8. **Travel times after the fee (decided 20 November 2026):** test 2 keeps travel times fixed at their 2023 values, and a robustness version uses travel times from September to November 2024 before the fee and September to November 2025 after it (sections 4 and 5).

## 8. Literature (checked 17 November 2026)

Verified against the paper or its official abstract page:

- Zhou, F., S. Luo, X. Qie, J. Ye and H. Zhu (2021), "Graph-Based Equilibrium Metrics for Dynamic Supply-Demand Systems With Applications to Ride-sourcing Platforms", *Journal of the American Statistical Association* 116(536), 1688-1699 (arXiv:2102.05805). Defines the metric as the optimal value of an unbalanced transport problem solved as a linear programme.
- Chin, A. and Z. Qin (2023), "A Unified Representation Framework for Rideshare Marketplace Equilibrium and Efficiency", arXiv:2302.14358. The supply-side and demand-side version (SD-GEM) described in Lyft's engineering post, with tests for efficiency gains.
- Zhang, Y., Y. Sang and M. Wu (2025), "Congestion Pricing in New York City: Effects on Ride-Hailing, Transit, and Welfare", SSRN working paper 5549128, posted 30 September 2025 (full text read 17 November 2026; the SSRN version is marked as a preprint not peer reviewed, and no journal version was found). TLC trip records for January to May of 2024 and 2025, aggregated to origin-destination pair by hour; a trip is treated if its pickup or drop-off zone is in the zone, from 5 January 2025 (pp. 6-7). Uber trips fell by up to 6% and Lyft trips rose 2 to 5% during Lyft's January credit. Trips with base fares under $10 fell about 36% (p. 22). For Uber, base fare per trip rose by up to 13 to 14%, driver pay by 2 to 8% and platform revenue by 8 to 19%, partly because short trips dropped out (pp. 20-22). Test 1 replicates the per-trip outcomes over a longer window.

Found but read only through search summaries (to read in full before citing):

- Pandey, Guler and Gayah (2026), *Findings*: Uber and Lyft trips fell about 6% in the first 14 weeks (as cited by a public code repository; not yet located).
- Li, Y. and D. Vignon (2024), "Do Ride-Hailing Congestion Fees in NYC Work? Evidence from the 2019 Surcharge", *Transportation Research Part A* 190, 104274 (reference as listed in Zhang, Sang and Wu 2025): trips fell, traffic speeds barely changed.
- Cook, C., A. Kreidieh, S. Vasserman, H. Allcott, N. Arora, F. van Sambeek, A. Tomkins and E. Turkel (2025), "The Short-Run Effects of Congestion Pricing in New York City", NBER Working Paper 33584 (reference and summary as listed in Zhang, Sang and Wu 2025): speeds in the zone rose about 15%.
- Koustas, Parrott and Reich (2020), "New York City's Gig Driver Pay Standard: Effects on Drivers, Passengers, and the Companies", and Parrott and Reich (2018), the analysis behind the minimum pay rule.
- Weinandy and Ryan (2021), *Journal of Industry, Competition and Trade*: fuel prices reduce ride-hail trips more than taxi trips because ride-hail drivers can cut supply.

Implication for the design: the volume and fare effects of the congestion fee, including who bears it, are already studied with the same trip records. What the found literature does not do is measure the fee's or fuel costs' effect on how well supply and demand line up (the optimal transport measures and their dual values), or how fuel costs pass through under a regulated minimum pay rule. Question 1 for the congestion fee becomes a replication and a check; the contribution lies in question 2, in fuel-cost incidence under the pay rule, and in question 3.

## 9. Amendments

**Amendment 1 (20 November 2026): island zones left out of the congestion zone.** Applying the zone rule of section 5 put taxi zones 103, 104 and 105 ("Governor's Island/Ellis Island/Liberty Island") in the congestion zone, because they are Manhattan zones south of 60th Street. These islands have no road connection to the Manhattan street grid, and the MTA's own list of taxi zones in the Central Business District (data.ny.gov dataset yfdc-w5jh) does not include them. From this amendment, the three zones are left out of tests 1 and 2, the two tests that use the congestion-zone classification. With this change the classification matches the MTA list zone for zone (38 zones). The amendment was made after the classification was built and before any trip outcome data were downloaded. Tests 1 and 2 are also reported under the frozen rule, with the three zones in the congestion zone.

**Amendment 2 (7 December 2026): matches within a zone are always allowed.** Section 4 sets the travel cost of a match within a zone to zero and treats zone pairs with fewer than 20 trips in the pre-period as unreachable, but does not say whether the 20-trip rule also applies to a zone paired with itself. From this amendment it does not: a vehicle freed in a zone can always serve a request in the same zone. The question arose when the travel-time tables were built, before the matching model was run and before any outcome was computed. It concerns 11 to 13 of the 263 zones in each pre-period, mostly parks, islands and airports, which have few trips within the zone. Results are also reported with the 20-trip rule applied within zones.

**Correction (7 December 2026): the December 2022 pay increase did not take effect.** Sections 1, 2 and 5 state that the per-mile minimum pay rose 23.9% from 19 December 2022. That is wrong. TLC Industry Notice 22-05 (14 December 2022) says that Uber "successfully petitioned a judge to halt the new rates" and that "no new pay rates will go into effect" on 19 December 2022; drivers were referred to the rates effective 1 March 2022 ($1.161 per mile and $0.529 per minute, a 5.3% inflation adjustment, NYC Mayor's Office, 11 February 2022). Industry Notice 23-02 (19 January 2023) raised the per-mile and per-minute minimums by 6.39%, the 2022 change in the CPI-W, from 1 February 2023 (non-wheelchair: $1.234 per mile, $0.564 per minute). The index of industry notices lists 24-02, a 3.49% increase from 1 March 2024 (title read, notice not yet read). The TLC's rates page gives $1.283 per mile from 1 March 2026, below the $1.439 that a 23.93% increase on $1.161 would give, so the increase approved on 15 November 2022 does not appear to have taken effect in that form. For test 3 this means that After(w), dated 19 December 2022, marks no change in pay. The correction was found before test 3 was run; how test 3 treats it is to be decided, and recorded as an amendment, before any test 3 estimate is computed. Sources: https://www.nyc.gov/assets/tlc/downloads/pdf/industry-notices/industry_notice_22_05_english.pdf, https://www.nyc.gov/assets/tlc/downloads/pdf/industry-notices/industry_notice_23_02_english.pdf, https://www.nyc.gov/site/tlc/about/industry-notices.page, https://www.nyc.gov/site/tlc/about/driver-pay-rates.page, https://www.nyc.gov/mayors-office/news/2022/02/mayor-adams-delivers-raise-essential-gig-workers.

**Amendment 3 (7 December 2026): test 3 without the December 2022 break.** Following the correction above, the main test 3 regression drops the After(w) term: Y(z,w) = α(z) + δ(w) + γ1 · X(z) · f(w) + ε, with γ1 > 0 predicted for the unmatched share and γ1 the coefficient used in the Holm adjustment with test 2. The frozen regression, with After(w) from the week of 19 December 2022, is also reported, and its γ2 is read as marking no pay change. The March 2022 pay change remains a secondary break, as in section 5. The amendment was made before any test 3 estimate was computed; test 2 had been run.

**Note (11 December 2026): the Chicago comparison for test 4 could not be retrieved.** The City of Chicago portal timed out on every aggregation of its Transportation Network Providers trip records (a full year, a month and a single day), and the attempt was stopped. Test 4 is reported for New York alone. The Chicago records contain fares rounded to $2.50 and no driver pay or company field, so the comparison would have covered fares only.

**Correction (12 December 2026): literature checked against the original sources.** Section 8 listed six references read only through summaries, and section 6 cites one of them. Each was checked on its publisher, repository or official page on 12 December 2026; the corrections are:

- Zhang, Sang and Wu: a journal version exists, Zhang, Y., Y. Sang and M. Wu (2026), "Congestion pricing in New York city: Effects on ride-hailing and transit", *Transportation Research Part A: Policy and Practice* 208 (doi:10.1016/j.tra.2026.104966). Its abstract reports the same results as the SSRN version read in full (Uber trips down by up to 6%, Lyft up 2 to 5% during its credit, overall ride-hailing down 0.5 to 1.5%, subway ridership up about 1%). Page numbers in this design and in the results refer to the SSRN version.
- Pandey, A., I. Guler and V. Gayah (2026), "The Effect of the New York City Congestion Toll on Trips Served by Transportation Network Companies", *Findings*, February 2026 (doi:10.32866/001c.155761). Over weeks 1 to 14 of 2025 against the same weeks of 2024, total ride-hail trips fell 5.95%, shared trips requested 38.08% and shared trips matched 50.87%. Section 8's "Uber and Lyft trips fell about 6%" refers to all ride-hail trips together.
- Li, Y. and D. Vignon (2024), "Do ride-hailing congestion fees in NYC work?", *Transportation Research Part A* 190, 104274 (doi:10.1016/j.tra.2024.104274). The title has no subtitle; section 8 added one. After the 2019 surcharge, ride-hailing trips fell about 11% (Lyft 17%, Uber about 9%, yellow cabs 8%) with no matching fall in congestion.
- Cook, C., A. Kreidieh, S. Vasserman, H. Allcott, N. Arora, A. Tomkins, E. Turkel and F. van Sambeek, "The Network-Wide Effects of Congestion Pricing: Evidence from New York City", NBER Working Paper 33584 (March 2025, revised August 2026; doi:10.3386/w33584). The current version subsumes the earlier draft titled "The Short-Run Effects of Congestion Pricing in New York City" and reports that "the toll raised cordon-area speeds by 11%". The 15% speed rise and 8% fall in travel times cited in section 6 come from the earlier draft as summarised by Zhang, Sang and Wu; the current figure is 11%, and the travel-time figure was not checked in the current version.
- Koustas, D., J. A. Parrott and M. Reich (2020), "New York City's Gig Driver Pay Standard: Effects on Drivers, Passengers, and the Companies", UC Berkeley Institute for Research on Labor and Employment and Center for New York City Affairs, December 2020. Preliminary findings: average gross hourly driver pay rose 8.8% in the first year, passenger fares rose 5.9% from June 2018 to June 2019, waiting times fell by about one minute, and the companies absorbed part of the pay rise through lower effective commission rates.
- Parrott, J. A. and M. Reich (2018), "An Earnings Standard for New York City's App-based Drivers", UC Berkeley Institute for Research on Labor and Employment, report for the New York City Taxi and Limousine Commission, July 2018. It analysed a proposed earnings floor of $17.22 an hour and found about 85% of drivers below it.
- Weinandy, T. J. and M. J. Ryan (2021), "Flexible Ubers and Fixed Taxis: the Effect of Fuel Prices on Car Services", *Journal of Industry, Competition and Trade* 21(2), 139-168 (doi:10.1007/s10842-020-00351-3). In New York City a 1% rise in fuel prices is associated with 0.367% to 0.486% fewer ride-hail trips and 0.033% to 0.088% more taxi trips. A correction to the article (21(2), 169) exists and was not read.

None of these corrections changes a test; the results note cites the current figures.

**Correction (12 December 2026): institutional facts checked, and the Chicago note.** The facts in section 2 were read in their primary sources on 12 December 2026:

- The fee: TLC Industry Notice 24-10 (5 December 2024) states that from 5 January 2025 the charge for trips dispatched by high-volume for-hire services (Lyft and Uber) is $1.50 per trip and for taxis, street hail liveries and other for-hire bases $0.75, paid by the passenger, for each trip "to, from, within, or through" the Congestion Relief Zone (Manhattan south of and including 60th Street, excluding the FDR Drive, the West Side Highway and the Hugh L. Carey Tunnel connections). The MTA's taxi and for-hire page gives the same charges. Confirmed.
- The trip records: the TLC data dictionary for High Volume FHV trip records dated 18 March 2025 defines `cbd_congestion_fee` as the "per-trip charge for MTA's Congestion Relief Zone starting Jan. 5, 2025". Confirmed.
- Fuel surcharges: Uber's newsroom post of 11 March 2022 announced a temporary surcharge of $0.45 or $0.55 per trip from 16 March 2022 and states that trips starting in New York City are excluded, because drivers there received a 5.3% increase in the minimum earnings standard on 1 March 2022. Confirmed for Uber. The exclusion of New York City from Lyft's surcharge was not confirmed: the NPR article of 14 March 2022 could not be retrieved.
- Electric vehicles: the TLC report "Electrification in Motion" (September 2024) states that the share of trips in an electric vehicle went from 2% to more than 11% between January 2023 and June 2024. At the City Council's transportation committee on 19 March 2025, TLC Commissioner David Do said that 12,635 of the 105,873 licensed for-hire vehicles (12%) were electric as of 31 January 2025 (machine transcript, a secondary source). Section 2's "about 20% of high-volume trips dispatched to them" is wrong: in the same testimony the 20% refers to trips dispatched to electric and wheelchair-accessible vehicles together.

The note of 11 December 2026 says the Chicago portal timed out on "a single day". That is inaccurate: requests for a year and for a month timed out, a test query for one day (9 March 2022) returned after about four minutes, and the planned sample of one day per month failed twice on its first day before the attempt was stopped.

**Note (12 December 2026): the two items left open above.**

- Lyft's 2022 fuel surcharge: Scripps News reports, citing a Lyft blog post, that Lyft added 55 cents to each ride from the week after 16 March 2022 for at least 60 days and that "the surcharge is not applicable in New York City due to a recent 5.3% increase in the minimum earnings standard for drivers there" (Nevada was also excluded, for regulatory reasons). NPR's article of 14 March 2022 (updated 16 March) describes Lyft's surcharge but states the New York City exclusion only for Uber. Lyft's own post could not be retrieved (the Lyft site refused automated access). The exclusion is therefore supported by a secondary source quoting Lyft, not by Lyft's own text.
- The correction to Weinandy and Ryan (2021): published 11 March 2021, it states that "Equation 15 in the Appendix section is listed as a markup code" and that the original article has been corrected. It is a typesetting fix and does not change the results cited in section 8 or above.

Neither item changes a test or a result.
