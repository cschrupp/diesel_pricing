# S00 evidence — author run

Observed 2026-12-19 by the implementing agent. This is author evidence, not independent review.

Run record: [evidence/d9d891300b6a7eb8/](evidence/d9d891300b6a7eb8/) (`report.json`, `manifest.json`, `SHA256SUMS`).

| Item | Value |
|---|---|
| Status | **PASS**, 13/13 checks |
| Input digest | `d9d891300b6a7eb83711838cffca0adf51ef5ae7e0e1bebc07d165203c6ceb3d` |
| Archive | `Bolivia_Diesel_Lab_v0.1.zip`, sha256 `da183314821793a08504306b7097fcf8795e5eff2e9fa581bcc180ce2cb109fd`, 11 members (matches R2 BASELINE_AUDIT) |
| Environment | CPython 3.14.10, Linux x86_64, numpy 2.5.5, pandas 3.1.2, pydantic 2.14.4, pytest 9.2.0 (uv.lock) |
| Legacy tests | 9 passed, 0 failed |
| Policies | 9 registry entries in v0.1 `POLICIES`, 8 unique; duplicate `risk_guard` (A01) rejected by successor registry |
| Grid | 90 rows, 64 nondominated (matches audit) |
| Forecast | 183 evaluation origins; 243 observations 2006-06 to 2026-08 |
| Diff | max abs diff 0.0 in all three CSVs (8×12, 90×13, 3×2 numeric values); reproduced CSVs are byte-identical to the archive copies |
| Inputs unchanged | extracted tree identical before/after |
| Test suite | `uv run pytest`: 44 passed (unit + qualification), including a non-vacuity check that seed 43 FAILs the diff |

## Limitations

- Same implementation re-run against its own outputs; no independent oracle, input accuracy or
  provenance check (A03, S01).
- Bit-identity holds in this environment; other NumPy/pandas builds may differ within tolerance.
- The browser dashboard and `demo_report.html` are not reproduced (needs plotly; out of S00 scope, A12).
- Hosted CI `s00.yml` passed on 55d5d16: [push run 50454249510](https://github.com/cschrupp/diesel_pricing/actions/runs/50454249510) and [PR run 50454273356](https://github.com/cschrupp/diesel_pricing/actions/runs/50454273356) (ubuntu-24.04, uv 0.13.13, locked).

## Characterization of legacy defects (for successor slices, not fixed in v0.1)

Observed directly against the extracted v0.1 engine:

- A02: `simulate` accepts `levy=-100` (fixed_cap prices fall 0.60 Bs/L per month) and a
  negative supplier premium (cost −44.3 Bs/L) without error → S02 domain validation.
- A07: `risk_guard` with inputs `[[2, 2, 0.5]]` raises price by 24.43 Bs/L in one month,
  far beyond the 0.60 cap, because the solvency floor overrides the cap → S06 bounded emergency rule.
