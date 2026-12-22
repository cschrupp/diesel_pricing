# S07 checkpoint

Updated 2026-12-22. Owner authorized S07 on 2026-12-22 ("done, lets move forward", after the S06 close-out asked for the
S07 go-ahead). The standing OK covers the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.forecasts`: plan contracts, point-in-time reader, six models, proper scores, rolling-origin backtest with a fixed
  retention rule, anchor terms, forward-curve adapter, corridor bands (CHV-04), anchor ablation on the unmodified S06
  controllers, model card, `bdpl forecast scores|curve|run`.
- 52 S07 tests (`tests/unit/test_forecasts.py`, `tests/qualification/test_s07_forecast.py`) with an independent oracle
  (`tests/qualification/s07_oracle.py`, no `bdpl` import); workflow `s07.yml`.
- Inputs in `experiments/s07/` (plan, 7 tapes, 2 synthetic curves, deterministic `make_inputs.py`). Evidence run
  `c84668ae7a1998b2`.
- `ProjectStatus.authorized_slices` now `S00` to `S07`.

Accepted with explicit residuals after the owner merged PR #17 (2026-12-22 20:41 UTC); see ACCEPTANCE.md.

## Result to carry into S08
- Forecast in use: `NO_CHANGE`. No anchor is retained, so P07 has no supporting evidence yet (H04 not supported on this data).
- Log AR(1) would have passed the rule, but was not entered as a challenger. It is a lead for a new test, not a selection.

## Open (needs a person)
- Independent reviewer: econometrician (before G3). Questions in README.md.
- A measured forward curve (CME or a licensed vendor) and archived first releases (ALFRED); neither is held.

## Known limits (accepted residuals, see ACCEPTANCE.md)
- Retrospective data with assumed release dates: no out-of-sample claim (S01 residual, still open).
- Monthly proxy only. No forecast of the exchange rate, freight, premium or volume; R2 §7.2 lists them as separate targets.
- Not built: ETS, VAR, regime switching, GARCH, models with outside predictors, joint energy or variogram scores, and nested
  tuning (nothing is tuned). No predictor series is archived.
- Nominal anchors only; no price index is archived.
- "Late origins" in CHV-04 were visible to the author: not a pristine holdout. The locked holdout is S08.
- Anchors were tested on the fixed-cap and adaptive controllers, not on the corridor or the phased launch. Supply was not
  run through S04 in these comparisons; demand is served in full by assumption.
- The S05 residual on the holiday calendar stays open: the 2011–2029 list uses the same assumed rules.

## Next slice
Not authorized by S07. S08 follows the owner's separate instruction.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl forecast run --dry-run` → expect run ID `c84668ae7a1998b2` while
`experiments/s07/`, the S01 catalogue, the tracked price file and the code listed in `runner.code_digests` are unchanged. A
change to S02–S06 code moves this ID too and needs a new S07 evidence run.
