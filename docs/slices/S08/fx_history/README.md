# S08 follow-up: conditions fitted to the observed exchange rate

Status: merged by the owner on 2026-12-22 (PR #20). Requested by the owner on 2026-12-22. No S08 code or evidence changed.

S08 assumed its exchange rate. This run repeats the experiment for 36 months with conditions fitted to public USDT/BOB
offers. The shares stay conditional on the models: they are not probabilities for Bolivia.

## The observed history

| Period | BOB per USD | Source |
|---|---|---|
| End of 2008 to 1 Nov 2011 | Official, sell 7.07 falling to 6.97 | BCB yearly tables |
| 2 Nov 2011 to 26 Jun 2026 | Official, fixed: sell 6.96, buy 6.86 | BCB yearly tables; RD 88/2026 |
| 5 Aug 2024 to 22 Dec 2026 | USDT offers on Binance P2P, daily middle 9.00 to 16.68, no missing day | [mauforonda/dolares](https://github.com/mauforonda/dolares) |
| 1 Dec 2025 to 26 Jun 2026 | BCB reference value, published beside the fixed rate | same |
| From 26 Jun 2026 | BCB official floating rate: 9.73 first, 12.64 on 9 Sep, 11.71 on 22 Dec | BCB daily file: all 123 sessions recomputed and equal to the published collections |

The conditions use the USDT series: the official rate did not move while it was fixed, and the floating one has six months of
data. USDT months changed by 6.6% (standard deviation), and one month's move tends to continue into the next (correlation 0.48).
Its correlation with diesel over 24 months is 0.06, with a 95% interval of -0.35 to 0.46: unknown in practice.

## Conditions

| Condition | Exchange rate | USD |
|---|---|---|
| `BASE`, `FX_NO_QUOTA`, `FX_V01` | As in S08, for reference | As in S08 |
| `OBS_VOLATILITY` | Observed monthly spread, no trend, months independent | Always available |
| `OBS_REGIMES` | Calm, falling and rising months, with observed sizes and persistence | Always available |
| `OBS_REGIMES_QUOTA` | Same | **Assumed** quota of USD 6M a day in rising months |
| `OBS_REGIMES_INDEPENDENT` | Same, unrelated to diesel | Always available |

`experiments/s08/fx_history/`: `fit_fx.py` (fit; checks the raw files by SHA-256), `fx_fit.json`, `make_plan.py`, `risk.json`.
The plan was committed before the full run (after one 200-path trial). Evidence: [`a9deb968550ab1e9`](evidence/a9deb968550ab1e9/RISK.md),
all run checks pass.

## Results, first 36 months, fund seeded with BOB 1.5 billion (launch: zero)

| Arm | Fund misses a payment: `BASE` | `OBS_REGIMES` | Litres unserved: `FX_NO_QUOTA` | `OBS_REGIMES` | `OBS_REGIMES_QUOTA` |
|---|---:|---:|---:|---:|---:|
| Full pass-through | 52% | 56% | 20% | 29% | 89% |
| Fixed cap 0.60 | 69% | 69% | 58% | 61% | 90% |
| Fixed cap 0.60 with levy | 69% | 70% | 58% | 62% | 90% |
| Adaptive cap | 59% | 63% | 39% | 49% | 90% |
| Adaptive cap with emergency band | 58% | 62% | 33% | 44% | 90% |
| Wide corridor | 57% | 63% | 47% | 49% | 90% |
| Wide corridor and cap | 69% | 71% | 59% | 64% | 90% |
| Launch from an empty fund | 86% | 87% | 43% | 56% | 90% |

- **How often the fund misses a payment barely moves:** 0 to 6 points more than `BASE`. Diesel, common to all, already drives it.
- **How bad it gets under pass-through does move.** The worst 5% of cases average BOB 12.9 billion unpaid, against 7.9 in `BASE`.
  Its largest monthly price rise is 4.42 BOB/L at the median, against 3.34.
- **Whether dollars can be bought matters most.** If rising months also bring the assumed quota, some litres go unserved in
  about 90% of paths under every rule. That quota is invented; no source here measures it.
- Replaying the actual USDT path of 2024 to 2026 with diesel fixed, every rule serves all the fuel; the 0.60 cap is behind on
  payments for 204 days. A lasting +40%, the size of the June 2026 change, leaves the 0.60 cap serving 40% of the litres.

## Limits

- USDT is a street price of listed offers, not trades and not the importer's rate. Its swings come from a period when the
  official rate was fixed; the floating rate may behave differently.
- 28 monthly changes, one episode: four rising and six falling months. The state sizes and persistence are weakly known.
- No USDT data before 5 August 2024, so the start of the shortage in 2023 is missing.
- The fitted counts implied a rise of about 1% a month. It was removed, as S08 does for diesel; 0.27% was observed.
- 36 months only: the data cannot support ten years. BASE is repeated with other draws, within 1.5 points of S08.
- The source repository states no licence, so only monthly averages and fitted values are kept. The BCB's reuse terms are not
  reviewed. CI cannot redo the fit from the raw files; it checks the fit against the monthly averages.
