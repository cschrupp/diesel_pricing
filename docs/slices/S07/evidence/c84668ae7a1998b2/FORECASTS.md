# S07 forecasts and anchors `c84668ae7a1998b2`

S07 rolling-origin forecasts, anchors, forward adapter and anchor ablation (E38-E43, CHV-04)

Run checks **PASS** (well-formed evidence, not skill). No official price and no recommendation.

| Check | Result | Detail |
|---|---|---|
| KNOWN_ORIGINS | PASS | 243 months, 183 one-month origins (E38: 243 and 183) |
| LEGACY_SCORES_REPRODUCED | PASS | largest difference 3.8e-07 USD/L |
| NO_LOOK_AHEAD | PASS | 0 of 6336 forecasts used data released after the cutoff |
| RETROSPECTIVE_LABEL | PASS | vintage RETROSPECTIVE: out-of-sample claim False |
| NO_MEASURED_CURVE_CLAIM | PASS | measured curve NOT_HELD |
| NO_INVENTED_CURVE | PASS | an unavailable term has a reason and no value |
| S06_IDENTITIES | PASS | 74 arm runs, all S06 checks |
| PAIRED_TAPES | PASS | every arm of a tape settles the same daily cost and the same requested litres |

## Forecast backtest (E38, E40, E42)

Series `V01_EIA_GULF_ULSD_M_TRANSCRIBED` (PROXY, RETROSPECTIVE), 2006-06-01 to 2026-08-01. 183 origins, expanding window, 6336 forecasts. USD per litre. Not out-of-sample evidence: the values are today's revised series with assumed release dates.

**Mean absolute error** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.0404 | 0.0602 | 0.0754 | 0.1051 | 0.1547 | 0.2196 |
| `MEAN_12` | 0.0914 | 0.1012 | 0.1100 | 0.1344 | 0.1712 | 0.2270 |
| `SEASONAL_NAIVE` | 0.1550 | 0.1544 | 0.1537 | 0.1527 | 0.1547 | 0.2196 |
| `LOG_AR1` | 0.0402 | 0.0597 | 0.0733 | 0.1010 | 0.1434 | 0.1876 |
| `DIFF_AR1` | 0.0407 | 0.0630 | 0.0791 | 0.1084 | 0.1555 | 0.2213 |
| `EW_VOL` | 0.0404 | 0.0602 | 0.0754 | 0.1051 | 0.1547 | 0.2196 |

**CRPS** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.0302 | 0.0474 | 0.0599 | 0.0900 | 0.1396 | 0.1861 |
| `MEAN_12` | 0.0748 | 0.0843 | 0.0931 | 0.1164 | 0.1503 | 0.1902 |
| `SEASONAL_NAIVE` | 0.1256 | 0.1274 | 0.1290 | 0.1334 | 0.1396 | 0.1861 |
| `LOG_AR1` | 0.0299 | 0.0459 | 0.0569 | 0.0814 | 0.1172 | 0.1469 |
| `DIFF_AR1` | 0.0303 | 0.0488 | 0.0620 | 0.0899 | 0.1394 | 0.1852 |
| `EW_VOL` | 0.0298 | 0.0470 | 0.0597 | 0.0878 | 0.1321 | 0.1853 |

**Coverage of the 80% interval** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.7596 | 0.7857 | 0.8066 | 0.7584 | 0.7791 | 0.7312 |
| `MEAN_12` | 0.8033 | 0.8132 | 0.7956 | 0.7865 | 0.7558 | 0.6750 |
| `SEASONAL_NAIVE` | 0.8142 | 0.8077 | 0.8011 | 0.7921 | 0.7791 | 0.7312 |
| `LOG_AR1` | 0.7596 | 0.7857 | 0.7956 | 0.7697 | 0.7442 | 0.6625 |
| `DIFF_AR1` | 0.7814 | 0.7308 | 0.7845 | 0.7809 | 0.7849 | 0.7312 |
| `EW_VOL` | 0.7978 | 0.7967 | 0.8066 | 0.7921 | 0.7500 | 0.6875 |

