# S08 risk experiment `607308893d6bc770`

S08 joint scenarios and risk experiment (E44-E49, CHV-05)

Status **PASS** (the experiment is well formed; not a verdict on any policy). Each share below is **conditional on its model**. It is not a probability for Bolivia: only diesel returns are observed, and every exchange-rate, USD-quota, logistics and demand assumption is made up to span mild to severe cases. No arm is ranked.

| Check | Result | Detail |
|---|---|---|
| SEEDS_REPEAT | PASS | same paths and results with the arms reversed and other draws in between |
| COMMON_DIESEL_PATHS | PASS | 36 pairs of conditions with one diesel model share identical diesel paths |
| KNOWN_DISTRIBUTIONS | PASS | 22 of 22 within 4.5 standard errors |
| NO_PATH_DROPPED | PASS | every share is out of 10000 paths |
| SIMULATOR_EQUALS_ENGINES | PASS | 152 runs: prices, litres and stock identical every day, money within 0.38 BOB |
| ENGINE_IDENTITIES | PASS | all S03, S04 and S06 identity checks pass |
| STRESS_HAS_NO_PROBABILITY | PASS | stress tapes carry no weight and enter no average |
| CHALLENGE_LOCKED | PASS | 11 rehearsed attempts behave as required; real challenge seed NOT_SET |

## Condition `BASE`, first 36 months

Six-month blocks of observed returns; mild exchange-rate regimes. 10,000 paths. 95% intervals measure sampling error only.

| Arm | Misses a payment | Still owes at the end | Litres not served | USD not available for a cargo | Cannot fund a decision | Largest rise, mean / worst 5% (BOB/L) | Unpaid claims, mean of worst 5% (BOB bn) |
|---|---|---:|---|---:|---:|---|---|
| `PASS_THROUGH` Full monthly pass-through | 50.8% (49.8%–51.7%) | 35.7% | 32.7% (31.8%–33.6%) | 66.0% | 51.2% | 4.84 / 18.90 | 7.75 (7.43–8.06) |
| `CAP_060` Fixed cap 0.60 | 68.3% (67.3%–69.2%) | 57.4% | 59.6% (58.7%–60.6%) | 55.3% | 70.2% | 0.60 / 0.60 | 13.07 (12.31–13.82) |
| `CAP_060_LEVY` Fixed cap 0.60 with levy and refund | 69.2% (68.3%–70.1%) | 57.3% | 59.7% (58.8%–60.7%) | 55.9% | 71.3% | 0.60 / 0.60 | 13.21 (12.44–13.97) |
| `ADAPTIVE` Adaptive cap by fund health | 58.1% (57.1%–59.1%) | 41.8% | 44.1% (43.2%–45.1%) | 64.3% | 60.1% | 1.30 / 1.50 | 17.27 (16.16–18.37) |
| `ADAPTIVE_EMERGENCY` Adaptive cap with the bounded +10% emergency band | 57.6% (56.6%–58.6%) | 36.2% | 40.2% (39.2%–41.2%) | 65.1% | 58.7% | 2.15 / 5.45 | 15.46 (14.49–16.41) |
| `CORRIDOR_WIDE` Corridor 0.581-1.274 USD/L, no tariff cap | 56.3% (55.3%–57.3%) | 51.4% | 52.5% (51.5%–53.5%) | 54.6% | 57.8% | 2.99 / 9.24 | 10.42 (9.94–10.87) |
| `CORRIDOR_AND_CAP` Corridor 0.581-1.274 USD/L with the 0.60 cap | 68.0% (67.0%–68.9%) | 58.7% | 60.3% (59.4%–61.3%) | 50.9% | 69.9% | 0.60 / 0.60 | 9.48 (9.13–9.82) |
| `LAUNCH_EMPTY` Phased launch from an empty fund | 85.4% (84.7%–86.1%) | 47.1% | 46.7% (45.7%–47.6%) | 64.1% | 84.3% | 1.76 / 2.00 | 17.33 (16.18–18.44) |

Litres go unserved under **every** arm in 32.6% of paths and under none in 38.0%. The first figure is what no pricing rule here avoids.

A missed payment means unpaid claims above BOB 10M. A fund that sells less fuel also owes less, so read unpaid claims together with litres not served. The importer has no credit in this model: an unpaid claim is a cargo it cannot buy.

Same paths, against `PASS_THROUGH` (percentage points, paired standard error):

| Arm | Misses a payment | Litres not served |
|---|---:|---:|
| `CAP_060` | +17.5 ± 0.4 | +26.9 ± 0.4 |
| `CAP_060_LEVY` | +18.5 ± 0.4 | +27.0 ± 0.4 |
| `ADAPTIVE` | +7.3 ± 0.3 | +11.4 ± 0.3 |
| `ADAPTIVE_EMERGENCY` | +6.8 ± 0.3 | +7.5 ± 0.3 |
| `CORRIDOR_WIDE` | +5.5 ± 0.3 | +19.8 ± 0.4 |
| `CORRIDOR_AND_CAP` | +17.2 ± 0.4 | +27.6 ± 0.4 |
| `LAUNCH_EMPTY` | +34.7 ± 0.5 | +14.0 ± 0.3 |

