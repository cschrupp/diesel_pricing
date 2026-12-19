# S02 evidence

| Run | How produced | Contents |
|---|---|---|
| [`b1564d6649806ecc`](evidence/b1564d6649806ecc/WORKSHEET.md) | `uv run python -m bdpl price --store /tmp/empty worksheet --out docs/slices/S02/evidence` on 2026-12-19, offline, tracked S01 fixture only | 6 sheets, 1 comparison (government vs governor low/high), 1 compound shock (E13), 1 weighted-mix book, 1 parity-versus-actual pair |

The run ID is a digest of the plan, every input file, the `bdpl.pricing` source, the cited legal
instruments and the S01 observations actually used (raw digest and row). The same inputs give the
same ID; CI (`.github/workflows/s02.yml`) recomputes it and checks the committed `SHA256SUMS`.
`test_committed_evidence_matches_current_run` also compares the committed `report.json` with a fresh
run, field by field.

## Headline figures (BOB/L, research arithmetic only)

| Sheet | Net | Gross unrounded | Rounded | Claim |
|---|---:|---:|---:|---|
| Government breakdown 30 Nov 2026 (reported) | 16.4100 | 18.8620689655 | 18.86 (assumed) | SCENARIO (inputs REPORTED) |
| Governor, margins 0.40 (reported) | 15.3000 | 17.5862068966 | 17.59 (assumed) | SCENARIO (inputs REPORTED) |
| Governor, margins 0.90 (reported) | 15.8000 | 18.1609195402 | 18.16 (assumed) | SCENARIO (inputs REPORTED) |
| Government with premium and freight USD 100/m3 | 15.1800 | 17.4482758621 | 17.45 (assumed) | SCENARIO |
| Import-parity proxy, EIA Gulf Coast Aug 2026 | 16.5717 | 19.0479574216 | 19.05 (assumed) | SCENARIO (benchmark PROXY) |
| Synthetic parity (shock base) | 13.8600 | 15.9310344828 | 15.93 (assumed) | SYNTHETIC |

None of these is an official price, an audited cost or an attainable saving. Every gross figure
excludes IEHD (unavailable) and uses an assumed 13 % inclusive IVA convention.
