# S10 purchasing, tax and support measures (E55 to E60)

Run `22264dee98530b26`. Status PASS. Costs of 30 Nov 2026 as reported; 13% VAT inside the price is assumed; IEHD is unknown and left out.

**Supplier offers, group shares and delivery rates are invented.** They show how the answer is built and what it depends on. Shares of paths are conditional on the S08 model and on the event, never probabilities for Bolivia. No measure is ranked or recommended.

## 1. Stated costs on one benchmark (E55)

BOB per litre before tax, against the government's build-up. The benchmark is a world price: a lower one is a different date, grade or exchange rate, not a saving.

| Build-up | Stated gap | Benchmark, not a saving | Premium, freight, import | Margin | Gap on the same benchmark | Same, if the benchmark gap is exchange rate | Same, leaving out the import line | Pump price on the same benchmark |
|---|---|---|---|---|---|---|---|---|
| Governor's proposal as stated, margins 0.40 (low end) | -1.11 | -0.35 | -0.36 | -0.40 | -0.76 | -0.65 | -0.48 | 17.99 |
| Governor's proposal as stated, margins 0.90 (high end) | -0.61 | -0.35 | -0.36 | 0.10 | -0.26 | -0.15 | 0.02 | 18.56 |

## 2. A year without VAT (E56, E57)

| Treatment of VAT already paid on purchases | Largest price cut | VAT still in the price | Treasury loses | Rise when VAT returns |
|---|---|---|---|---|
| Zero rate: VAT paid on purchases is returned | 2.45 | 0.00 | 2.45 | 14.94% |
| Exempt sale, VAT already paid on half the cost | 1.23 | 1.23 | 1.23 | 6.95% |
| Exempt sale, VAT paid at the border on all but the margin | 0.12 | 2.33 | 0.12 | 0.65% |

With costs unchanged and a cap of 0.60 a month, the price needs 5 months to catch up after VAT returns at once. The fund pays BOB 705M of VAT meanwhile.

**Who keeps the cut.** Twelve months, BOB million.

| Credit | Who is exempt | Cut passed to the price | Exempt share of sales | Price gap between sellers | Treasury loses | Buyers gain | Sellers gain |
|---|---|---|---|---|---|---|---|
| REFUNDED | EVERYONE | 0% | 100% | 0.00 | 6,265 | 0 | 6,265 |
| REFUNDED | EVERYONE | 50% | 100% | 0.00 | 6,265 | 3,133 | 3,133 |
| REFUNDED | EVERYONE | 100% | 100% | 0.00 | 6,265 | 6,265 | 0 |
| REFUNDED | PRIVATE_ONLY | 0% | 20% | 0.00 | 1,253 | 0 | 1,253 |
| REFUNDED | PRIVATE_ONLY | 50% | 60% | 1.23 | 3,759 | 1,880 | 1,880 |
| REFUNDED | PRIVATE_ONLY | 100% | 60% | 2.45 | 3,759 | 3,759 | 0 |
| REFUNDED | PUBLIC_ONLY | 0% | 80% | 0.00 | 5,012 | 0 | 5,012 |
| REFUNDED | PUBLIC_ONLY | 50% | 95% | 1.23 | 5,952 | 2,976 | 2,976 |
| REFUNDED | PUBLIC_ONLY | 100% | 95% | 2.45 | 5,952 | 5,952 | 0 |
| HALF_LOST | EVERYONE | 0% | 100% | 0.00 | 3,133 | 0 | 3,133 |
| HALF_LOST | EVERYONE | 50% | 100% | 0.00 | 3,133 | 1,566 | 1,566 |
| HALF_LOST | EVERYONE | 100% | 100% | 0.00 | 3,133 | 3,133 | 0 |
| HALF_LOST | PRIVATE_ONLY | 0% | 20% | 0.00 | 627 | 0 | 627 |
| HALF_LOST | PRIVATE_ONLY | 50% | 60% | 0.61 | 1,880 | 940 | 940 |
| HALF_LOST | PRIVATE_ONLY | 100% | 60% | 1.23 | 1,880 | 1,880 | 0 |
| HALF_LOST | PUBLIC_ONLY | 0% | 80% | 0.00 | 2,506 | 0 | 2,506 |
| HALF_LOST | PUBLIC_ONLY | 50% | 95% | 0.61 | 2,976 | 1,488 | 1,488 |
| HALF_LOST | PUBLIC_ONLY | 100% | 95% | 1.23 | 2,976 | 2,976 | 0 |
| IMPORT_VAT_LOST | EVERYONE | 0% | 100% | 0.00 | 313 | 0 | 313 |
| IMPORT_VAT_LOST | EVERYONE | 50% | 100% | 0.00 | 313 | 157 | 157 |
| IMPORT_VAT_LOST | EVERYONE | 100% | 100% | 0.00 | 313 | 313 | 0 |
| IMPORT_VAT_LOST | PRIVATE_ONLY | 0% | 20% | 0.00 | 63 | 0 | 63 |
| IMPORT_VAT_LOST | PRIVATE_ONLY | 50% | 60% | 0.06 | 188 | 94 | 94 |
| IMPORT_VAT_LOST | PRIVATE_ONLY | 100% | 60% | 0.12 | 188 | 188 | 0 |
| IMPORT_VAT_LOST | PUBLIC_ONLY | 0% | 80% | 0.00 | 251 | 0 | 251 |
| IMPORT_VAT_LOST | PUBLIC_ONLY | 50% | 95% | 0.06 | 298 | 149 | 149 |
| IMPORT_VAT_LOST | PUBLIC_ONLY | 100% | 95% | 0.12 | 298 | 298 | 0 |

