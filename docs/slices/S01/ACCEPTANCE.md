# S01 human acceptance record

```
Slice: S01 — Data and legal evidence catalogue
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner), 2026-12-19 15:52 UTC
Candidate: main @ 6ad344c (PR #5 merged 2026-12-19 15:52 UTC; head 745ea7b)
Evidence: EVIDENCE.md; runs a06987ede87a92bc (offline, CI-checked) and 425940cecebf33dc (with FRED)
Evaluations: E04 MATCH, E05 PASS, E06 PASS (synthetic vintages), E07 PASS,
             E08 BLOCKED as designed (ANH_PROXY), CHV-01 BLOCKED as allowed (CHV_PROXY)
Fixture decision: v0.1 diesel CSV tracked as labelled PROXY fixture (owner, 2026-12-19)
Beads: tracked as bdpl-qxl (in progress until this record), residuals bdpl-kf1 … bdpl-1d0
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (data engineer + regulatory specialist); evidence is author-produced and owner-accepted. | Carlos | Before G1 qualification | G1 gate claim for S01 |
| No legal instrument text archived: DS 5716, DS 5741, RM 177-2026 referenced only; DS 5729, 5740, 5764, RAN 0048, RAN 0050 reported only. No effective date asserted. | Carlos | Before S05 exact replay | Any `ANH_EXACT` or "current rule" claim; P01 stays `ANH_PROXY` |
| Argus Colonial 62 licence and quotes absent. | Carlos | Before S02/S05 exact claims | Exact benchmark; EIA Gulf Coast series remain PROXY |
| BCB exchange-rate reuse terms not reviewed; official FX series not acquired. | Carlos | S02 | FX inputs and their export |
| Chávez R40 quotes, selection and weights not supplied. | Carlos | S06 | P06-CHV stays `CHV_PROXY` |
| All acquired series are RETROSPECTIVE (latest vintage only); no ALFRED vintages archived. E06 proven on synthetic vintages only. | Carlos | S07 | Any out-of-sample forecast claim |
| FRED snapshots kept in the local raw store only (digests recorded); FRED monthly stops at Aug 2026. | Carlos | S02 | Reproducing run 425940cecebf33dc elsewhere |

## Next permitted action

None authorized by this record. S02 (price reference and normalized cost comparison) needs the
owner's separate go-ahead.