Depletion and recovery (CHV-05):

| Arm | Paths with unpaid claims | Cleared by the end | Median month of the first | Median months until cleared |
|---|---:|---:|---:|---:|
| `PASS_THROUGH` | 5,076 | 29.7% | 17 | 7 |
| `CAP_060` | 6,827 | 15.9% | 12 | 8 |
| `CAP_060_LEVY` | 6,923 | 17.3% | 12 | 8 |
| `ADAPTIVE` | 5,811 | 28.1% | 14 | 7 |
| `ADAPTIVE_EMERGENCY` | 5,758 | 37.0% | 14 | 8 |
| `CORRIDOR_WIDE` | 5,631 | 8.7% | 14 | 6 |
| `CORRIDOR_AND_CAP` | 6,796 | 13.6% | 11 | 7 |
| `LAUNCH_EMPTY` | 8,544 | 44.9% | 2 | 10 |

## Condition `BASE`, first 120 months

Six-month blocks of observed returns; mild exchange-rate regimes. 10,000 paths. 95% intervals measure sampling error only.

| Arm | Misses a payment | Still owes at the end | Litres not served | USD not available for a cargo | Cannot fund a decision | Largest rise, mean / worst 5% (BOB/L) | Unpaid claims, mean of worst 5% (BOB bn) |
|---|---|---:|---|---:|---:|---|---|
| `PASS_THROUGH` Full monthly pass-through | 79.8% (79.0%–80.5%) | 56.5% | 72.1% (71.2%–73.0%) | 96.0% | 79.8% | 16.24 / 102.39 | 59.07 (54.66–63.27) |
| `CAP_060` Fixed cap 0.60 | 87.1% (86.4%–87.7%) | 77.2% | 85.2% (84.5%–85.9%) | 74.2% | 87.8% | 0.60 / 0.60 | 77.00 (69.14–84.57) |
| `CAP_060_LEVY` Fixed cap 0.60 with levy and refund | 89.5% (88.9%–90.1%) | 78.1% | 86.5% (85.8%–87.2%) | 74.5% | 90.2% | 0.60 / 0.60 | 83.74 (75.47–91.60) |
| `ADAPTIVE` Adaptive cap by fund health | 83.3% (82.6%–84.0%) | 60.7% | 78.0% (77.2%–78.8%) | 89.3% | 84.2% | 1.43 / 1.50 | 162.29 (147.72–175.93) |
| `ADAPTIVE_EMERGENCY` Adaptive cap with the bounded +10% emergency band | 83.0% (82.3%–83.7%) | 47.1% | 75.5% (74.7%–76.4%) | 92.0% | 83.4% | 5.81 / 26.85 | 217.70 (189.03–246.83) |
| `CORRIDOR_WIDE` Corridor 0.581-1.274 USD/L, no tariff cap | 75.0% (74.2%–75.9%) | 69.0% | 78.7% (77.9%–79.5%) | 72.3% | 75.7% | 5.71 / 20.09 | 33.39 (30.54–36.28) |
| `CORRIDOR_AND_CAP` Corridor 0.581-1.274 USD/L with the 0.60 cap | 82.8% (82.1%–83.6%) | 75.4% | 82.8% (82.0%–83.5%) | 67.6% | 83.6% | 0.60 / 0.60 | 25.84 (23.33–28.57) |
| `LAUNCH_EMPTY` Phased launch from an empty fund | 95.1% (94.6%–95.5%) | 61.6% | 80.1% (79.3%–80.9%) | 89.7% | 94.7% | 1.92 / 2.00 | 217.43 (196.15–237.88) |

Litres go unserved under **every** arm in 70.7% of paths and under none in 12.6%. The first figure is what no pricing rule here avoids.

A missed payment means unpaid claims above BOB 10M. A fund that sells less fuel also owes less, so read unpaid claims together with litres not served. The importer has no credit in this model: an unpaid claim is a cargo it cannot buy.

Same paths, against `PASS_THROUGH` (percentage points, paired standard error):

| Arm | Misses a payment | Litres not served |
|---|---:|---:|
| `CAP_060` | +7.3 ± 0.3 | +13.1 ± 0.3 |
| `CAP_060_LEVY` | +9.7 ± 0.3 | +14.4 ± 0.4 |
| `ADAPTIVE` | +3.5 ± 0.2 | +5.9 ± 0.2 |
| `ADAPTIVE_EMERGENCY` | +3.2 ± 0.2 | +3.4 ± 0.2 |
| `CORRIDOR_WIDE` | -4.7 ± 0.3 | +6.7 ± 0.3 |
| `CORRIDOR_AND_CAP` | +3.1 ± 0.3 | +10.7 ± 0.3 |
| `LAUNCH_EMPTY` | +15.3 ± 0.4 | +8.0 ± 0.3 |