**The holiday on 10,000 ordinary S08 paths, 36 months.** Every litre is served, full pass-through of the cut, purchase VAT refunded. `CAP_TOTAL` limits the whole price. `CAP_NET_OF_TAX` lets the tax change through at once.

| Plan | Rule | Mean largest monthly rise | Mean rise in the first month after | Fund needs more than its 1.5bn | VAT lost, M | Paid less at the pump, M | Fund worse off, M |
|---|---|---|---|---|---|---|---|
| VAT stays at 13% | PASS_THROUGH | 4.84 | — | 52% | — | — | — |
| VAT stays at 13% | CAP_TOTAL | 0.60 | — | 69% | — | — | — |
| VAT stays at 13% | CAP_NET_OF_TAX | 0.60 | — | 69% | — | — | — |
| No VAT for 12 months, then 13% at once | PASS_THROUGH | 5.11 | 2.86 | 51% | 6,513 | 6,512 | 0 |
| No VAT for 12 months, then 13% at once | CAP_TOTAL | 0.60 | 0.47 | 66% | 6,832 | 8,389 | 1,557 |
| No VAT for 12 months, then 13% at once | CAP_NET_OF_TAX | 2.64 | 2.64 | 68% | 6,322 | 5,952 | -370 |
| No VAT for 12 months, then back in 12 equal steps | PASS_THROUGH | 4.70 | 0.37 | 51% | 9,916 | 9,916 | 0 |
| No VAT for 12 months, then back in 12 equal steps | CAP_TOTAL | 0.60 | 0.12 | 63% | 9,883 | 10,814 | 932 |
| No VAT for 12 months, then back in 12 equal steps | CAP_NET_OF_TAX | 0.83 | 0.27 | 68% | 9,501 | 8,914 | -587 |

## 3. Buying differently (E60)

**Cheapest feasible mix from the invented offers.** Change against today's premium and freight, BOB per litre before tax.

| Stress | Most per supplier and route | Deliverable | Suppliers | Routes | Change in cost |
|---|---|---|---|---|---|
| All offers available | 100% | 100% | 70% / 30% / 0% | 80% / 20% / 0% | -0.28 |
| All offers available | 60% | 100% | 60% / 40% / 0% | 60% / 40% / 0% | -0.20 |
| All offers available | 50% | 100% | 50% / 50% / 0% | 50% / 50% / 0% | -0.14 |
| All offers available | 40% | 100% | 40% / 40% / 20% | 40% / 40% / 20% | 0.03 |
| Supplier A can deliver half as much | 100% | 100% | 30% / 60% / 10% | 80% / 20% / 0% | -0.16 |
| Supplier A can deliver half as much | 60% | 100% | 30% / 60% / 10% | 60% / 40% / 0% | -0.10 |
| Supplier A can deliver half as much | 50% | 100% | 30% / 50% / 20% | 50% / 50% / 0% | -0.04 |
| Supplier A can deliver half as much | 40% | 100% | 30% / 40% / 30% | 40% / 40% / 20% | 0.08 |
| Supplier A is gone | 100% | 100% | 0% / 60% / 40% | 80% / 20% / 0% | 0.00 |
| Supplier A is gone | 60% | 100% | 0% / 60% / 40% | 60% / 40% / 0% | 0.06 |
| Supplier A is gone | 50% | 90% | not feasible | not feasible | — |
| Supplier A is gone | 40% | 80% | not feasible | not feasible | — |
| Route A is closed | 100% | 90% | not feasible | not feasible | — |
| Route A is closed | 60% | 90% | not feasible | not feasible | — |
| Route A is closed | 50% | 90% | not feasible | not feasible | — |
| Route A is closed | 40% | 80% | not feasible | not feasible | — |
| Supplier A and route A are both gone | 100% | 90% | not feasible | not feasible | — |
| Supplier A and route A are both gone | 60% | 90% | not feasible | not feasible | — |
| Supplier A and route A are both gone | 50% | 90% | not feasible | not feasible | — |
| Supplier A and route A are both gone | 40% | 80% | not feasible | not feasible | — |

