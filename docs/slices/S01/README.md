# S01 — Data and legal evidence catalogue

Status: **accepted by the owner with explicit residuals on 2026-12-19** ([record](ACCEPTANCE.md)). Contract in
[R2 SLICES.md §S01](../../design/R2/SLICES.md) as amended by
[R2-A1](../../design/R2-A1/AMENDMENT_EN.md); evaluations E04–E08 and CHV-01 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Stop rule honoured: sources that are incomplete stay proxy-only. Nothing in this slice
invents a quote, a date or a legal text.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_data_*.py tests/qualification/test_s01_catalogue.py
uv run python -m bdpl data report                 # writes experiments/runs/s01/<run_id>/ (git-ignored)
uv run python -m bdpl data asof --series V01_EIA_GULF_ULSD_M_TRANSCRIBED \
    --at 2026-12-04T00:00:00Z --allow-retrospective
uv run python -m bdpl data export                 # licence-gated CSV on stdout
uv run python -m bdpl data acquire MDFUELUSGULF   # needs network access to fred.stlouisfed.org
```

Exit codes: `0` ok, `1` blocked (retrospective as-of without opt-in, strict export of a
restricted value), `2` invalid input, `3` custody error (digest mismatch, overwrite, bad catalogue).

## What it builds

| Piece | Where | Notes |
|---|---|---|
| Typed contracts | `src/bdpl/data/contracts.py` | Source, Series, RawManifest, Observation, LegalInstrument, ReplayTarget. Evidence class (`OBSERVATION`, `REPORTED_CLAIM`, `PROXY`, `ASSUMPTION`, `SYNTHETIC`) and access class travel with every value. UTC-only timestamps, exact `Decimal` values. |
| Source and legal registry | `data/catalogue/catalogue.json` | 8 sources, 5 series, 9 instruments (DS 5716, 5741, 5729, 5740, 5764; RM 177-2026; RAN 0048, 0050; ANH notice 30 Nov), 2 replay targets. Dates are null unless verified from the instrument. |
| Immutable raw store | `src/bdpl/data/store.py` | Content-addressed, write-once, read-only, re-verified on read. Local and git-ignored. |
| Ingestion and acquisition | `bdpl data ingest`, `bdpl data acquire` | Validates before recording; an invalid file never enters the store. FRED acquisition (table page stored as served, CSV extracted with `derived_from`) is the only network code and fails closed on a wrong series, units or truncated page. |
| Validation (E05) | `src/bdpl/data/normalize.py` | Rejects unknown/mismatched units, missing or malformed dates, off-calendar monthly dates, duplicate periods, non-numeric or non-finite values; reports every problem. Empty/NA values are kept as `MISSING`, never filled. Exact gallon→litre factor 3.785411784. |
| As-of query (E06) | `src/bdpl/data/asof.py` | Latest vintage released at or before the decision time; revisions kept. Series without real release times are `RETROSPECTIVE` and refuse an as-of answer unless the caller opts in and labels the result. |
| Licence gate (E07) | `src/bdpl/data/export.py` | Only `PUBLIC_REDISTRIBUTABLE` values (or an explicit recorded permission) are written; others are `REDACTED_RESTRICTED`, or the export fails in strict mode. `UNKNOWN` counts as restricted. |
| Reconciliation and quality (E04) | `src/bdpl/data/quality.py` | Lists every difference between a transcription and a machine snapshot, period by period; never edits either. Tolerance = half the last printed digit (0.0005 USD/gal). Calendar gaps, missing values, revisions per series. |
| Legal completeness (E08, CHV-01) | `src/bdpl/data/legal.py` | An exact label needs every instrument archived with a verified effective date and every series to be an archived `OBSERVATION`. Otherwise the target is `BLOCKED` and results must carry the proxy label (`ANH_PROXY`, `CHV_PROXY`). |
| Report run | `bdpl data report` | `report.json`, `SUMMARY.md`, `SHA256SUMS` under a digest-named directory (catalogue, snapshot digests, `bdpl.data` source, version). Never overwritten. |
| Fixture | `data/fixtures/v01_diesel_monthly_proxy.csv` | Owner-approved labelled proxy (see `data/fixtures/README.md`). |

## Acceptance mapping

| Eval | Requirement | Result in evidence run | Tests |
|---|---|---|---|
| E04 | Machine EIA snapshot vs transcription; each difference reconciled, original unchanged | **MATCH**: 243/243 months identical to FRED MDFUELUSGULF acquired 2026-12-19 (run `425940cecebf33dc`). Offline run reports BLOCKED, as it should. | `test_data_quality.py`, `test_s01_catalogue.py::test_e04_*` |
| E05 | Invalid units, missing dates, duplicates, NaN rejected or flagged | PASS (243 rows, 0 missing, 0 gaps in fixture) | `test_data_normalize.py`, `test_cli_ingest_rejects_invalid_before_recording` |
| E06 | As-of excludes future release, preserves revisions | PASS on synthetic vintages; the real fixture is RETROSPECTIVE only | `test_data_asof.py`, `test_cli_offline_paths` |
| E07 | No restricted raw value in export | PASS | `test_data_export.py`, `test_cli_export_has_no_restricted_values` |
| E08 | Missing RAN 0050 or Argus → exact replay unavailable, proxy label | PASS: P01 `BLOCKED`, label `ANH_PROXY` | `test_data_legal.py`, `test_e08_chv01_exact_replay_blocked` |
| CHV-01 | Acquire dated quotes and weights, else mark exact replay blocked | Quotes not supplied: P06-CHV `BLOCKED`, label `CHV_PROXY` | same |

See [ACCEPTANCE.md](ACCEPTANCE.md), [EVIDENCE.md](EVIDENCE.md) and [CHECKPOINT.md](CHECKPOINT.md).