Depletion and recovery (CHV-05):

| Arm | Paths with unpaid claims | Cleared by the end | Median month of the first | Median months until cleared |
|---|---:|---:|---:|---:|
| `PASS_THROUGH` | 7,976 | 29.2% | 26 | 29 |
| `CAP_060` | 8,705 | 11.3% | 15 | 16 |
| `CAP_060_LEVY` | 8,950 | 12.7% | 16 | 18 |
| `ADAPTIVE` | 8,331 | 27.1% | 21 | 23 |
| `ADAPTIVE_EMERGENCY` | 8,301 | 43.3% | 21 | 30 |
| `CORRIDOR_WIDE` | 7,502 | 8.0% | 19 | 13 |
| `CORRIDOR_AND_CAP` | 8,285 | 8.9% | 14 | 11 |
| `LAUNCH_EMPTY` | 9,506 | 35.2% | 3 | 38 |

## How much the answer depends on the model

Lowest and highest share over all conditions. This spread is model uncertainty; more paths do not shrink it.

**First 36 months**

| Arm | Misses a payment | Litres not served |
|---|---|---|
| `PASS_THROUGH` | 24.7% (`MEAN_REVERTING`) to 63.3% (`FX_SEVERE`) | 10.4% (`FX_FIXED`) to 64.4% (`FX_SEVERE`) |
| `CAP_060` | 47.1% (`MEAN_REVERTING`) to 77.4% (`FX_SEVERE`) | 38.0% (`MEAN_REVERTING`) to 78.0% (`FX_SEVERE`) |
| `CAP_060_LEVY` | 48.6% (`MEAN_REVERTING`) to 78.1% (`FX_SEVERE`) | 38.6% (`MEAN_REVERTING`) to 78.1% (`FX_SEVERE`) |
| `ADAPTIVE` | 35.6% (`MEAN_REVERTING`) to 69.3% (`FX_SEVERE`) | 27.0% (`FX_FIXED`) to 70.2% (`FX_SEVERE`) |
| `ADAPTIVE_EMERGENCY` | 35.0% (`MEAN_REVERTING`) to 68.8% (`FX_SEVERE`) | 21.7% (`FX_FIXED`) to 68.3% (`FX_SEVERE`) |
| `CORRIDOR_WIDE` | 28.7% (`MEAN_REVERTING`) to 65.1% (`FX_SEVERE`) | 27.3% (`MEAN_REVERTING`) to 73.5% (`FX_SEVERE`) |
| `CORRIDOR_AND_CAP` | 46.2% (`MEAN_REVERTING`) to 76.4% (`FX_SEVERE`) | 37.9% (`MEAN_REVERTING`) to 78.2% (`FX_SEVERE`) |
| `LAUNCH_EMPTY` | 74.4% (`MEAN_REVERTING`) to 90.2% (`FX_SEVERE`) | 29.0% (`FX_FIXED`) to 71.7% (`FX_SEVERE`) |

**First 120 months**

| Arm | Misses a payment | Litres not served |
|---|---|---|
| `PASS_THROUGH` | 65.6% (`FX_FIXED`) to 90.2% (`FX_SEVERE`) | 40.4% (`FX_FIXED`) to 96.4% (`FX_SEVERE`) |
| `CAP_060` | 77.0% (`FX_FIXED`) to 94.6% (`FX_SEVERE`) | 69.6% (`FX_FIXED`) to 97.9% (`FX_SEVERE`) |
| `CAP_060_LEVY` | 80.5% (`FX_FIXED`) to 95.7% (`FX_SEVERE`) | 71.9% (`FX_FIXED`) to 98.1% (`FX_SEVERE`) |
| `ADAPTIVE` | 71.0% (`FX_FIXED`) to 92.2% (`FX_SEVERE`) | 54.3% (`FX_FIXED`) to 97.2% (`FX_SEVERE`) |
| `ADAPTIVE_EMERGENCY` | 70.7% (`FX_FIXED`) to 91.9% (`FX_SEVERE`) | 47.2% (`FX_FIXED`) to 96.9% (`FX_SEVERE`) |
| `CORRIDOR_WIDE` | 48.1% (`MEAN_REVERTING`) to 81.3% (`TREND_KEPT`) | 57.6% (`MEAN_REVERTING`) to 96.7% (`FX_SEVERE`) |
| `CORRIDOR_AND_CAP` | 70.4% (`MEAN_REVERTING`) to 89.7% (`FX_SEVERE`) | 70.0% (`FX_FIXED`) to 97.4% (`FX_SEVERE`) |
| `LAUNCH_EMPTY` | 90.0% (`FX_FIXED`) to 98.3% (`FX_SEVERE`) | 58.0% (`FX_FIXED`) to 97.5% (`FX_SEVERE`) |

