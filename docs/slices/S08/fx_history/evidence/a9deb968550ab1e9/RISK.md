# S08 risk experiment `a9deb968550ab1e9`

S08 follow-up: exchange-rate conditions fitted to observed USDT/BOB

Status **PASS** (the experiment is well formed; not a verdict on any policy). Each share below is **conditional on its model**. It is not a probability for Bolivia: only diesel returns are observed, and every exchange-rate, USD-quota, logistics and demand assumption is made up to span mild to severe cases. No arm is ranked.

| Check | Result | Detail |
|---|---|---|
| SEEDS_REPEAT | PASS | same paths and results with the arms reversed and other draws in between |
| COMMON_DIESEL_PATHS | PASS | 21 pairs of conditions with one diesel model share identical diesel paths |
| KNOWN_DISTRIBUTIONS | PASS | 22 of 22 within 4.5 standard errors |
| NO_PATH_DROPPED | PASS | every share is out of 10000 paths |
| SIMULATOR_EQUALS_ENGINES | PASS | 88 runs: prices, litres and stock identical every day, money within 0.62 BOB |
| ENGINE_IDENTITIES | PASS | all S03, S04 and S06 identity checks pass |
| STRESS_HAS_NO_PROBABILITY | PASS | stress tapes carry no weight and enter no average |
| CHALLENGE_LOCKED | PASS | 11 rehearsed attempts behave as required; real challenge seed NOT_SET |

## Condition `BASE`, first 36 months

Six-month blocks of observed returns; mild exchange-rate regimes. 10,000 paths. 95% intervals measure sampling error only.

| Arm | Misses a payment | Still owes at the end | Litres not served | USD not available for a cargo | Cannot fund a decision | Largest rise, mean / worst 5% (BOB/L) | Unpaid claims, mean of worst 5% (BOB bn) |
|---|---|---:|---|---:|---:|---|---|
| `PASS_THROUGH` Full monthly pass-through | 51.6% (50.6%–52.6%) | 35.9% | 33.5% (32.6%–34.5%) | 66.4% | 51.2% | 4.90 / 19.01 | 7.92 (7.58–8.25) |
| `CAP_060` Fixed cap 0.60 | 68.9% (68.0%–69.8%) | 58.7% | 60.8% (59.8%–61.7%) | 55.7% | 70.1% | 0.60 / 0.60 | 13.32 (12.62–13.98) |
| `CAP_060_LEVY` Fixed cap 0.60 with levy and refund | 69.5% (68.6%–70.4%) | 57.7% | 60.5% (59.5%–61.4%) | 56.0% | 71.1% | 0.60 / 0.60 | 13.31 (12.60–13.97) |
| `ADAPTIVE` Adaptive cap by fund health | 58.8% (57.8%–59.7%) | 42.6% | 45.4% (44.4%–46.4%) | 64.3% | 60.0% | 1.30 / 1.50 | 17.27 (16.13–18.37) |
| `ADAPTIVE_EMERGENCY` Adaptive cap with the bounded +10% emergency band | 58.2% (57.2%–59.1%) | 36.8% | 41.4% (40.4%–42.4%) | 65.2% | 58.5% | 2.17 / 5.50 | 15.56 (14.58–16.48) |
| `CORRIDOR_WIDE` Corridor 0.581-1.274 USD/L, no tariff cap | 57.4% (56.5%–58.4%) | 52.9% | 53.6% (52.7%–54.6%) | 54.6% | 58.3% | 3.01 / 9.23 | 10.51 (10.00–11.02) |
| `CORRIDOR_AND_CAP` Corridor 0.581-1.274 USD/L with the 0.60 cap | 68.5% (67.6%–69.4%) | 60.0% | 61.6% (60.6%–62.5%) | 51.0% | 69.7% | 0.60 / 0.60 | 9.85 (9.50–10.20) |
| `LAUNCH_EMPTY` Phased launch from an empty fund | 85.7% (85.0%–86.4%) | 47.5% | 47.7% (46.7%–48.7%) | 64.5% | 84.1% | 1.77 / 2.00 | 17.39 (16.29–18.45) |

Litres go unserved under **every** arm in 33.4% of paths and under none in 37.0%. The first figure is what no pricing rule here avoids.

A missed payment means unpaid claims above BOB 10M. A fund that sells less fuel also owes less, so read unpaid claims together with litres not served. The importer has no credit in this model: an unpaid claim is a cargo it cannot buy.

Same paths, against `PASS_THROUGH` (percentage points, paired standard error):

| Arm | Misses a payment | Litres not served |
|---|---:|---:|
| `CAP_060` | +17.3 ± 0.4 | +27.3 ± 0.4 |
| `CAP_060_LEVY` | +17.8 ± 0.4 | +26.9 ± 0.4 |
| `ADAPTIVE` | +7.1 ± 0.3 | +11.8 ± 0.3 |
| `ADAPTIVE_EMERGENCY` | +6.6 ± 0.3 | +7.9 ± 0.3 |
| `CORRIDOR_WIDE` | +5.8 ± 0.3 | +20.1 ± 0.4 |
| `CORRIDOR_AND_CAP` | +16.9 ± 0.4 | +28.1 ± 0.4 |
| `LAUNCH_EMPTY` | +34.1 ± 0.5 | +14.2 ± 0.3 |