**Options with nothing happening.** BOB per litre.

| Option | Premium | Freight | Import | Margin | Stock | Net change | Pump price | Status of the change |
|---|---|---|---|---|---|---|---|---|
| Today's programme | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 18.86 | NONE |
| Cheapest mix, no concentration limit | -0.13 | -0.15 | 0.00 | 0.00 | 0.00 | -0.28 | 18.54 | INVENTED_OFFERS |
| At most 40% per supplier and per route | 0.00 | 0.03 | 0.00 | 0.00 | 0.00 | 0.03 | 18.90 | INVENTED_OFFERS |
| Today's programme with 30 days of stock, not 10 | 0.00 | 0.00 | 0.00 | 0.00 | 0.12 | 0.12 | 19.00 | ASSUMED_COST |
| Both: 40% limit and 30 days of stock | 0.00 | 0.03 | 0.00 | 0.00 | 0.12 | 0.15 | 19.04 | INVENTED_OFFERS |
| Governor's stated costs, margins 0.40 | -0.29 | 0.21 | -0.28 | -0.40 | 0.00 | -0.76 | 17.99 | REPORTED_NOT_VERIFIED |
| Governor's stated costs, margins 0.90 | -0.29 | 0.21 | -0.28 | 0.10 | 0.00 | -0.26 | 18.56 | REPORTED_NOT_VERIFIED |

**Cost of 20 more days of stock.**

| Assumption | USD to buy it, M | BOB to buy it, M | Finance a year, M | Storage a year, M | Net BOB/L |
|---|---|---|---|---|---|
| LOW | 186 | 2,185 | 131 | 59 | 0.074 |
| MID | 186 | 2,185 | 219 | 99 | 0.124 |
| HIGH | 186 | 2,185 | 328 | 158 | 0.190 |

**Litres not served, mean share, rule `PASS_THROUGH`.** Given each event, over 36 months. In brackets, the share of paths where the fund misses a payment.

| Option | ORDINARY | WAR_ONLY | SHORTAGE_ONLY | LINKED |
|---|---|---|---|---|
| Today's programme | 10.4% (50%) | 17.4% (66%) | 20.7% (70%) | 43.0% (92%) |
| Cheapest mix, no concentration limit | 10.1% (50%) | 16.8% (65%) | 20.2% (69%) | 42.3% (92%) |
| At most 40% per supplier and per route | 10.4% (50%) | 17.5% (66%) | 20.7% (70%) | 43.2% (92%) |
| Today's programme with 30 days of stock, not 10 | 7.9% (51%) | 11.1% (66%) | 13.5% (71%) | 24.2% (92%) |
| Both: 40% limit and 30 days of stock | 7.9% (51%) | 11.2% (66%) | 13.5% (71%) | 24.3% (92%) |
| Governor's stated costs, margins 0.40 | 10.0% (50%) | 16.8% (66%) | 20.0% (69%) | 42.9% (92%) |
| Governor's stated costs, margins 0.90 | 10.0% (50%) | 16.8% (66%) | 20.0% (69%) | 42.9% (92%) |

**Litres not served, mean share, rule `CAP_060`.** Given each event, over 36 months. In brackets, the share of paths where the fund misses a payment.

| Option | ORDINARY | WAR_ONLY | SHORTAGE_ONLY | LINKED |
|---|---|---|---|---|
| Today's programme | 22.7% (68%) | 48.3% (90%) | 41.8% (88%) | 74.2% (97%) |
| Cheapest mix, no concentration limit | 22.6% (68%) | 47.5% (89%) | 41.5% (88%) | 73.8% (97%) |
| At most 40% per supplier and per route | 22.7% (68%) | 48.4% (90%) | 41.8% (88%) | 74.3% (97%) |
| Today's programme with 30 days of stock, not 10 | 16.1% (68%) | 30.7% (90%) | 29.5% (89%) | 63.4% (97%) |
| Both: 40% limit and 30 days of stock | 16.1% (68%) | 30.8% (90%) | 29.5% (89%) | 63.5% (97%) |
| Governor's stated costs, margins 0.40 | 22.6% (68%) | 48.9% (90%) | 41.4% (88%) | 74.3% (97%) |
| Governor's stated costs, margins 0.90 | 22.6% (68%) | 48.9% (90%) | 41.4% (88%) | 74.3% (97%) |