### Share of paths with a missed payment, first 36 months, by condition

| Condition | `PASS_THROUGH` | `CAP_060` | `CAP_060_LEVY` | `ADAPTIVE` | `ADAPTIVE_EMERGENCY` | `CORRIDOR_WIDE` | `CORRIDOR_AND_CAP` | `LAUNCH_EMPTY` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BASE` Six-month blocks of observed returns; mild exchange-rate regimes | 50.8% | 68.3% | 69.2% | 58.1% | 57.6% | 56.3% | 68.0% | 85.4% |
| `BLOCK_3` Three-month blocks | 49.2% | 66.8% | 67.7% | 55.7% | 55.2% | 54.9% | 66.4% | 85.7% |
| `BLOCK_12` Twelve-month blocks | 48.4% | 64.3% | 65.3% | 55.6% | 55.3% | 54.0% | 63.9% | 83.2% |
| `STATIONARY_6` Random block lengths, six months on average | 50.1% | 66.3% | 67.2% | 56.2% | 55.9% | 55.1% | 65.9% | 84.9% |
| `MEAN_REVERTING` Diesel returns to its historical level (log AR(1)) | 24.7% | 47.1% | 48.6% | 35.6% | 35.0% | 28.7% | 46.2% | 74.4% |
| `FAT_TAILS` t(4) diesel returns with jumps; joint extremes with the exchange rate | 47.9% | 68.2% | 69.9% | 56.8% | 56.1% | 53.8% | 67.9% | 86.3% |
| `TREND_KEPT` Observed returns with their 2006-2026 trend | 56.0% | 72.4% | 72.9% | 62.5% | 62.0% | 61.9% | 72.1% | 87.8% |
| `FX_FIXED` Exchange rate fixed, USD always available | 40.2% | 59.7% | 60.7% | 48.2% | 47.7% | 50.8% | 59.7% | 80.5% |
| `FX_V01` The v0.1 exchange-rate model: 5% drift, 15% volatility, USD always available | 57.9% | 73.1% | 73.9% | 64.8% | 64.2% | 61.1% | 72.9% | 88.7% |
| `FX_SEVERE` Crises and freezes more frequent and longer | 63.3% | 77.4% | 78.1% | 69.3% | 68.8% | 65.1% | 76.4% | 90.2% |
| `FX_NO_QUOTA` Same exchange rates as BASE, but USD always available | 51.0% | 68.5% | 69.4% | 58.4% | 57.9% | 56.5% | 68.1% | 85.5% |
| `INDEPENDENT` Diesel and exchange rate independent | 49.7% | 67.6% | 68.4% | 56.9% | 56.4% | 55.9% | 67.3% | 85.0% |
| `TAIL_COUPLED` A large diesel rise makes a worse exchange-rate regime five times likelier | 54.1% | 70.6% | 71.4% | 61.2% | 60.8% | 58.4% | 70.1% | 86.5% |
| `DEMAND_UP` Demand grows 3% a year | 52.4% | 69.0% | 69.9% | 59.0% | 58.5% | 56.9% | 68.6% | 85.8% |
| `DEMAND_DOWN` Demand falls 3% a year | 49.3% | 67.6% | 68.6% | 57.3% | 56.9% | 55.6% | 67.4% | 85.0% |

### Share of paths with litres not served, first 36 months, by condition

| Condition | `PASS_THROUGH` | `CAP_060` | `CAP_060_LEVY` | `ADAPTIVE` | `ADAPTIVE_EMERGENCY` | `CORRIDOR_WIDE` | `CORRIDOR_AND_CAP` | `LAUNCH_EMPTY` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BASE` | 32.7% | 59.6% | 59.7% | 44.1% | 40.2% | 52.5% | 60.3% | 46.7% |
| `BLOCK_3` | 32.3% | 58.1% | 57.8% | 42.8% | 39.0% | 50.5% | 58.8% | 45.3% |
| `BLOCK_12` | 31.5% | 57.1% | 57.4% | 42.1% | 38.6% | 50.2% | 58.2% | 43.5% |
| `STATIONARY_6` | 32.2% | 58.6% | 58.3% | 43.8% | 40.2% | 52.1% | 59.4% | 46.1% |
| `MEAN_REVERTING` | 17.2% | 38.0% | 38.6% | 27.5% | 25.4% | 27.3% | 37.9% | 30.6% |
| `FAT_TAILS` | 30.6% | 59.2% | 59.2% | 42.2% | 37.9% | 49.4% | 59.5% | 45.9% |
| `TREND_KEPT` | 36.7% | 64.1% | 64.0% | 48.6% | 44.3% | 57.3% | 64.9% | 50.8% |
| `FX_FIXED` | 10.4% | 47.0% | 46.5% | 27.0% | 21.7% | 43.4% | 49.0% | 29.0% |
| `FX_V01` | 26.5% | 63.6% | 64.1% | 46.9% | 40.8% | 46.6% | 64.0% | 52.8% |
| `FX_SEVERE` | 64.4% | 78.0% | 78.1% | 70.2% | 68.3% | 73.5% | 78.2% | 71.7% |
| `FX_NO_QUOTA` | 19.4% | 57.1% | 57.2% | 38.3% | 32.4% | 46.0% | 57.8% | 41.7% |
| `INDEPENDENT` | 32.2% | 58.5% | 58.6% | 42.9% | 39.2% | 52.3% | 59.5% | 45.0% |
| `TAIL_COUPLED` | 42.6% | 63.9% | 64.0% | 51.0% | 48.1% | 57.1% | 64.5% | 53.4% |
| `DEMAND_UP` | 38.5% | 62.5% | 62.4% | 48.3% | 44.5% | 54.7% | 62.7% | 51.7% |
| `DEMAND_DOWN` | 29.5% | 58.0% | 58.1% | 41.9% | 37.8% | 51.3% | 59.0% | 43.9% |