**Coverage of the 90% interval** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.8907 | 0.8516 | 0.8785 | 0.8820 | 0.8605 | 0.7625 |
| `MEAN_12` | 0.8962 | 0.9066 | 0.9006 | 0.8764 | 0.8372 | 0.7188 |
| `SEASONAL_NAIVE` | 0.8907 | 0.8901 | 0.8895 | 0.8708 | 0.8605 | 0.7625 |
| `LOG_AR1` | 0.8852 | 0.8626 | 0.8895 | 0.8764 | 0.8198 | 0.7688 |
| `DIFF_AR1` | 0.8852 | 0.8516 | 0.8674 | 0.8708 | 0.8779 | 0.7937 |
| `EW_VOL` | 0.9071 | 0.8846 | 0.8840 | 0.9045 | 0.8314 | 0.7562 |

**Width of the 80% interval** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.1113 | 0.1961 | 0.2563 | 0.3926 | 0.6037 | 0.7128 |
| `MEAN_12` | 0.3423 | 0.3874 | 0.4306 | 0.5273 | 0.6023 | 0.6631 |
| `SEASONAL_NAIVE` | 0.6052 | 0.6058 | 0.6065 | 0.6078 | 0.6037 | 0.7128 |
| `LOG_AR1` | 0.1092 | 0.1807 | 0.2367 | 0.3354 | 0.4872 | 0.4917 |
| `DIFF_AR1` | 0.1194 | 0.1892 | 0.2634 | 0.3833 | 0.6082 | 0.7263 |
| `EW_VOL` | 0.1165 | 0.2021 | 0.2689 | 0.4115 | 0.5858 | 0.6784 |

**Brier score, price up more than 10%** by months ahead

| Model | 1 | 2 | 3 | 6 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|
| `NO_CHANGE` | 0.0937 | 0.1753 | 0.1916 | 0.2479 | 0.2798 | 0.2673 |
| `MEAN_12` | 0.2641 | 0.2444 | 0.2906 | 0.3203 | 0.3067 | 0.2821 |
| `SEASONAL_NAIVE` | 0.2998 | 0.2709 | 0.3155 | 0.3318 | 0.2798 | 0.2673 |
| `LOG_AR1` | 0.0927 | 0.1639 | 0.1698 | 0.2070 | 0.2097 | 0.1955 |
| `DIFF_AR1` | 0.0991 | 0.1883 | 0.1990 | 0.2461 | 0.2761 | 0.2665 |
| `EW_VOL` | 0.0909 | 0.1658 | 0.1823 | 0.2316 | 0.2617 | 0.2716 |

