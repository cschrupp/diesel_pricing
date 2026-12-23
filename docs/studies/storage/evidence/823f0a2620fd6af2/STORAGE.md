# Storage and refill timing, run 823f0a2620fd6af2

Status: **PASS**. 10,000 paths, 36 months, pump price rule PASS_THROUGH. Shares are conditional on the assumed model and event. They are **not probabilities for Bolivia**.

## Litres not served, tanks kept full

| Reserve, days | ORDINARY | WAR | SHORTAGE | LINKED |
|---:|---:|---:|---:|---:|
| 5 | 8.9% | 11.0% | 13.4% | 17.3% |
| 10 | 8.6% | 10.7% | 12.9% | 16.1% |
| 15 | 8.4% | 10.5% | 12.7% | 15.6% |
| 20 | 8.3% | 10.4% | 12.5% | 15.3% |
| 30 | 8.0% | 10.1% | 12.3% | 15.0% |
| 45 | 7.8% | 9.9% | 12.0% | 14.7% |
| 60 | 7.5% | 9.7% | 11.7% | 14.4% |
| 90 | 7.0% | 9.3% | 11.2% | 13.8% |

## Refill rules with tanks for 30 days

Cost is finance less trading result, USD million a year, on ordinary paths. Tanks cost the same for every rule.

| Rule | Cost | Against STEADY (95%) | Not served, ORDINARY | Not served, WAR | Not served, SHORTAGE | Not served, LINKED |
|---|---:|---:|---:|---:|---:|---:|
| STEADY | -0.4 |  | 8.05% | 10.15% | 12.32% | 15.02% |
| CHEAP | 3.7 | +4.1 (+3.4 to +4.8) | 8.27% | 10.24% | 12.55% | 15.35% |
| DOLLARS | -0.4 | +0.0 (+0.0 to +0.0) | 8.05% | 10.15% | 12.32% | 15.02% |
| WARNING | -3.3 | -2.9 (-3.3 to -2.6) | 8.16% | 10.35% | 12.37% | 15.25% |
| CHEAP_OR_WARNING | -1.0 | -0.6 (-0.9 to -0.3) | 8.13% | 10.30% | 12.34% | 15.17% |
| PLANNER | -36.9 | -36.6 (-37.0 to -36.1) | 8.15% | 10.31% | 12.63% | 15.80% |

## Rule fixed before the run

| Rule | Cost against STEADY, BASE | Cost against STEADY, MEAN_REVERTING | Most extra litres not served | Adopted |
|---|---:|---:|---:|---|
| CHEAP | +4.1 (+3.4 to +4.8) | -13.2 (-13.4 to -12.9) | 0.33% | no |
| DOLLARS | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | 0.00% | no |
| WARNING | -2.9 (-3.3 to -2.6) | -12.2 (-12.5 to -11.8) | 0.23% | yes |
| CHEAP_OR_WARNING | -0.6 (-0.9 to -0.3) | -7.0 (-7.2 to -6.7) | 0.16% | yes |

## What timing alone is worth, dollars never short

Gain over holding the floor, BOB per litre sold. PERFECT knows every future price.

| Prices | Reserve | PERFECT | CHEAP | STEADY |
|---|---:|---:|---:|---:|
| BASE | 15 | +0.069 | -0.008 | -0.010 |
| BASE | 20 | +0.138 | -0.015 | -0.020 |
| BASE | 30 | +0.248 | -0.026 | -0.040 |
| BASE | 45 | +0.361 | -0.033 | -0.068 |
| BASE | 60 | +0.446 | -0.039 | -0.096 |
| BASE | 90 | +0.576 | -0.054 | -0.150 |
| MEAN_REVERTING | 15 | +0.043 | -0.014 | -0.031 |
| MEAN_REVERTING | 20 | +0.087 | -0.028 | -0.061 |
| MEAN_REVERTING | 30 | +0.153 | -0.052 | -0.121 |
| MEAN_REVERTING | 45 | +0.213 | -0.080 | -0.207 |
| MEAN_REVERTING | 60 | +0.253 | -0.105 | -0.291 |
| MEAN_REVERTING | 90 | +0.301 | -0.154 | -0.448 |
| OBSERVED_2007_2026 | 15 | +0.035 | -0.006 | -0.011 |
| OBSERVED_2007_2026 | 20 | +0.069 | -0.012 | -0.021 |
| OBSERVED_2007_2026 | 30 | +0.124 | -0.024 | -0.042 |
| OBSERVED_2007_2026 | 45 | +0.181 | -0.043 | -0.074 |
| OBSERVED_2007_2026 | 60 | +0.224 | -0.067 | -0.106 |
| OBSERVED_2007_2026 | 90 | +0.291 | -0.119 | -0.172 |

## Cost of each size

USD million. Yearly cost is finance and tanks at the middle building cost, with no gain or loss from prices.