## How extreme the paths get

Diesel in USD/L. Observed range 0.21 to 1.13. Nothing is truncated or redrawn: resampled returns compound, so long horizons reach levels never seen.

| Condition | Month | Diesel p5 / p50 / p95 / p99 | Paths above the observed maximum | Above twice it | BOB/USD p50 / p95 | Reach a crisis / a freeze |
|---|---:|---|---:|---:|---|---|
| `BASE` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 12.8 / 20.5 | 18.5% / 3.9% |
| `BASE` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 18.3 / 44.2 | 53.8% / 15.3% |
| `BLOCK_3` | 36 | 0.30 / 1.00 / 2.82 / 4.49 | 73.1% | 15.9% | 12.7 / 20.5 | 18.5% / 3.9% |
| `BLOCK_3` | 120 | 0.12 / 0.97 / 7.30 / 17.06 | 84.7% | 43.6% | 18.3 / 44.1 | 53.8% / 15.3% |
| `BLOCK_12` | 36 | 0.32 / 0.96 / 2.74 / 4.07 | 69.3% | 13.7% | 12.8 / 20.4 | 18.5% / 3.9% |
| `BLOCK_12` | 120 | 0.12 / 0.90 / 6.13 / 12.68 | 82.7% | 41.1% | 18.3 / 44.0 | 53.8% / 15.3% |
| `STATIONARY_6` | 36 | 0.32 / 1.00 / 2.78 / 4.47 | 72.0% | 15.5% | 12.7 / 20.4 | 18.5% / 3.9% |
| `STATIONARY_6` | 120 | 0.13 / 1.00 / 6.75 / 14.24 | 84.6% | 44.7% | 18.3 / 44.2 | 53.8% / 15.3% |
| `MEAN_REVERTING` | 36 | 0.33 / 0.73 / 1.36 / 1.79 | 50.5% | 0.9% | 12.7 / 20.5 | 18.5% / 3.9% |
| `MEAN_REVERTING` | 120 | 0.28 / 0.65 / 1.25 / 1.62 | 70.7% | 2.4% | 18.3 / 44.3 | 53.8% / 15.3% |
| `FAT_TAILS` | 36 | 0.37 / 0.99 / 2.68 / 4.24 | 73.0% | 13.7% | 12.7 / 20.3 | 18.5% / 3.9% |
| `FAT_TAILS` | 120 | 0.16 / 0.97 / 6.36 / 14.30 | 85.3% | 41.5% | 18.3 / 44.1 | 53.8% / 15.3% |
| `TREND_KEPT` | 36 | 0.33 / 1.14 / 3.19 / 4.85 | 77.6% | 20.1% | 12.8 / 20.5 | 18.5% / 3.9% |
| `TREND_KEPT` | 120 | 0.17 / 1.50 / 10.50 / 21.06 | 89.6% | 56.4% | 18.3 / 44.2 | 53.8% / 15.3% |
| `FX_FIXED` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 11.8 / 11.8 | — |
| `FX_FIXED` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 11.8 / 11.8 | — |
| `FX_V01` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 13.7 / 21.1 | — |
| `FX_V01` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 19.4 / 42.8 | — |
| `FX_SEVERE` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 16.0 / 34.1 | 59.5% / 32.6% |
| `FX_SEVERE` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 54.0 / 202.4 | 96.5% / 81.3% |
| `FX_NO_QUOTA` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 12.8 / 20.5 | 18.5% / 3.9% |
| `FX_NO_QUOTA` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 18.3 / 44.2 | 53.8% / 15.3% |
| `INDEPENDENT` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 12.8 / 20.3 | 18.5% / 3.9% |
| `INDEPENDENT` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 18.4 / 44.1 | 53.8% / 15.3% |
| `TAIL_COUPLED` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 13.2 / 24.2 | 30.9% / 9.2% |
| `TAIL_COUPLED` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 23.9 / 70.9 | 74.7% / 32.5% |
| `DEMAND_UP` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 12.8 / 20.5 | 18.5% / 3.9% |
| `DEMAND_UP` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 18.3 / 44.2 | 53.8% / 15.3% |
| `DEMAND_DOWN` | 36 | 0.30 / 1.02 / 2.88 / 4.38 | 73.6% | 15.7% | 12.8 / 20.5 | 18.5% / 3.9% |
| `DEMAND_DOWN` | 120 | 0.12 / 1.06 / 7.45 / 14.95 | 85.7% | 46.4% | 18.3 / 44.2 | 53.8% / 15.3% |

