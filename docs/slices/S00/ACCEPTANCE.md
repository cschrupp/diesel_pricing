# S00 human acceptance record

```
Slice: S00 — Baseline custody and reproducibility
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner), 2026-12-19 12:17 UTC
Candidate: main @ 48c009d (PR #3 merged 2026-12-19 12:14 UTC)
Evidence: EVIDENCE.md; run d9d891300b6a7eb8 PASS 13/13; hosted CI s00.yml green
Evaluations: E01 PASS, E02 PASS, E03 PASS (author evidence)
Migration strategy: rewrite behind typed contracts; v0.1 frozen as comparator (MIGRATION.md)
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer; evidence is author-produced and owner-accepted (as in G0). | Carlos | Before G1 qualification | G1 gate claim for S00 |
| Reproduction checks v0.1 against its own outputs only; no input accuracy or provenance (A03). | Carlos | S01 | Any use of v0.1 numbers |
| Bit-identity shown on one environment; other builds rely on the 1e-9 tolerance. | Carlos | G1 | Cross-platform reproducibility |
| `diesel_monthly.csv` stays inside the archive only (owner decision 2026-12-19); S01 decides fixtures from sourced data. | Carlos | S01 | Fixture availability outside `bdpl reproduce` |

## Next permitted action

None authorized by this record. S01 (data and legal evidence catalogue) needs the owner's
separate go-ahead; the real Beads backlog still needs separate approval.