| Reserve, days | Extra fuel | New tanks, m3 | Building (low, middle, high) | Yearly cost | Lost litres per ordinary year, M | Extra per crisis, M |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 0 | 0 | 0, 0, 0 | 0.0 | 233 | 662 |
| 10 | 46 | 0 | 0, 0, 0 | 3.2 | 226 | 595 |
| 15 | 93 | 34,711 | 5, 11, 17 | 7.8 | 221 | 569 |
| 20 | 139 | 69,711 | 10, 23, 35 | 12.3 | 217 | 558 |
| 30 | 232 | 139,711 | 21, 45, 70 | 21.1 | 212 | 550 |
| 45 | 372 | 244,711 | 37, 79, 122 | 33.4 | 204 | 544 |
| 60 | 511 | 349,711 | 52, 113, 175 | 44.5 | 197 | 542 |
| 90 | 790 | 559,711 | 84, 181, 280 | 64.9 | 184 | 534 |

Cost per litre kept, step by step, with one crisis every 10 years:

- 5 to 10 days: USD 0.23
- 10 to 15 days: USD 0.63
- 15 to 20 days: USD 0.97
- 20 to 30 days: USD 1.36
- 30 to 45 days: USD 1.54
- 45 to 60 days: USD 1.47
- 60 to 90 days: USD 1.53

## Best size in days, ordinary shortages counted

Columns: harm of one litre not served, in USD, beyond the fuel itself. In brackets: sizes with at least 95% of the best saving.

| Years between crises | 0.5 | 1 | 2 | 5 |
|---:|---:|---:|---:|---:|
| 5 | 15 (10, 15) | 20 (20) | 90 (90) | 90 (90) |
| 10 | 10 (10) | 20 (15, 20) | 90 (90) | 90 (90) |
| 20 | 10 (10) | 15 (15, 20) | 90 (90) | 90 (90) |
| 40 | 10 (10) | 15 (15) | 90 (90) | 90 (90) |

## Best size in days, ordinary shortages left out

Columns: harm of one litre not served, in USD, beyond the fuel itself. In brackets: sizes with at least 95% of the best saving.

| Years between crises | 0.5 | 1 | 2 | 5 |
|---:|---:|---:|---:|---:|
| 5 | 10 (10) | 15 (15) | 20 (15, 20) | 20 (20, 30) |
| 10 | 10 (10) | 10 (10) | 15 (15) | 20 (15, 20) |
| 20 | 5 (5) | 10 (10) | 10 (10) | 15 (15) |
| 40 | 5 (5) | 5 (5) | 10 (10) | 10 (10) |

## How orders are placed matters more than tanks

War and dollar shortage from month 3, stock in place from the first day. PLAN is the S08 schedule: fixed orders, never cancelled. STEADY replaces what was sold.

| Pump price rule | Orders | 10 days | 30 days |
|---|---|---:|---:|
| PASS_THROUGH | PLAN | 43.0% | 24.2% |
| PASS_THROUGH | STEADY | 17.7% | 15.1% |
| CAP_060 | PLAN | 74.2% | 63.4% |
| CAP_060 | STEADY | 71.6% | 59.0% |
| ADAPTIVE | PLAN | 66.4% | 46.1% |
| ADAPTIVE | STEADY | 55.6% | 33.7% |

## Suppliers' credit limit

Litres not served. Bills fall due after 120 days. PREPAID is the S08 assumption: no cargo leaves before it is paid. Line used is the debt carried in normal times. Halt: suppliers ship nothing while a bill is overdue.