## Stress atlas (no probabilities)

One path each. Unpaid claims in BOB bn at the worst moment; service is litres served over litres asked.

**`DIESEL_JUMP_PERSISTENT`** Diesel +40% from month 4, for good, 36 months. Synthetic; no probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 5.37 | 24.23 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 24.23 | 3.07 | 3.07 | 951 | 63.4% | 412 |
| `CAP_060_LEVY` | 0.60 | 24.48 | 3.07 | 2.40 | 951 | 71.3% | 323 |
| `ADAPTIVE` | 1.50 | 24.48 | 0.81 | 0.00 | 589 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 2.07 | 24.48 | 0.40 | 0.00 | 311 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 3.79 | 22.65 | 4.42 | 4.42 | 915 | 59.0% | 462 |
| `CORRIDOR_AND_CAP` | 0.60 | 22.65 | 4.42 | 4.42 | 951 | 42.1% | 652 |
| `LAUNCH_EMPTY` | 2.00 | 24.48 | 1.59 | 0.20 | 995 | 100.0% | 0 |

**`DIESEL_JUMP_TEMPORARY`** Diesel +40% for six months, 36 months. Synthetic; no probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 5.37 | 18.86 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 18.86 | 2.67 | 1.01 | 951 | 95.6% | 50 |
| `CAP_060_LEVY` | 0.60 | 19.11 | 2.67 | 0.05 | 951 | 95.6% | 50 |
| `ADAPTIVE` | 1.50 | 18.61 | 0.81 | 0.00 | 151 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 2.07 | 18.61 | 0.40 | 0.00 | 137 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 3.79 | 18.86 | 0.95 | 0.25 | 915 | 100.0% | 0 |
| `CORRIDOR_AND_CAP` | 0.60 | 18.86 | 2.67 | 1.01 | 951 | 95.6% | 50 |
| `LAUNCH_EMPTY` | 2.00 | 18.96 | 1.59 | 0.00 | 227 | 100.0% | 0 |

**`FX_JUMP_AND_FREEZE`** BOB/USD +30%, no USD for two months, then rationed for six, 36 months. Synthetic; no probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 5.38 | 24.24 | 0.00 | 0.00 | 0 | 89.8% | 115 |
| `CAP_060` | 0.60 | 24.24 | 1.22 | 1.22 | 885 | 89.8% | 115 |
| `CAP_060_LEVY` | 0.60 | 24.49 | 1.20 | 0.16 | 885 | 89.8% | 115 |
| `ADAPTIVE` | 1.50 | 24.34 | 0.00 | 0.00 | 0 | 89.8% | 115 |
| `ADAPTIVE_EMERGENCY` | 1.98 | 24.34 | 0.00 | 0.00 | 0 | 89.8% | 115 |
| `CORRIDOR_WIDE` | 5.38 | 24.24 | 0.00 | 0.00 | 0 | 89.8% | 115 |
| `CORRIDOR_AND_CAP` | 0.60 | 24.24 | 1.22 | 1.22 | 885 | 89.8% | 115 |
| `LAUNCH_EMPTY` | 2.00 | 24.49 | 0.90 | 0.00 | 743 | 89.8% | 115 |

**`JOINT_CRISIS`** The diesel jump and the exchange-rate crisis together, 36 months. Synthetic; no probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 12.36 | 31.22 | 0.76 | 0.76 | 979 | 87.3% | 143 |
| `CAP_060` | 0.60 | 31.22 | 5.76 | 5.76 | 979 | 21.3% | 887 |
| `CAP_060_LEVY` | 0.60 | 31.47 | 5.76 | 5.76 | 979 | 21.3% | 887 |
| `ADAPTIVE` | 1.50 | 31.47 | 3.38 | 2.55 | 979 | 71.1% | 326 |
| `ADAPTIVE_EMERGENCY` | 2.43 | 31.47 | 2.54 | 1.44 | 979 | 85.2% | 167 |
| `CORRIDOR_WIDE` | 10.32 | 29.18 | 5.65 | 5.65 | 979 | 48.4% | 582 |
| `CORRIDOR_AND_CAP` | 0.60 | 29.18 | 5.76 | 5.76 | 979 | 21.3% | 887 |
| `LAUNCH_EMPTY` | 2.00 | 31.47 | 3.52 | 2.67 | 998 | 69.5% | 344 |

