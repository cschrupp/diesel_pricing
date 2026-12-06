# Prototype audit — 4 Dec 2026

Status: evidence from read-only review of the supplied ZIP, NOT formal qualification. Extracted to a temporary directory; original file not modified. Archive SHA-256 `da183314821793a08504306b7097fcf8795e5eff2e9fa581bcc180ce2cb109fd`. Source archive contains 11 files; README, app.py, engine.py, test_engine.py, requirements.txt, make_data.py, monthly diesel CSV, baseline metrics, forecast scores, policy grid and exported HTML.

## Reproduction performed

`python -m pytest -q` in extracted archive: 9 passed. In the same environment used `load_data()`, `scenarios(s)` (default seed 42, 3,000 × 36), `simulate`, `metrics`, `search` and `forecast`. Recomputed eight unique policy rows and compared numeric fields with saved baseline CSV: max absolute difference 7.11e-15. Recomputed 90-row grid: max absolute numerical difference 1.42e-14; 64 nondominated rows. Forecast: 183 evaluation origins; sample 243 monthly observations from June 2006 to August 2026. These are reproductions of a common implementation, not independent oracle verification or confirmation of input accuracy. Browser, dependency lock, provenance and licensing not qualified. No current forward curve or actual joint BOB/USD series acquired.

| Policy | Any shortfall % | p95 peak upward monthly change % | Mean absolute monthly change % |
|---|---:|---:|---:|
| Instant oracle | 0 | 62.63 | 6.71 |
| Lagged pass-through | 52.37 | 62.60 | 6.53 |
| 3-month average | 67.60 | 25.51 | 4.14 |
| Fixed cap | 67.23 | 5.93 | 2.67 |
| Adaptive | 60.70 | 87.10 | 4.06 |
| Anchor adaptive | 64.67 | 89.19 | 4.07 |
| Stress guard | 9.07 | 107.16 | 4.07 |
| VAT holiday | 52.37 | 62.95 | 7.16 |

Grid's lowest sample shortfall frequency is 3.6667% (risk_guard, cap 0.60, capital 4 Bs billion, levy 0.50), with p95 peak 87.3861%. No grid candidate meets the illustrative 1% shortfall target even in this conditional sample. No result is a calibrated forecast. Same scenario set used for ranking and evaluation. Default volume seven million L/day, constant 30-day months, illustrative FX drift 5%, volatility 15%, correlation 0.30, no hedge. Existing results show why early optimization cannot be interpreted as national policy feasibility.

## Findings and disposition

| ID | Finding (source) | Consequence | Severity for research release | Proposed slice |
|---|---|---|---|---|
| A01 | engine.py `POLICIES` repeats risk_guard; app dictionary collapses duplicates | eight unique policies but nine registry entries, redundant execution; potential silent overwrite | medium | S00 |
| A02 | `simulate` validates only subset of config; negative levy of −100 accepted in probe | invalid costs/parameter domains may silently yield output | high | S00/S02 |
| A03 | v0.1 monthly data transcribed manually, no point-in-time vintages; constant FX in historical replay | cannot claim exact legal or actual historical national replay | high | S01 |
| A04 | single net-of-VAT monthly balance; negative means unfunded obligation but no distinct cash/payables or settlement | cannot demonstrate actual cash/FX liquidity or fiscal position | critical | S03 |
| A05 | 30-day months and seven million L/day constant, no stock or physical import split | miss seasonality, supply and actual hedge exposure | high | S04 |
| A06 | prior-month decision approximates notice but no explicit daily calendar; oracle intentionally uses realized same month | implementable vs ideal benchmark must remain separate | high | S05 |
| A07 | adaptive and stress guard `p=max(p,floor)` can exceed any ordinary cap, no bounded emergency rule; reserve overshoot not automatically refunded | extreme catch-up increases and overcollection | critical | S06 |
| A08 | history-only anchor seeded from start, no dated futures; no-change baseline competitive | no forward-curve proof or calibrated persistence | medium | S07 |
| A09 | joint paths are historical diesel log return blocks + synthetic FX innovations, no FX availability, same tuning/evaluation paths | risk estimates conditional; extremes may be model artifacts; no holdout | high | S08/S11 |
| A10 | simplified monthly option payoff on eligible national volume, premium netted same month, no margin/basis/collateral | not a realizable hedge or proof of risk transfer | high | S09 |
| A11 | tax_gap is gross model tax difference, token fixed independent budget and no usage/eligibility | not actual net tax expenditure or welfare incidence | high | S10 |
| A12 | local HTTP app renders results, static report bundled; no public security or comprehensive browser test in supplied archive | not production-ready | high | S13 |
| A13 | no independent economic/tax/legal or model qualification; pytest only 9 tests | reproduction not external validation | high | S14 |

Reuse recommendation (pending human review): preserve old engine as legacy comparator fixture; extract tested unit conversion and basic pure arithmetic after review. Build a new typed event/ledger interface rather than extend the overloaded monthly `simulate` state with hidden complexity. Migrate scenario/forecast and UI concepts, not blindly copy accounting. Keep outputs available for regression, explicitly version expected differences. No file was edited in the original archive. No source changes made during this audit.