| Scenario | Stock, days | Limit, USD M | Line used | Fixed orders, halt | Fixed orders, no halt | Replace what was sold, halt | Replace, no halt |
|---|---:|---:|---:|---:|---:|---:|---:|
| ORDINARY | 10 | PREPAID | | 10.4% | 10.4% | 8.4% | 8.4% |
| ORDINARY | 10 | 300 | 0% | 7.1% | 7.1% | 7.1% | 7.1% |
| ORDINARY | 10 | 300 | 50% | 7.7% | 7.7% | 7.7% | 7.7% |
| ORDINARY | 10 | 300 | 100% | 8.7% | 8.6% | 8.6% | 8.5% |
| ORDINARY | 10 | 500 | 0% | 6.4% | 6.4% | 6.4% | 6.4% |
| ORDINARY | 10 | 500 | 50% | 7.5% | 7.3% | 7.5% | 7.3% |
| ORDINARY | 10 | 500 | 100% | 9.4% | 8.6% | 9.6% | 8.5% |
| ORDINARY | 10 | 800 | 0% | 5.8% | 5.6% | 5.8% | 5.5% |
| ORDINARY | 10 | 800 | 50% | 7.9% | 6.7% | 7.9% | 6.7% |
| ORDINARY | 10 | 800 | 100% | 20.8% | 8.5% | 21.7% | 8.5% |
| ORDINARY | 30 | PREPAID | | 7.9% | 7.9% | 7.3% | 7.3% |
| ORDINARY | 30 | 300 | 0% | 6.2% | 6.2% | 6.2% | 6.2% |
| ORDINARY | 30 | 300 | 50% | 6.8% | 6.8% | 6.7% | 6.7% |
| ORDINARY | 30 | 300 | 100% | 7.4% | 7.4% | 7.4% | 7.4% |
| ORDINARY | 30 | 500 | 0% | 5.7% | 5.6% | 5.7% | 5.6% |
| ORDINARY | 30 | 500 | 50% | 6.5% | 6.4% | 6.4% | 6.4% |
| ORDINARY | 30 | 500 | 100% | 8.1% | 7.4% | 8.3% | 7.4% |
| ORDINARY | 30 | 800 | 0% | 5.0% | 4.9% | 5.0% | 4.9% |
| ORDINARY | 30 | 800 | 50% | 6.6% | 5.9% | 6.6% | 5.9% |
| ORDINARY | 30 | 800 | 100% | 18.7% | 7.4% | 19.6% | 7.3% |
| LINKED | 10 | PREPAID | | 43.0% | 43.0% | 17.7% | 17.7% |
| LINKED | 10 | 300 | 0% | 13.8% | 13.8% | 13.8% | 13.7% |
| LINKED | 10 | 300 | 50% | 15.1% | 15.1% | 15.0% | 14.9% |
| LINKED | 10 | 300 | 100% | 17.0% | 16.8% | 16.9% | 16.7% |
| LINKED | 10 | 500 | 0% | 12.5% | 12.4% | 12.4% | 12.3% |
| LINKED | 10 | 500 | 50% | 14.5% | 14.2% | 14.4% | 14.1% |
| LINKED | 10 | 500 | 100% | 17.4% | 16.8% | 17.5% | 16.7% |
| LINKED | 10 | 800 | 0% | 11.2% | 10.6% | 11.1% | 10.5% |
| LINKED | 10 | 800 | 50% | 16.9% | 13.1% | 16.7% | 13.0% |
| LINKED | 10 | 800 | 100% | 78.3% | 16.7% | 78.3% | 16.6% |
| LINKED | 30 | PREPAID | | 24.2% | 24.2% | 15.1% | 15.1% |
| LINKED | 30 | 300 | 0% | 12.2% | 12.2% | 12.0% | 12.0% |
| LINKED | 30 | 300 | 50% | 13.3% | 13.3% | 13.0% | 13.0% |
| LINKED | 30 | 300 | 100% | 14.8% | 14.7% | 14.7% | 14.7% |
| LINKED | 30 | 500 | 0% | 10.9% | 10.9% | 10.8% | 10.7% |
| LINKED | 30 | 500 | 50% | 12.7% | 12.6% | 12.4% | 12.3% |
| LINKED | 30 | 500 | 100% | 15.3% | 14.7% | 15.3% | 14.7% |
| LINKED | 30 | 800 | 0% | 9.7% | 9.3% | 9.7% | 9.3% |
| LINKED | 30 | 800 | 50% | 14.0% | 11.5% | 13.6% | 11.3% |
| LINKED | 30 | 800 | 100% | 74.8% | 14.7% | 74.3% | 14.5% |

## One assumption changed

Litres not served, tanks kept full.

| Variant | Scenario | 5 days | 10 days | 30 days | 60 days |
|---|---|---:|---:|---:|---:|
| BASE | ORDINARY | 8.9% | 8.6% | 8.0% | 7.5% |
| BASE | WAR | 11.0% | 10.7% | 10.1% | 9.7% |
| BASE | SHORTAGE | 13.4% | 12.9% | 12.3% | 11.7% |
| BASE | LINKED | 17.3% | 16.1% | 15.0% | 14.4% |
| MEAN_REVERTING | ORDINARY | 2.6% | 2.4% | 2.1% | 1.9% |
| MEAN_REVERTING | LINKED | 9.5% | 8.5% | 7.7% | 7.3% |
| CAP_060 | ORDINARY | 23.7% | 21.7% | 16.1% | 11.3% |
| CAP_060 | LINKED | 53.5% | 51.3% | 41.0% | 27.5% |
| ADAPTIVE | ORDINARY | 13.8% | 12.5% | 9.5% | 8.0% |
| ADAPTIVE | LINKED | 42.2% | 38.5% | 25.0% | 17.3% |
| SLOW_FILL | LINKED | 17.3% | 16.1% | 15.1% | 14.7% |
| FAST_FILL | LINKED | 17.3% | 16.1% | 15.0% | 14.2% |
| EARLY_RATIONING | LINKED | 18.4% | 17.5% | 16.5% | 15.8% |
| LATE_RATIONING | LINKED | 16.7% | 15.4% | 14.0% | 13.2% |

## Checks

- PASS PLAN_EQUALS_S08: largest gaps: 0 L, BOB 0
- PASS STEADY_EQUALS_S08_WITHOUT_SHORTAGE: 406 path and rule pairs without a shortage
- PASS S08_GEO_AND_S10_HEADLINES_REPRODUCED: {10: 0.4305, 30: 0.242}
- PASS NO_RULE_BEATS_PERFECT_FORESIGHT: 72 results
- PASS NO_STOCK_NO_COST: the smallest size buys nothing extra
- PASS DEBT_NEVER_ABOVE_THE_LIMIT: 144 credit cases
