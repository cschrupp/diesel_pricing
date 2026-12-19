# S00 — Baseline custody and reproducibility

Status: **accepted by the owner with explicit residuals on 2026-12-19** ([record](ACCEPTANCE.md)).
Authorized by G0 ([record](../../design/G0/G0_REVIEW.md)); contract in
[R2 SLICES.md §S00](../../design/R2/SLICES.md) and evaluations E01–E03 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Non-goal: S00 does not qualify v0.1 for policy use. It proves the frozen archive
can be verified, unpacked and re-run against its own saved outputs.

## Run it

```sh
uv sync --locked          # Python 3.14.10; dev + legacy (numpy, pandas) groups by default
uv run pytest             # unit + S00 qualification tests
uv run python -m bdpl reproduce            # writes experiments/runs/<run_id>/ (git-ignored)
```

Exit codes: `0` PASS, `1` a check failed, `3` custody error (missing/invalid manifest,
digest mismatch, run already recorded).

## What it does

1. Loads `legacy/v0.1/MANIFEST.json` (missing or malformed → custody error) and verifies the
   archive SHA-256 `da183314…09fd`, size and all 11 member digests.
2. Extracts into a fresh temporary directory, files read-only; unsafe member paths rejected.
3. Runs the 9 legacy tests (`python -I -B -m pytest`) and the v0.1 default export
   (3,000 paths × 36 months, seed 42) in separate isolated processes. The runner mirrors
   `app.py --export` without importing plotly.
4. Confirms the extracted tree is byte-identical after both runs.
5. Diffs reproduced `baseline_metrics.csv`, `policy_grid.csv`, `forecast_scores.csv`
   against the archive's saved copies, matched by row key, not row order.
6. Writes an immutable run record named by the input digest: `manifest.json`
   (inputs, spec, environment), `report.json` (checks and diffs), `reproduced/`, `SHA256SUMS`.
   Files are created exclusively and set read-only; an existing run is never overwritten.

The run digest covers the archive manifest, the experiment spec (including tolerance and
expected counts), the runner source and the BDPL version. Changing any input byte or
config value yields a different run ID. The environment fingerprint is recorded in
`manifest.json` but is not part of the digest, so write runs from different machines to
separate `--out` roots and compare their `report.json` files.

## Regression tolerance (E01)

`math.isclose(expected, observed, rel_tol=1e-9, abs_tol=1e-9)` per numeric value in native
units (percent, Bs bn, Bs/L, USD/L); non-numeric fields (labels, `pareto`) must match exactly.
Rationale: the 4 Dec audit observed ≤1.42e-14 differences, and this environment reproduces
bit-identical CSVs. 1e-9 is far above floating-point reduction noise across NumPy builds and
far below any reported precision, so a real model change cannot hide inside it. A tolerance
change is a spec change and produces a new run ID.

## Acceptance mapping

| Eval | Requirement | Check IDs in `report.json` |
|---|---|---|
| E01 | 9 legacy tests; 8 unique policies; 90 grid rows; 183 forecast origins; metrics within tolerance | `E01.tests`, `E01.policies`, `E01.grid`, `E01.pareto`, `E01.forecast`, `E01.observations`, `E01.diff.*`, `E01.inputs_unchanged` |
| E02 | Duplicate policy ID rejected; no silent collapse | `E02.legacy_duplicates`, `E02.successor_rejects`, `E02.successor_ids`; `tests/unit/test_registry.py` |
| E03 | One changed byte/config → different digest; old run immutable; missing manifest rejected | `tests/unit/test_custody.py`, `tests/unit/test_compare.py::test_input_digest_*`, `tests/qualification/test_s00_reproduce.py::test_e03_*` |

See [ACCEPTANCE.md](ACCEPTANCE.md), [EVIDENCE.md](EVIDENCE.md), [MIGRATION.md](MIGRATION.md) and [CHECKPOINT.md](CHECKPOINT.md).