**Litres not served, mean share, rule `ADAPTIVE`.** Given each event, over 36 months. In brackets, the share of paths where the fund misses a payment.

| Option | ORDINARY | WAR_ONLY | SHORTAGE_ONLY | LINKED |
|---|---|---|---|---|
| Today's programme | 13.7% (58%) | 28.9% (84%) | 26.1% (79%) | 66.4% (96%) |
| Cheapest mix, no concentration limit | 13.5% (58%) | 28.2% (84%) | 25.6% (78%) | 65.6% (96%) |
| At most 40% per supplier and per route | 13.8% (58%) | 29.0% (84%) | 26.1% (79%) | 66.5% (96%) |
| Today's programme with 30 days of stock, not 10 | 9.5% (58%) | 17.1% (84%) | 16.5% (79%) | 46.1% (96%) |
| Both: 40% limit and 30 days of stock | 9.5% (58%) | 17.2% (85%) | 16.6% (79%) | 46.2% (96%) |
| Governor's stated costs, margins 0.40 | 13.5% (58%) | 28.9% (85%) | 25.5% (78%) | 66.5% (96%) |
| Governor's stated costs, margins 0.90 | 13.5% (58%) | 29.0% (85%) | 25.5% (78%) | 66.5% (96%) |

**Lost suppliers and closed routes, middle and worst cases, with pass-through.** Million litres not served in 25 months: mean over 10 start dates, lowest and highest in brackets. The date decides which cargoes are at sea, so one date alone can mislead.

| Case | TODAY | CHEAPEST | SPREAD | TODAY_STOCK_30 | SPREAD_STOCK_30 | GOVERNOR_LOW | GOVERNOR_HIGH |
|---|---|---|---|---|---|---|---|
| GS03_HIGH_1M | 48 (35 to 70) | 118 (105 to 140) | 14 (0 to 35) | 0 (0 to 0) | 0 (0 to 0) | 48 (35 to 70) | 48 (35 to 70) |
| GS03_HIGH_3M | 114 (98 to 126) | 293 (266 to 322) | 57 (35 to 63) | 0 (0 to 0) | 0 (0 to 0) | 114 (98 to 126) | 114 (98 to 126) |
| GS03_HIGH_6M | 183 (168 to 210) | 585 (560 to 637) | 113 (91 to 119) | 0 (0 to 0) | 0 (0 to 0) | 181 (168 to 210) | 181 (168 to 210) |
| GS03_MID_1M | 8 (0 to 28) | 28 (28 to 28) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 8 (0 to 28) | 8 (0 to 28) |
| GS03_MID_3M | 28 (28 to 28) | 48 (42 to 56) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 28 (28 to 28) | 28 (28 to 28) |
| GS03_MID_6M | 28 (28 to 28) | 76 (70 to 84) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 28 (28 to 28) | 28 (28 to 28) |
| GS04_HIGH_180D | 768 (700 to 1,134) | 824 (700 to 1,190) | 768 (700 to 1,134) | 584 (560 to 630) | 584 (560 to 630) | 768 (700 to 1,134) | 768 (700 to 1,134) |
| GS04_HIGH_30D | 162 (70 to 672) | 211 (70 to 707) | 162 (70 to 672) | 0 (0 to 0) | 0 (0 to 0) | 162 (70 to 672) | 162 (70 to 672) |
| GS04_HIGH_90D | 418 (315 to 889) | 459 (315 to 889) | 418 (315 to 889) | 228 (175 to 280) | 228 (175 to 280) | 418 (315 to 889) | 418 (315 to 889) |
| GS04_MID_180D | 372 (280 to 784) | 340 (315 to 350) | 372 (280 to 784) | 189 (140 to 210) | 189 (140 to 210) | 372 (280 to 784) | 372 (280 to 784) |
| GS04_MID_30D | 66 (0 to 623) | 24 (0 to 70) | 66 (0 to 623) | 0 (0 to 0) | 0 (0 to 0) | 66 (0 to 623) | 66 (0 to 623) |
| GS04_MID_90D | 208 (105 to 714) | 147 (105 to 175) | 208 (105 to 714) | 24 (0 to 70) | 24 (0 to 70) | 208 (105 to 714) | 208 (105 to 714) |
| GS08_HIGH_30D | 98 (70 to 140) | 116 (105 to 140) | 74 (35 to 105) | 0 (0 to 0) | 0 (0 to 0) | 98 (70 to 140) | 98 (70 to 140) |
| GS08_HIGH_7D | 1 (0 to 14) | 0 (0 to 0) | 1 (0 to 14) | 0 (0 to 0) | 0 (0 to 0) | 1 (0 to 14) | 1 (0 to 14) |
| GS08_HIGH_90D | 483 (420 to 560) | 532 (490 to 560) | 398 (315 to 455) | 223 (175 to 280) | 131 (105 to 175) | 483 (420 to 560) | 483 (420 to 560) |
| GS08_MID_30D | 10 (0 to 35) | 24 (0 to 70) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 10 (0 to 35) | 10 (0 to 35) |
| GS08_MID_7D | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) |
| GS08_MID_90D | 225 (175 to 308) | 311 (280 to 350) | 127 (70 to 210) | 7 (0 to 35) | 0 (0 to 0) | 225 (175 to 308) | 225 (175 to 308) |