**`TEN_YEAR_DRIFT`** Diesel +5% and BOB/USD +8% a year for ten years, 120 months. Synthetic; no probability. CHV-05: persistent drift.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 0.59 | 59.62 | 5.67 | 5.67 | 2486 | 95.7% | 160 |
| `CAP_060` | 0.59 | 59.62 | 5.67 | 5.67 | 2486 | 95.7% | 160 |
| `CAP_060_LEVY` | 0.59 | 59.87 | 1.37 | 1.37 | 816 | 100.0% | 0 |
| `ADAPTIVE` | 0.59 | 59.87 | 1.37 | 1.37 | 816 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 0.59 | 59.87 | 1.37 | 1.37 | 816 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 0.32 | 48.97 | 7.73 | 7.73 | 2486 | 66.6% | 1229 |
| `CORRIDOR_AND_CAP` | 0.32 | 48.97 | 7.73 | 7.73 | 2486 | 66.6% | 1229 |
| `LAUNCH_EMPTY` | 0.59 | 59.87 | 2.09 | 2.09 | 1618 | 100.0% | 0 |

**`FIVE_YEAR_PLATEAU`** Diesel +40% from month 12 to 71, then back, 120 months. Synthetic; no probability. CHV-05: long shift and recovery.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 5.37 | 18.86 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 18.86 | 3.00 | 0.86 | 3265 | 38.8% | 2254 |
| `CAP_060_LEVY` | 0.60 | 18.61 | 3.00 | 0.00 | 1816 | 50.9% | 1809 |
| `ADAPTIVE` | 1.50 | 18.61 | 0.83 | 0.00 | 604 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 2.07 | 18.61 | 0.43 | 0.00 | 328 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 3.79 | 18.86 | 4.26 | 4.26 | 3230 | 24.2% | 2794 |
| `CORRIDOR_AND_CAP` | 0.60 | 18.86 | 4.27 | 4.27 | 3265 | 19.1% | 2979 |
| `LAUNCH_EMPTY` | 2.00 | 18.61 | 1.25 | 0.00 | 880 | 100.0% | 0 |

**`HISTORY_2007_2010`** Shape of July 2007 to July 2010, 36 months. Observed proxy months rescaled to the starting price. Fixed exchange rate: not a past Bolivian price.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 2.52 | 18.37 | 0.47 | 0.00 | 103 | 100.0% | 0 |
| `CAP_060` | 0.60 | 18.37 | 3.67 | 1.40 | 862 | 40.4% | 672 |
| `CAP_060_LEVY` | 0.60 | 18.62 | 3.47 | 0.14 | 858 | 43.0% | 642 |
| `ADAPTIVE` | 1.50 | 18.12 | 1.43 | 0.00 | 174 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 2.17 | 18.12 | 0.89 | 0.00 | 145 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 1.96 | 18.37 | 4.00 | 3.74 | 831 | 37.7% | 702 |
| `CORRIDOR_AND_CAP` | 0.60 | 18.37 | 4.34 | 4.10 | 862 | 36.4% | 717 |
| `LAUNCH_EMPTY` | 2.00 | 18.12 | 1.64 | 0.00 | 385 | 100.0% | 0 |

**`HISTORY_2014_2017`** Shape of June 2014 to June 2017, 36 months. Observed proxy months rescaled to the starting price. Fixed exchange rate: not a past Bolivian price.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 1.34 | 12.25 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 12.25 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060_LEVY` | 0.60 | 12.00 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `ADAPTIVE` | 0.60 | 12.00 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 0.60 | 12.00 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 0.65 | 13.30 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CORRIDOR_AND_CAP` | 0.56 | 13.30 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `LAUNCH_EMPTY` | 0.60 | 12.27 | 0.00 | 0.00 | 0 | 100.0% | 0 |

**`HISTORY_2020_2023`** Shape of January 2020 to January 2023, 36 months. Observed proxy months rescaled to the starting price. Fixed exchange rate: not a past Bolivian price.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 6.57 | 27.99 | 2.00 | 0.40 | 327 | 100.0% | 0 |
| `CAP_060` | 0.60 | 28.08 | 6.35 | 6.35 | 382 | 77.6% | 252 |
| `CAP_060_LEVY` | 0.60 | 28.24 | 6.51 | 6.51 | 449 | 76.8% | 262 |
| `ADAPTIVE` | 1.50 | 29.64 | 5.28 | 5.13 | 345 | 83.4% | 187 |
| `ADAPTIVE_EMERGENCY` | 3.03 | 29.64 | 4.14 | 3.60 | 345 | 89.2% | 122 |
| `CORRIDOR_WIDE` | 1.68 | 22.65 | 6.61 | 6.61 | 333 | 78.1% | 247 |
| `CORRIDOR_AND_CAP` | 0.60 | 22.65 | 6.43 | 6.43 | 382 | 76.8% | 262 |
| `LAUNCH_EMPTY` | 2.00 | 29.14 | 4.81 | 4.54 | 677 | 84.3% | 177 |

