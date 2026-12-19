# S00 — component migration recommendation (v0.1 → BDPL)

**Decision (owner, 2026-12-19 12:12 UTC): rewrite behind typed contracts, with v0.1 frozen
as the comparator.** The per-component table below is the recommended application of that
strategy (SLICES.md S00 "human selects migration strategy"). Nothing here changes v0.1; the archive stays frozen as the legacy comparator.

| v0.1 component | Recommendation | Reason / target slice |
|---|---|---|
| Archive as a whole | **Keep frozen** as regression fixture via `bdpl reproduce` | Every successor result that replaces a v0.1 number must cite this run and state its expected difference |
| `diesel_monthly.csv`, `make_data.py` | **Reuse as a labelled proxy fixture only** | Manually transcribed FRED/EIA proxy, no vintages (A03). S01 replaces it with point-in-time sourced data; keep as `proxy` |
| `engine.cost` (import-parity arithmetic), `GAL` | **Reuse after review** as a reference oracle in tests | Pure, tested (16.41 Bs/L calibration). S02 re-implements with typed units and exact/proxy labels |
| `engine.Config` | **Rewrite** | Partial validation, negative levy/premium accepted (A02). S02 typed Pydantic contracts |
| `engine.simulate` | **Rewrite**; keep v0.1 as comparator | Single netted monthly balance (A04), 30-day months (A05), cap override by solvency floor (A07). S03 ledger, S04 supply, S05 calendar, S06 controllers |
| `engine.POLICIES` | **Replaced** by `bdpl.baseline.registry` | Duplicate `risk_guard` (A01); successor rejects duplicates (E02) |
| `engine.scenarios` | **Migrate the concept**, re-implement | Block bootstrap is useful but uncalibrated, synthetic FX, same paths for tuning/evaluation (A09). S08 |
| `engine.forecast` | **Migrate the baselines** (no-change, mean-12, log AR(1)) | No-change is competitive; needs point-in-time vintages and rolling origins (A08). S07 |
| `engine.search` / Pareto | **Migrate the concept** | Same scenarios rank and evaluate; no holdout. S11 |
| `engine.metrics` | **Migrate names as legacy columns**; redefine | Metrics depend on netted balance; S08/S11 define qualified metrics |
| `app.py`, `demo_report.html` | **Do not migrate code**; reuse layout ideas | Local HTTP server, not security-reviewed (A12). S13 decides the UI stack (D08) |
| `test_engine.py` | **Keep running** inside `bdpl reproduce` | Legacy behaviour checks; successors add their own tests |

Recommended strategy: **rewrite behind typed contracts, with v0.1 frozen as the comparator**
(the R2 audit's reuse recommendation). Alternative: port `engine.py` and refactor in place,
which is faster at first but carries A02/A04/A07 into the new code.
