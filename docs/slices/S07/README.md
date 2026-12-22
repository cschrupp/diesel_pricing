# S07 — Point-in-time forecasts and anchors

Status: **accepted with explicit residuals** (authorized 2026-12-22, "done, lets move forward"; PR #17 merged by the owner
2026-12-22; see [ACCEPTANCE.md](ACCEPTANCE.md)).
Contract in [R2 SLICES.md §S07](../../design/R2/SLICES.md), R2 §6.1 and §7.2, and the
[R2-A1 amendment](../../design/R2-A1/AMENDMENT_EN.md); evaluations E38–E43 and CHV-04 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); hypothesis H04.

Story: a researcher tests price expectations without using future information, and asks whether a long-run anchor makes
the S06 controllers better. The answer may be no. No forecast here is an official price or a recommendation.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_forecasts.py tests/qualification/test_s07_forecast.py
uv run python -m bdpl forecast scores         # backtest and verdicts only, about 2 s, nothing written
uv run python -m bdpl forecast curve          # forward-curve adapter cases
uv run python -m bdpl forecast run            # full plan, under 1 minute on 4 cores -> experiments/runs/s07/<run_id>/
uv run python experiments/s07/make_inputs.py  # regenerate plan, tapes and curves (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` run already recorded. Exit `0` means the evidence is
well formed. It does not mean that a model has skill or that an anchor helps: read the verdicts.

## What it builds

Code is in `src/bdpl/forecasts/`. No S01–S06 file changes, so their evidence runs keep their IDs.

| Piece | Where | Notes |
|---|---|---|
| Plan and criteria | `contracts.py`, `experiments/s07/forecast.json` | Models, horizons, settings and pass rules were committed before the first run (commit "before the first run"). |
| Point-in-time reader | `vintage.py` | Each origin reads the series through the S01 `as_of` view at its own cutoff. Release dates are **assumed** (10th of the next month). A gap is an error, never filled. |
| Models | `models.py` | Baselines: no change, 12-month mean, seasonal naive, log AR(1). Challengers: AR(1) on monthly changes, and no change with a volatility-scaled spread. Each gives a centre and a distribution from its own past errors. |
| Scores | `scoring.py`, `backtest.py` | MAE, RMSE, MASE, CRPS, pinball, coverage, width, PIT and Brier at 1, 2, 3, 6, 12 and 24 months, by volatility regime, with a paired test robust to overlapping errors. |
| Anchor | `anchors.py` | `A = w_h H + w_f F + w_m M`: trailing median, forward term, model level. A missing term triggers the declared fallback, which is recorded; weights are never redistributed. |
| Forward adapter | `curves.py` | Exact contract months, a declared basis and a fresh settlement, or `UNAVAILABLE`. The weakest input decides the label; only observed quotes may be called measured. |
| Corridor bands | `bands.py` | CHV-04: tail means, quantiles, weighted quantiles and a volatility band, each from months known at the origin. |
| Ablation | `ablation.py` | The accepted S06 controller, unmodified, with and without an anchor. The anchor shifts only the published reference; the funding test and the settlement keep the real cost. |
| Run record | `runner.py`, `reports.py`, `bdpl forecast` | `report.json`, `FORECASTS.md` with the model card, `forecasts.csv` (every forecast issued), `anchors.csv`, `bands.csv`, `ablation.csv`, `SHA256SUMS`. |

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E38 | 243 months, 183 origins, baseline scoring reproducible | **PASS**: v0.1 MAE and RMSE reproduced to six decimals for its three models | `test_e38_*` |
| E39 | Future values and revisions leave earlier forecasts unchanged | **PASS**: later months tripled and an early month revised late; forecasts, bands, anchors and controller prices up to that date are identical | `test_e39_*` |
| E40 | CRPS, pinball, coverage, MAE and RMSE agree with an independent oracle | **PASS**: hand cases for each score; all 6,336 forecasts recomputed with NumPy (CRPS by brute force, plus centre, quantiles, coverage, MAE and RMSE) | `test_e40_*`, `test_*_by_hand` |
| E41 | Only available quotes; no curve, no measured claim | **PASS**: one complete synthetic case and five refusals. Measured curve `NOT_HELD`; the forward arm is `BLOCKED` on observed prices | `test_e41_*`, `test_forward_*` |
| E42 | Calibration by regime and horizon; a challenger need not win | **PASS** (research): both challengers `NOT_RETAINED`; no change stays in use | `test_e42_*` |
| E43 | Same tapes with and without anchor; benefit or rejection | **PASS** (research): every history, model and forecast variant **REJECTED** on both controllers | `test_e43_*` |
| CHV-04 | Bands from rolling origins only; as-of and later-period report | **PASS**: five estimators as of each origin, forward-anchored band `BLOCKED`, full-sample band marked `DESCRIPTIVE_ONLY` | `test_e39_chv04_*` |

Independent oracle: `tests/qualification/s07_oracle.py` imports nothing from `bdpl`. For the fixed-cap controller it also
replays every price and the fund's exact need in all 37 runs. The adaptive controller has no second implementation; it
rests on the S06 identity checks and on the test that an arm without an anchor equals S06 exactly.

## Assumptions to know before reading a number

- **Not out-of-sample evidence.** The series is today's revised data with assumed release dates. Only archived first
  releases (ALFRED) would allow that claim.
- The price is a monthly average for the US Gulf Coast, a proxy for the Argus benchmark.
- With a cutoff a week before the month, the newest full month is two months older than the month being priced. That is
  why the decision horizon is two months. Daily quotes would shorten it; the tracked data are monthly.
- The "observed" windows run real USD prices through a fixed exchange rate (12.00) and fixed local costs. They are
  scenarios, not past Bolivian prices.
- Pass rules (4 of 5 windows, 10% extra funding, t of −1.645, 70–90% coverage) are candidate thresholds.

## Questions for the reviewer (econometrician)

1. **Log AR(1)**: it was listed as a baseline, so the rule never tested it as a challenger. It beats no change at every
   horizon and would have passed. Should it be tested on data after August 2026, with the rule fixed again beforehand?
2. Is a 35% anchor weight (from v0.1) the right one to test, or should weights be chosen inside each origin?
3. Are overlapping 12 and 24-month errors enough for those intervals? There are about seven separate 24-month periods.
4. Nominal or real anchor? No price index is archived, so only nominal was tested.