Depletion and recovery (CHV-05):

| Arm | Paths with unpaid claims | Cleared by the end | Median month of the first | Median months until cleared |
|---|---:|---:|---:|---:|
| `PASS_THROUGH` | 5,163 | 30.4% | 16 | 8 |
| `CAP_060` | 6,889 | 14.9% | 11 | 8 |
| `CAP_060_LEVY` | 6,947 | 16.9% | 12 | 8 |
| `ADAPTIVE` | 5,877 | 27.6% | 13 | 8 |
| `ADAPTIVE_EMERGENCY` | 5,818 | 36.7% | 13 | 8 |
| `CORRIDOR_WIDE` | 5,744 | 8.0% | 14 | 5 |
| `CORRIDOR_AND_CAP` | 6,850 | 12.4% | 11 | 7 |
| `LAUNCH_EMPTY` | 8,568 | 44.6% | 2 | 11 |

## How much the answer depends on the model

Lowest and highest share over all conditions. This spread is model uncertainty; more paths do not shrink it.

**First 36 months**

| Arm | Misses a payment | Litres not served |
|---|---|---|
| `PASS_THROUGH` | 51.6% (`BASE`) to 58.3% (`FX_V01`) | 20.2% (`FX_NO_QUOTA`) to 89.2% (`OBS_REGIMES_QUOTA`) |
| `CAP_060` | 68.2% (`OBS_REGIMES_QUOTA`) to 73.5% (`FX_V01`) | 58.3% (`FX_NO_QUOTA`) to 90.2% (`OBS_REGIMES_QUOTA`) |
| `CAP_060_LEVY` | 69.2% (`OBS_REGIMES_QUOTA`) to 74.3% (`FX_V01`) | 58.1% (`FX_NO_QUOTA`) to 90.2% (`OBS_REGIMES_QUOTA`) |
| `ADAPTIVE` | 58.8% (`BASE`) to 65.1% (`FX_V01`) | 39.5% (`FX_NO_QUOTA`) to 89.6% (`OBS_REGIMES_QUOTA`) |
| `ADAPTIVE_EMERGENCY` | 58.2% (`BASE`) to 64.5% (`FX_V01`) | 33.4% (`FX_NO_QUOTA`) to 89.6% (`OBS_REGIMES_QUOTA`) |
| `CORRIDOR_WIDE` | 57.4% (`BASE`) to 63.1% (`OBS_REGIMES`) | 47.0% (`OBS_VOLATILITY`) to 90.3% (`OBS_REGIMES_QUOTA`) |
| `CORRIDOR_AND_CAP` | 68.5% (`BASE`) to 73.3% (`FX_V01`) | 59.0% (`FX_NO_QUOTA`) to 90.4% (`OBS_REGIMES_QUOTA`) |
| `LAUNCH_EMPTY` | 85.7% (`BASE`) to 89.3% (`FX_V01`) | 42.7% (`FX_NO_QUOTA`) to 90.0% (`OBS_REGIMES_QUOTA`) |

### Share of paths with a missed payment, first 36 months, by condition

| Condition | `PASS_THROUGH` | `CAP_060` | `CAP_060_LEVY` | `ADAPTIVE` | `ADAPTIVE_EMERGENCY` | `CORRIDOR_WIDE` | `CORRIDOR_AND_CAP` | `LAUNCH_EMPTY` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BASE` Six-month blocks of observed returns; mild exchange-rate regimes | 51.6% | 68.9% | 69.5% | 58.8% | 58.2% | 57.4% | 68.5% | 85.7% |
| `FX_V01` The v0.1 exchange-rate model: 5% drift, 15% volatility, USD always available | 58.3% | 73.5% | 74.3% | 65.1% | 64.5% | 61.4% | 73.3% | 89.3% |
| `FX_NO_QUOTA` Same exchange rates as BASE, but USD always available | 51.9% | 69.0% | 69.7% | 59.1% | 58.5% | 57.7% | 68.6% | 85.8% |
| `OBS_VOLATILITY` Observed USDT/BOB monthly spread, no trend, months independent; USD always available | 55.8% | 70.0% | 71.1% | 62.5% | 62.0% | 60.6% | 70.3% | 87.9% |
| `OBS_REGIMES` Observed calm, falling and rising months with their persistence; USD always available | 56.0% | 69.3% | 70.2% | 62.5% | 62.0% | 63.1% | 70.5% | 87.1% |
| `OBS_REGIMES_QUOTA` As OBS_REGIMES, with the assumed crisis quota in rising months | 53.1% | 68.2% | 69.2% | 60.8% | 60.3% | 61.3% | 69.5% | 86.6% |
| `OBS_REGIMES_INDEPENDENT` As OBS_REGIMES, unrelated to diesel | 55.0% | 68.6% | 69.9% | 61.8% | 61.4% | 62.9% | 70.2% | 86.6% |

### Share of paths with litres not served, first 36 months, by condition

| Condition | `PASS_THROUGH` | `CAP_060` | `CAP_060_LEVY` | `ADAPTIVE` | `ADAPTIVE_EMERGENCY` | `CORRIDOR_WIDE` | `CORRIDOR_AND_CAP` | `LAUNCH_EMPTY` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BASE` | 33.5% | 60.8% | 60.5% | 45.4% | 41.4% | 53.6% | 61.6% | 47.7% |
| `FX_V01` | 27.2% | 63.9% | 64.3% | 47.6% | 41.3% | 48.0% | 64.0% | 52.9% |
| `FX_NO_QUOTA` | 20.2% | 58.3% | 58.1% | 39.5% | 33.4% | 47.0% | 59.0% | 42.7% |
| `OBS_VOLATILITY` | 26.5% | 61.3% | 61.5% | 47.2% | 42.0% | 47.0% | 62.4% | 54.7% |
| `OBS_REGIMES` | 28.8% | 61.4% | 61.9% | 48.6% | 43.8% | 48.9% | 63.7% | 55.6% |
| `OBS_REGIMES_QUOTA` | 89.2% | 90.2% | 90.2% | 89.6% | 89.6% | 90.3% | 90.4% | 90.0% |
| `OBS_REGIMES_INDEPENDENT` | 27.3% | 60.3% | 60.8% | 46.9% | 41.6% | 48.5% | 63.1% | 53.4% |