**By volatility regime at the origin**, 2 months ahead (the pricing decision's horizon)

| Regime | Model | n | MAE | CRPS | Coverage 80% |
|---|---|---:|---:|---:|---:|
| CALM | `NO_CHANGE` | 70 | 0.0572 | 0.0480 | 0.83 |
| CALM | `MEAN_12` | 70 | 0.0735 | 0.0706 | 0.89 |
| CALM | `SEASONAL_NAIVE` | 70 | 0.1134 | 0.1055 | 0.90 |
| CALM | `LOG_AR1` | 70 | 0.0570 | 0.0460 | 0.83 |
| CALM | `DIFF_AR1` | 70 | 0.0607 | 0.0492 | 0.81 |
| CALM | `EW_VOL` | 70 | 0.0572 | 0.0475 | 0.81 |
| VOLATILE | `NO_CHANGE` | 112 | 0.0621 | 0.0470 | 0.76 |
| VOLATILE | `MEAN_12` | 112 | 0.1185 | 0.0929 | 0.77 |
| VOLATILE | `SEASONAL_NAIVE` | 112 | 0.1801 | 0.1411 | 0.75 |
| VOLATILE | `LOG_AR1` | 112 | 0.0614 | 0.0458 | 0.76 |
| VOLATILE | `DIFF_AR1` | 112 | 0.0644 | 0.0485 | 0.68 |
| VOLATILE | `EW_VOL` | 112 | 0.0621 | 0.0467 | 0.79 |

**Against the baseline** (rule fixed in the plan; it decides on challengers only)

| Model | Verdict | CRPS change by horizon | HAC t at decision horizon | Conditions failed |
|---|---|---|---:|---|
| `DIFF_AR1` | **NOT_RETAINED** | 1m +0.2%, 2m +3.1%, 3m +3.6%, 6m -0.2%, 12m -0.2%, 24m -0.5% | 1.21 | LOWER_CRPS_AT_EVERY_HORIZON, LOWER_CRPS_IN_EVERY_REGIME, SIGNIFICANT_AT_DECISION_HORIZON |
| `EW_VOL` | **NOT_RETAINED** | 1m -1.4%, 2m -0.8%, 3m -0.2%, 6m -2.5%, 12m -5.4%, 24m -0.4% | -1.49 | SIGNIFICANT_AT_DECISION_HORIZON |
| `MEAN_12` | **WOULD_NOT_PASS** | 1m +147.4%, 2m +78.0%, 3m +55.6%, 6m +29.3%, 12m +7.6%, 24m +2.2% | 7.17 | LOWER_CRPS_AT_EVERY_HORIZON, LOWER_CRPS_IN_EVERY_REGIME, SIGNIFICANT_AT_DECISION_HORIZON |
| `SEASONAL_NAIVE` | **WOULD_NOT_PASS** | 1m +315.1%, 2m +169.0%, 3m +115.5%, 6m +48.2%, 12m +0.0%, 24m +0.0% | 11.07 | LOWER_CRPS_AT_EVERY_HORIZON, LOWER_CRPS_IN_EVERY_REGIME, SIGNIFICANT_AT_DECISION_HORIZON |
| `LOG_AR1` | **WOULD_PASS** | 1m -1.3%, 2m -3.1%, 3m -4.9%, 6m -9.6%, 12m -16.0%, 24m -21.1% | -1.96 | none |

`WOULD_PASS` and `WOULD_NOT_PASS` put the other baselines through the same conditions. That comparison was added after the first run, so it is a lead for a new test, not a selection.

Forecast in use after this rule: **`NO_CHANGE`**.

## Anchor terms (R2 §6.1)

Each term against the mean of the following months. `SPOT` is the last known month; `MODEL` is `LOG_AR1` at 24 months. USD per litre.

| Term | MAE, next 12m | Bias, next 12m | MAE, next 24m | Bias, next 24m |
|---|---:|---:|---:|---:|
| `SPOT` | 0.0924 | +0.0036 | 0.1303 | +0.0148 |
| `H6` | 0.1070 | +0.0068 | 0.1413 | +0.0180 |
| `H12` | 0.1261 | +0.0082 | 0.1543 | +0.0176 |
| `H24` | 0.1451 | +0.0029 | 0.1640 | +0.0088 |
| `MODEL` | 0.0933 | -0.0145 | 0.1120 | -0.0042 |

## Forward curve adapter (E41)

Measured curve: **NOT_HELD**. No live or historical futures curve has been acquired or licensed (R2 §7.1, R21). Contracts used: exactly 12 and 24 months after the effective month.

| Case | Status | USD/L | Settled | Reason |
|---|---|---:|---|---|
| `SYNTHETIC_COMPLETE` | SYNTHETIC | 0.9999968870 | 2026-12-15 | ok |
| `MISSING_MATURITY` | UNAVAILABLE | none | none | SYN_MISSING_MATURITY: no 2029-01 contract settled on 2026-12-15; not interpolated |
| `NO_DECLARED_BASIS` | UNAVAILABLE | none | none | no declared basis from NYH_ULSD_FUTURES to US_GULF_ULSD_SPOT |
| `STALE_SETTLEMENT` | UNAVAILABLE | none | none | SYN_RETURNS_TO_BASE: latest settlement 2029-06-15 is 39 days old (limit 14) |
| `BEFORE_FIRST_SETTLEMENT` | UNAVAILABLE | none | none | SYN_RETURNS_TO_BASE: no settlement available at the cutoff |
| `NO_CURVE` | UNAVAILABLE | none | none | no forward curve is held |

## Corridor bands on rolling origins (CHV-04)

Band from months known at the origin, price 2 months later, 182 origins. Net cost and peak outlay in USD per litre of monthly volume, summed over all months, at 100% / 50% coverage. Positive net cost: the fund paid more than it collected.

| Band | Status | Above | Below | Mean width | Net cost | Peak outlay | Late origins: above / below | Late net cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `TAIL_MEAN_EXPANDING` | AS_OF | 11% | 16% | 0.429 | +0.38 / +0.19 | 0.38 / 0.19 | 23% / 0% | +1.39 |
| `TAIL_MEAN_36M` | AS_OF | 24% | 23% | 0.300 | +1.01 / +0.50 | 1.01 / 0.50 | 17% / 21% | +1.26 |
| `QUANTILE_EXPANDING` | AS_OF | 12% | 15% | 0.432 | +0.79 / +0.40 | 0.79 / 0.40 | 23% / 0% | +1.45 |
| `QUANTILE_36M` | AS_OF | 21% | 22% | 0.323 | +1.27 / +0.64 | 1.27 / 0.64 | 15% / 21% | +1.18 |
| `EW_QUANTILE_12M` | AS_OF | 15% | 12% | 0.346 | +0.84 / +0.42 | 0.84 / 0.42 | 12% / 4% | +0.84 |
| `VOL_ADJUSTED` | AS_OF | 5% | 7% | 0.479 | +0.06 / +0.03 | 0.06 / 0.03 | 8% / 0% | +0.41 |
| `FORWARD_ANCHORED` | BLOCKED: no measured forward curve is held | | | | | | | |
| `FULL_SAMPLE_TAIL_MEAN` | DESCRIPTIVE_ONLY | 9% | 14% | 0.466 | +0.45 / +0.23 | 0.45 / 0.23 | n/a | n/a |

Late origins: the last 48. They were not held back from the author, so they are not a pristine holdout.

## Controller with and without an anchor (E43)

Same tape, controller, fund and litres; only the published reference changes. Observed windows use the proxy USD price with FX fixed at 12.00 and other costs at 3.66 BOB/L: they are scenarios, not past Bolivian prices. Fund amounts in BOB millions.

| Controller | Arm | Verdict | Windows steadier | Windows not costlier | Persistent shock not costlier |
|---|---|---|---:|---:|---|
| `CAP_060` | `HISTORY_12` | **REJECTED** | 5/5 | 2/5 | yes |
| `CAP_060` | `HISTORY_24` | **REJECTED** | 5/5 | 2/5 | no |
| `CAP_060` | `MODEL_24` | **REJECTED** | 4/5 | 2/5 | yes |
| `CAP_060` | `FORECAST_2M` | **REJECTED** | 0/5 | 5/5 | yes |
| `CAP_060` | `FORWARD_MIX` | **BLOCKED** | n/a | n/a | no |
| `ADAPTIVE` | `HISTORY_12` | **REJECTED** | 5/5 | 2/5 | no |
| `ADAPTIVE` | `HISTORY_24` | **REJECTED** | 5/5 | 2/5 | no |
| `ADAPTIVE` | `MODEL_24` | **REJECTED** | 4/5 | 3/5 | yes |
| `ADAPTIVE` | `FORECAST_2M` | **REJECTED** | 0/5 | 5/5 | yes |
| `ADAPTIVE` | `FORWARD_MIX` | **BLOCKED** | n/a | n/a | no |

### `OBSERVED_2011_06`: Proxy price Jun 2011 to May 2014

OBSERVED_PROXY, 2011-06-01 to 2014-05-31, start price 15.19 BOB/L. Real USD proxy path, fixed FX and local costs.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.3249 | +0.60 / -0.60 | 0.4889 | 311 | 0 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.3694 | +0.60 / -0.60 | 0.5270 | 298 | 0 | none |
| `CAP_060` | `HISTORY_12` | 0.2549 | +0.60 / -0.60 | 0.4453 | 680 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_12` | 0.2926 | +0.60 / -0.60 | 0.4903 | 481 | 0 | ANCHORED 35 |
| `CAP_060` | `HISTORY_24` | 0.2763 | +0.60 / -0.60 | 0.5797 | 1,775 | 275 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_24` | 0.2871 | +0.64 / -0.66 | 0.5739 | 1,410 | 0 | ANCHORED 35 |
| `CAP_060` | `MODEL_24` | 0.3020 | +0.60 / -0.60 | 0.5712 | 2,393 | 893 | ANCHORED 35 |
| `ADAPTIVE` | `MODEL_24` | 0.3303 | +0.81 / -0.80 | 0.4968 | 1,118 | 0 | ANCHORED 35 |
| `CAP_060` | `FORECAST_2M` | 0.4189 | +0.60 / -0.60 | 0.5178 | 219 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `FORECAST_2M` | 0.4309 | +0.60 / -0.60 | 0.5470 | 219 | 0 | ANCHORED 35 |
| `CAP_060` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |
| `ADAPTIVE` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |

### `OBSERVED_2014_06`: Proxy price Jun 2014 to May 2017

OBSERVED_PROXY, 2014-06-01 to 2017-05-31, start price 14.85 BOB/L. Real USD proxy path, fixed FX and local costs.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.3671 | +0.60 / -0.60 | 0.7242 | 0 | 0 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.3743 | +0.60 / -0.60 | 0.6943 | 0 | 0 | none |
| `CAP_060` | `HISTORY_12` | 0.2629 | +0.42 / -0.60 | 0.8618 | 0 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_12` | 0.2700 | +0.42 / -0.60 | 0.8211 | 0 | 0 | ANCHORED 35 |
| `CAP_060` | `HISTORY_24` | 0.2757 | +0.40 / -0.60 | 1.1031 | 0 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_24` | 0.2829 | +0.40 / -0.60 | 1.0260 | 0 | 0 | ANCHORED 35 |
| `CAP_060` | `MODEL_24` | 0.3731 | +0.60 / -0.60 | 0.8004 | 4 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `MODEL_24` | 0.3803 | +0.60 / -0.60 | 0.6956 | 4 | 0 | ANCHORED 35 |
| `CAP_060` | `FORECAST_2M` | 0.3906 | +0.60 / -0.60 | 0.6922 | 0 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `FORECAST_2M` | 0.3977 | +0.60 / -0.60 | 0.6591 | 0 | 0 | ANCHORED 35 |
| `CAP_060` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |
| `ADAPTIVE` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |

### `OBSERVED_2017_06`: Proxy price Jun 2017 to May 2020

OBSERVED_PROXY, 2017-06-01 to 2020-05-31, start price 9.26 BOB/L. Real USD proxy path, fixed FX and local costs.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.3343 | +0.60 / -0.60 | 0.6633 | 1,107 | 0 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.3363 | +0.70 / -0.60 | 0.6459 | 621 | 0 | none |
| `CAP_060` | `HISTORY_12` | 0.2506 | +0.45 / -0.60 | 0.6961 | 1,751 | 251 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_12` | 0.2834 | +0.53 / -0.75 | 0.6321 | 1,191 | 0 | ANCHORED 35 |
| `CAP_060` | `HISTORY_24` | 0.2483 | +0.42 / -0.60 | 0.7862 | 2,370 | 870 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_24` | 0.2677 | +0.49 / -0.71 | 0.7589 | 1,794 | 294 | ANCHORED 35 |
| `CAP_060` | `MODEL_24` | 0.3074 | +0.60 / -0.60 | 0.6302 | 650 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `MODEL_24` | 0.3146 | +0.60 / -0.60 | 0.6035 | 393 | 0 | ANCHORED 35 |
| `CAP_060` | `FORECAST_2M` | 0.4140 | +0.60 / -0.60 | 0.6685 | 996 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `FORECAST_2M` | 0.4309 | +0.79 / -0.75 | 0.6517 | 557 | 0 | ANCHORED 35 |
| `CAP_060` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |
| `ADAPTIVE` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |

### `OBSERVED_2020_06`: Proxy price Jun 2020 to May 2023

OBSERVED_PROXY, 2020-06-01 to 2023-05-31, start price 8.15 BOB/L. Real USD proxy path, fixed FX and local costs.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.4543 | +0.60 / -0.60 | 1.4086 | 7,040 | 5,540 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.7660 | +1.50 / -1.50 | 1.2212 | 3,810 | 2,310 | none |
| `CAP_060` | `HISTORY_12` | 0.3966 | +0.60 / -0.60 | 1.6639 | 8,088 | 6,588 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_12` | 0.5780 | +1.50 / -1.35 | 1.4339 | 5,863 | 4,363 | ANCHORED 35 |
| `CAP_060` | `HISTORY_24` | 0.3706 | +0.60 / -0.60 | 1.5786 | 8,288 | 6,788 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_24` | 0.5457 | +1.50 / -1.50 | 1.3216 | 6,310 | 4,810 | ANCHORED 35 |
| `CAP_060` | `MODEL_24` | 0.4406 | +0.60 / -0.60 | 1.3214 | 7,049 | 5,549 | ANCHORED 35 |
| `ADAPTIVE` | `MODEL_24` | 0.6906 | +1.50 / -1.50 | 1.0816 | 3,969 | 2,469 | ANCHORED 35 |
| `CAP_060` | `FORECAST_2M` | 0.5217 | +0.60 / -0.60 | 1.4673 | 7,265 | 5,765 | ANCHORED 35 |
| `ADAPTIVE` | `FORECAST_2M` | 0.8791 | +1.50 / -1.50 | 1.1874 | 3,281 | 1,781 | ANCHORED 35 |
| `CAP_060` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |
| `ADAPTIVE` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |

### `OBSERVED_2023_06`: Proxy price Jun 2023 to May 2026

OBSERVED_PROXY, 2023-06-01 to 2026-05-31, start price 12.77 BOB/L. Real USD proxy path, fixed FX and local costs.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.4203 | +0.60 / -0.60 | 1.1647 | 3,299 | 1,799 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.5440 | +1.50 / -0.93 | 1.1491 | 2,923 | 1,423 | none |
| `CAP_060` | `HISTORY_12` | 0.3349 | +0.60 / -0.60 | 1.1020 | 2,222 | 722 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_12` | 0.4180 | +1.50 / -0.67 | 1.0490 | 2,779 | 1,279 | ANCHORED 35 |
| `CAP_060` | `HISTORY_24` | 0.3383 | +0.60 / -0.60 | 1.1985 | 1,248 | 0 | ANCHORED 35 |
| `ADAPTIVE` | `HISTORY_24` | 0.4100 | +1.50 / -0.61 | 1.1316 | 1,903 | 403 | ANCHORED 35 |
| `CAP_060` | `MODEL_24` | 0.3571 | +0.60 / -0.60 | 1.1198 | 4,248 | 2,748 | ANCHORED 35 |
| `ADAPTIVE` | `MODEL_24` | 0.4900 | +1.50 / -1.00 | 1.1122 | 2,960 | 1,460 | ANCHORED 35 |
| `CAP_060` | `FORECAST_2M` | 0.4480 | +0.60 / -0.60 | 1.1698 | 3,491 | 1,991 | ANCHORED 35 |
| `ADAPTIVE` | `FORECAST_2M` | 0.5771 | +1.50 / -1.00 | 1.1499 | 2,893 | 1,393 | ANCHORED 35 |
| `CAP_060` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |
| `ADAPTIVE` | `FORWARD_MIX` | BLOCKED: no measured forward curve is held for observed prices | | | | | |

### `SYNTHETIC_TEMPORARY`: Three months at +4.00 gross, then back

SYNTHETIC, 2027-01-01 to 2029-06-30, start price 18.00 BOB/L. The curve's expectation of a return is right here.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.1241 | +0.60 / -0.60 | 0.5412 | 2,107 | 607 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.3017 | +1.50 / -0.80 | 1.1089 | 1,854 | 354 | none |
| `CAP_060` | `HISTORY_12` | 0.1241 | +0.60 / -0.60 | 0.5412 | 2,107 | 607 | ANCHORED 29 |
| `ADAPTIVE` | `HISTORY_12` | 0.1966 | +1.50 / -1.00 | 0.6674 | 1,854 | 354 | ANCHORED 29 |
| `CAP_060` | `HISTORY_24` | 0.1241 | +0.60 / -0.60 | 0.5412 | 2,107 | 607 | ANCHORED 29 |
| `ADAPTIVE` | `HISTORY_24` | 0.1966 | +1.50 / -1.00 | 0.6674 | 1,854 | 354 | ANCHORED 29 |
| `CAP_060` | `MODEL_24` | 0.1221 | +0.60 / -0.60 | 0.5852 | 2,107 | 607 | ANCHORED 29 |
| `ADAPTIVE` | `MODEL_24` | 0.2997 | +1.50 / -0.80 | 1.0772 | 1,854 | 354 | ANCHORED 29 |
| `CAP_060` | `FORECAST_2M` | 0.1241 | +0.60 / -0.60 | 0.5412 | 2,107 | 607 | ANCHORED 29 |
| `ADAPTIVE` | `FORECAST_2M` | 0.3017 | +1.50 / -0.80 | 1.1089 | 1,854 | 354 | ANCHORED 29 |
| `CAP_060` | `FORWARD_MIX` | 0.1241 | +0.60 / -0.60 | 0.5412 | 2,107 | 607 | ANCHORED 29 |
| `ADAPTIVE` | `FORWARD_MIX` | 0.1966 | +1.50 / -1.00 | 0.6674 | 1,854 | 354 | ANCHORED 29 |

### `SYNTHETIC_PERSISTENT`: +4.00 gross for good

SYNTHETIC, 2027-01-01 to 2029-06-30, start price 18.00 BOB/L. The same curve is wrong here.

| Controller | Arm | Mean monthly move | Largest rise / fall | Mean distance to cost | Prefunding needed | Max arrears | Anchor decisions |
|---|---|---:|---|---:|---:|---:|---|
| `CAP_060` | `NO_ANCHOR` | 0.1379 | +0.60 / 0 | 0.6491 | 3,605 | 2,105 | none |
| `ADAPTIVE` | `NO_ANCHOR` | 0.1466 | +1.50 / 0 | 0.5514 | 1,997 | 497 | none |
| `CAP_060` | `HISTORY_12` | 0.1379 | +0.60 / 0 | 0.6827 | 3,792 | 2,292 | ANCHORED 29 |
| `ADAPTIVE` | `HISTORY_12` | 0.1466 | +1.50 / 0 | 0.6621 | 2,797 | 1,297 | ANCHORED 29 |
| `CAP_060` | `HISTORY_24` | 0.1379 | +0.60 / 0 | 0.9627 | 5,347 | 3,847 | ANCHORED 29 |
| `ADAPTIVE` | `HISTORY_24` | 0.1466 | +1.50 / 0 | 0.8419 | 4,075 | 2,575 | ANCHORED 29 |
| `CAP_060` | `MODEL_24` | 0.1379 | +0.60 / 0 | 0.6491 | 3,605 | 2,105 | ANCHORED 29 |
| `ADAPTIVE` | `MODEL_24` | 0.1466 | +1.50 / 0 | 0.5514 | 1,997 | 497 | ANCHORED 29 |
| `CAP_060` | `FORECAST_2M` | 0.1379 | +0.60 / 0 | 0.6491 | 3,605 | 2,105 | ANCHORED 29 |
| `ADAPTIVE` | `FORECAST_2M` | 0.1466 | +1.50 / 0 | 0.5514 | 1,997 | 497 | ANCHORED 29 |
| `CAP_060` | `FORWARD_MIX` | 0.1138 | +0.60 / 0 | 1.1277 | 6,264 | 4,764 | ANCHORED 29 |
| `ADAPTIVE` | `FORWARD_MIX` | 0.1224 | +1.50 / 0 | 0.8003 | 4,445 | 2,945 | ANCHORED 29 |

## Model card

- **Use**: research comparison of price expectations inside BDPL. In use: `NO_CHANGE`. Not for announcing a price.
- **Target**: monthly average US Gulf Coast ULSD, USD/L, 1, 2, 3, 6, 12, 24 months ahead. A proxy for the Argus benchmark, which is not held. No forecast of the exchange rate, freight or premium.
- **Data cutoff**: 2026-08. Training starts 2006-06; refitted at every origin; first origin has 60 months.
- **Release times**: assumed day 10 of the next month. No archived vintages.
- **Uncertainty**: the model's own past errors, applied to the current centre. Few independent errors exist at 12 and 24 months because the windows overlap.
- **Fixed settings**: volatility decay 0.97, set before any result; nothing was tuned on these scores.
- **Random numbers**: none. The run is deterministic.
- **Known artefact**: a monthly average of daily prices moves partly for a mechanical reason: the month's last days already contain part of next month's average. A model of monthly changes can use this without any real foresight.