**`HISTORY_2023_2026`** Shape of August 2023 to August 2026, 36 months. Observed proxy months rescaled to the starting price. Fixed exchange rate: not a past Bolivian price.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 6.73 | 22.48 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 18.33 | 2.92 | 2.92 | 112 | 98.9% | 12 |
| `CAP_060_LEVY` | 0.60 | 18.08 | 3.50 | 3.50 | 141 | 96.3% | 42 |
| `ADAPTIVE` | 1.50 | 21.96 | 2.38 | 2.38 | 140 | 98.9% | 12 |
| `ADAPTIVE_EMERGENCY` | 2.04 | 22.50 | 2.22 | 2.22 | 140 | 99.2% | 9 |
| `CORRIDOR_WIDE` | 6.73 | 22.48 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CORRIDOR_AND_CAP` | 0.60 | 18.33 | 2.92 | 2.92 | 112 | 98.9% | 12 |
| `LAUNCH_EMPTY` | 2.00 | 22.46 | 2.24 | 2.24 | 187 | 99.1% | 10 |

## Known distributions (E45)

20,000 paths of 60 months. Limit 4.5 standard errors, set in advance.

| Test | Exact | Sampled | Standard errors away | |
|---|---:|---:|---:|---|
| normal returns: mean | 0 | -4.67653e-05 | 0.54 | PASS |
| normal returns: variance | 0.00918954 | 0.00920195 | 1.04 | PASS |
| normal returns: no serial dependence | 0 | 1.29625e-05 | 1.52 | PASS |
| exchange rate: drift | 0.00416667 | 0.00417868 | 0.30 | PASS |
| exchange rate: variance | 0.001875 | 0.00187464 | 0.15 | PASS |
| normal pair: correlation | 0.6 | 0.599796 | 0.19 | PASS |
| normal pair: joint extremes | 0.00187646 | 0.00188083 | 0.11 | PASS |
| t(4) returns: upper tail | 0.01 | 0.0099725 | 0.30 | PASS |
| t(4) returns: lower tail | 0.01 | 0.0100233 | 0.25 | PASS |
| t(4) pair: joint extremes | 0.00350157 | 0.00347417 | 0.51 | PASS |
| blocks: mean | -6.92772e-05 | -0.00019088 | 1.15 | PASS |
| blocks: variance | 0.00910644 | 0.009073 | 1.33 | PASS |
| blocks: serial dependence kept | 0.00218488 | 0.00217886 | 0.47 | PASS |
| random blocks: mean | -3.01654e-13 | -0.000172934 | 1.72 | PASS |
| random blocks: serial dependence kept | 0.00211388 | 0.00211345 | 0.03 | PASS |
| mean reversion: level after the last month | -0.421849 | -0.421813 | 0.01 | PASS |
| regimes: share in CALM in the last month | 0.796929 | 0.79935 | 0.85 | PASS |
| regimes: share in STRESS in the last month | 0.159298 | 0.1577 | 0.62 | PASS |
| regimes: share in CRISIS in the last month | 0.0397953 | 0.039 | 0.58 | PASS |
| regimes: share in FREEZE in the last month | 0.00397819 | 0.00395 | 0.06 | PASS |
| regimes: moves to a worse one after a diesel jump | 0.042 | 0.04385 | 1.28 | PASS |
| logistics: variance in the last month | 0.00842103 | 0.00849605 | 0.90 | PASS |

## Locked challenge set (E48)

Real challenge seed: **NOT_SET**. The rehearsal uses a throwaway secret.

| Attempt | Expected | Result | Reason |
|---|---|---|---|
| tuning draws from the challenge set | REFUSED | REFUSED | the challenge set is locked: it needs the reviewer's secret and a release |
| open it with a wrong secret | REFUSED | REFUSED | the secret does not match the committed SHA-256 |
| open it for a different candidate | REFUSED | REFUSED | the release names a different candidate from the one being run |
| release dated before the freeze | REFUSED | REFUSED | the challenge was released before the candidate was frozen |
| open it when no seed was committed | REFUSED | REFUSED | no challenge seed has been committed for this plan |
| reviewer releases the frozen candidate | ALLOWED | ALLOWED | — |
| the released candidate draws | ALLOWED | ALLOWED | — |
| open it a second time | REFUSED | REFUSED | the challenge set is already open: it can be used once |
| selection on tuning paths only | VALID | VALID | — |
| selection that used a challenge path | INVALIDATED | INVALIDATED | used the locked challenge set (c1) |
| selection that used a reviewer tape | INVALIDATED | INVALIDATED | used reviewer tape reviewer-tape |