## How extreme the paths get

Diesel in USD/L. Observed range 0.21 to 1.13. Nothing is truncated or redrawn: resampled returns compound, so long horizons reach levels never seen.

| Condition | Month | Diesel p5 / p50 / p95 / p99 | Paths above the observed maximum | Above twice it | BOB/USD p50 / p95 | Reach a crisis / a freeze |
|---|---:|---|---:|---:|---|---|
| `BASE` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 12.8 / 20.7 | 18.8% / 3.7% |
| `FX_V01` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 13.7 / 21.1 | — |
| `FX_NO_QUOTA` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 12.8 / 20.7 | 18.8% / 3.7% |
| `OBS_VOLATILITY` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 11.8 / 22.8 | — |
| `OBS_REGIMES` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 11.9 / 31.3 | — |
| `OBS_REGIMES_QUOTA` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 11.9 / 31.3 | — |
| `OBS_REGIMES_INDEPENDENT` | 36 | 0.30 / 1.04 / 2.88 / 4.31 | 74.3% | 16.0% | 11.9 / 31.2 | — |

## Stress atlas (no probabilities)

One path each. Unpaid claims in BOB bn at the worst moment; service is litres served over litres asked.

**`USDT_2024_2026`** Shape of USDT/BOB, August 2024 to December 2026, then flat, 36 months. Observed offers rescaled to the starting rate, diesel fixed. One past path, no probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 3.75 | 20.28 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 20.28 | 1.37 | 0.00 | 204 | 100.0% | 0 |
| `CAP_060_LEVY` | 0.60 | 20.39 | 1.47 | 0.00 | 206 | 100.0% | 0 |
| `ADAPTIVE` | 1.50 | 20.28 | 0.62 | 0.00 | 106 | 100.0% | 0 |
| `ADAPTIVE_EMERGENCY` | 2.32 | 20.03 | 0.50 | 0.00 | 66 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 3.75 | 20.28 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CORRIDOR_AND_CAP` | 0.60 | 20.28 | 1.37 | 0.00 | 204 | 100.0% | 0 |
| `LAUNCH_EMPTY` | 2.00 | 20.53 | 1.28 | 0.00 | 207 | 100.0% | 0 |

**`RATE_RELEASE_2026`** BOB/USD +40% from month 4, for good, 36 months. Size of the official move from 6.96 to 9.73 on 26 June 2026. No probability.

| Arm | Largest rise | End price | Unpaid claims, worst | Still owed at the end | Days in arrears | Service | Days short |
|---|---:|---:|---:|---:|---:|---:|---:|
| `PASS_THROUGH` | 7.18 | 26.04 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CAP_060` | 0.60 | 26.04 | 4.48 | 4.48 | 965 | 40.4% | 672 |
| `CAP_060_LEVY` | 0.60 | 26.29 | 4.48 | 4.28 | 965 | 40.6% | 670 |
| `ADAPTIVE` | 1.50 | 26.29 | 2.34 | 1.12 | 964 | 95.6% | 50 |
| `ADAPTIVE_EMERGENCY` | 2.07 | 26.29 | 1.73 | 0.39 | 963 | 100.0% | 0 |
| `CORRIDOR_WIDE` | 7.18 | 26.04 | 0.00 | 0.00 | 0 | 100.0% | 0 |
| `CORRIDOR_AND_CAP` | 0.60 | 26.04 | 4.48 | 4.48 | 965 | 40.4% | 672 |
| `LAUNCH_EMPTY` | 2.00 | 26.29 | 2.67 | 1.51 | 996 | 88.5% | 130 |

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