## 4. A voucher programme that cannot overspend (E58)

Small worked examples in BOB.

| Case | Appropriation | Administration | Paid | Unspent | Valid but unmet | Leakage found later | Waiting list | Promised beyond the budget | Owed beyond it |
|---|---|---|---|---|---|---|---|---|---|
| Enough money | 2000.00 | 160.00 | 1440.00 | 400.00 | 0.00 | 0.00 | 0 | 0.00 | 0.00 |
| Repeated, late, over-limit and ineligible claims | 2000.00 | 160.00 | 599.98 | 1240.02 | 0.00 | 200.00 | 0 | 0.00 | 0.00 |
| Twice as many claims as money, first come first served | 1000.00 | 100.00 | 900.00 | 0.00 | 900.00 | 0.00 | 0 | 900.00 | 0.00 |
| The same claims, every claim of a month cut alike | 1000.00 | 100.00 | 900.00 | 0.00 | 900.00 | 0.00 | 0 | 900.00 | 0.00 |
| No voucher without money set aside; the rest wait | 1000.00 | 100.00 | 800.00 | 100.00 | 0.00 | 0.00 | 5 | 0.00 | 0.00 |

## 5. The same budget, four ways (E59)

Where each BOB 100 goes with the middle assumptions. The last column is the lowest and highest over all the invented ranges.

| Instrument | Administration | Unspent | Kept by sellers | Vulnerable people | Others | Vulnerable, range | Spending capped |
|---|---|---|---|---|---|---|---|
| Lower VAT on all diesel | 0 | 0 | 0 | 18 | 82 | 0 to 37 | no |
| Cash to vulnerable people | 8 | 18 | 0 | 59 | 15 | 26 to 82 | yes |
| Capped litres for small farms, rural homes and transport | 12 | 26 | 0 | 20 | 42 | 3 to 52 | yes |
| Payment to public transport for lower fares | 5 | 10 | 23 | 24 | 38 | 4 to 58 | yes |

**Break-even.** Cash matches the VAT cut in its middle case with an uptake of 25%, and in its best case with 50%.

**In the war case** the net cost rises BOB 4.80 a litre for six months. Holding the price for everyone costs BOB 6,184M. Vulnerable people bear 18% of the rise (5% to 37%), BOB 1,308M. Cash that fully covers it needs a budget of BOB 2,221M (420M to 10,327M).

## Run checks

| Check | Result | Detail |
|---|---|---|
| E55_BRIDGE_ADDS_UP | pass | benchmark, cost lines, margin and tax add up exactly; the benchmark is never a saving |
| E56_EXIT_RISE | pass | price rises 14.9425% when VAT returns and the net price is unchanged |
| E56_EQUALS_S08_SIMULATOR | pass | without a holiday the monthly walk gives the S08 simulator's prices and fund need, within 1 BOB |
| E57_LOSS_FULLY_ASSIGNED | pass | 27 cases: treasury loss = lower prices + seller margin |
| E58_LEDGER | pass | 5 programmes: money adds up, never above the appropriation, no sale paid twice |
| E58_EVERY_OUTCOME_SHOWN | pass | outcomes exercised: DUPLICATE, LIMIT_USED, NOT_ISSUED, PAID, PART_PAID, UNMET, WRONG_MONTH |
| E59_EQUAL_BUDGET | pass | 12 budget lines, each split into five uses that add up exactly |
| E60_SAME_SHOCKS | pass | 28 option and overlay pairs use the same 10000 paths |
| E60_ENGINE_IDENTITIES | pass | 21 of 1890 physical runs pass every S03, S04 and S06 identity |
| E60_SAME_DEMAND | pass | every option is asked for the same litres in the same case |
| E60_SAVINGS_LABELLED | pass | no option's cost change is presented as verified |
