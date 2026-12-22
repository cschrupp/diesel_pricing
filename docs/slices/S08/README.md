# S08 — Joint scenarios and risk experiment

Status: **candidate, awaiting owner review** (authorized 2026-12-22, "ok, merge done, proceed with the next step", after
S07 was merged). Contract in [R2 SLICES.md §S08](../../design/R2/SLICES.md), R2 §7.3 and §9.1a, and the
[R2-A1 amendment](../../design/R2-A1/AMENDMENT_EN.md); evaluations E44–E49 and CHV-05 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Story: a risk analyst puts every pricing rule through the same outside shocks and sees how often and how badly each one
fails, how precise that figure is, and how much it depends on the model. **A share here is conditional on its model. It is
not a probability for Bolivia.** No arm is ranked or recommended.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_risk.py tests/qualification/test_s08_risk.py    # about 1 minute, reduced plan
uv run python -m bdpl risk run                       # full plan, about 5 minutes on 4 cores -> experiments/runs/s08/<run_id>/
uv run python -m bdpl risk path BASE 1234 --arm ADAPTIVE           # one path, month by month
uv run python -m bdpl risk path BASE 1234 --arm ADAPTIVE --exact   # the same, settled by the S03, S04 and S06 engines
uv run python -m bdpl risk challenge                 # reviewer: make a secret challenge seed and its commitment
uv run python experiments/s08/make_inputs.py         # regenerate the plan (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` run already recorded. Exit `0` means the experiment is
well formed. It does not mean that a policy works.

## What it builds

No S01–S07 file changes except the command line and the status record, so earlier evidence runs keep their IDs. NumPy
moves from the development group to the package's own dependencies, at the version already locked.

| Piece | Where | Notes |
|---|---|---|
| Models and plan | `scenarios/contracts.py`, `experiments/s08/risk.json` | 15 conditions, 8 arms, 10 stress tapes, sample sizes and tolerances. |
| Samplers | `scenarios/sampler.py` | Diesel: moving blocks of 3, 6 and 12 months, random blocks, mean reversion, t(4) with jumps. Exchange rate: fixed, the v0.1 model, or four regimes with jumps, USD quotas and freezes. Logistics cost: AR(1). Drawn jointly; nothing truncated or redrawn. |
| Seeds and custody | `scenarios/seeds.py`, `risk/custody.py` | Separate streams per purpose, channel and batch. The challenge seed stays locked: the plan can hold only its SHA-256. |
| Known-distribution tests | `scenarios/fixtures.py` | 22 comparisons with exact values. |
| Fast simulator | `risk/kernel.py` | The S06 decision rules, fund, importer cash, cargoes and stock, day by day for thousands of paths at once. Refuses features it does not implement. |
| Exact replay | `risk/exact.py` | Selected paths through the unmodified S03, S04 and S06 engines, compared day by day. |
| Metrics | `risk/metrics.py` | Path-level shares with exact binomial intervals, VaR and CVaR with bootstrap intervals, paired differences. |
| Run record | `risk/runner.py`, `risk/reports.py`, `bdpl risk` | `report.json`, `RISK.md`, `conditions.csv`, `drilldown.csv`, `seed_manifest.json`, `SHA256SUMS`. |

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E44 | Reproducible IDs; same shocks whatever the order | **PASS**: identical paths and results with the arms reversed; any path is rebuilt from its number | `test_e44_*` |
| E45 | Known marginal and joint fixtures within a tolerance fixed beforehand; valid positive prices | **PASS**: 22 of 22 within 4.5 standard errors, the furthest at 1.7. A sampler with its correlation removed fails | `test_e45_*` |
| E46 | Jumps, tail dependence, USD quota; no omitted exchange-rate risk; extremes kept | **PASS**: diesel, premium, freight and import cost all carry the exchange rate; quotas and freezes reach the cargoes; extreme paths are counted | `test_e46_*` |
| E47 | Path denominator, quantiles, binomial interval and CVaR verified independently | **PASS**: exact fractions for the intervals, the minimization formula for CVaR | `test_e47_*` |
| E48 | Tuning that reaches the reviewer's seed or tape is rejected or invalidated | **PASS** as a mechanism, in 11 rehearsed attempts. **No real challenge seed exists yet**: a reviewer has to make it | `test_e48_*` |
| E49 | Vary block length, model, regime and demand; conditional estimates only | **PASS** (research): 15 conditions, spread reported for every arm | `test_e49_*` |
| CHV-05 | Long horizons and persistent shifts: depletion and recovery on common paths; stress apart from probability | **PASS**: 120-month results, and two ten-year stress tapes without a probability | `test_chv05_*` |

Independent checks: `tests/qualification/s08_oracle.py` imports nothing from `bdpl`. It recomputes the intervals, the CVaR,
the seed recipe and a plain fixed-cap fund. The accepted engines settle 152 path-and-arm runs of up to 37 months; months
38 to 121 rest on the same simulator code, without an exact replay.

## Assumptions to know before reading a number

- **Observed:** only the 242 monthly diesel returns (S01 proxy, 2006–2026). **Assumed:** everything about the exchange rate,
  USD quotas, freezes, logistics cost, demand and how they move together.
- Paths start at 0.99 USD/L, near the top of the observed range (0.21 to 1.13), and resampled returns compound. In `BASE`,
  16% of paths pass twice the observed maximum within three years. `MEAN_REVERTING` is the opposite view. The data cannot
  settle which is right, and the results differ a lot.
- History's upward trend is removed, except in `TREND_KEPT`.
- Costs change on the first of the month and are known that day. The price for a month is decided about a week before it, so
  every rule, including full pass-through, prices a cost that is one month old.
- Every fund starts with BOB 1.5 billion, except the launch arm (zero). The levies, bands and corridor are S06 candidates.
- The importer has BOB 700M and no credit. Unpaid claims therefore turn into missing cargoes, and never heal by themselves.
  This makes shortages worse than they would be with bank finance.
- Demand is a published plan with no reaction to price. All fuel is imported.
- A missed payment means unpaid claims above BOB 10M.

## Questions for the reviewer (statistician)

1. Is resampling from a start near the historical maximum acceptable for 36 months, or should mean reversion be the base?
2. Are the regime frequencies, quotas and jumps wide enough? They are invented; a central-bank series could anchor some.
3. Will you hold the challenge seed? `bdpl risk challenge` prints a secret and its commitment, and stores nothing.
4. Shortages shared by every arm come from missing USD and from importer finance. Should importer credit be modelled in S09?
