# S02 human acceptance record

```
Slice: S02 — Auditable economic price
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner), 2026-12-19 16:57 UTC
Candidate: main @ 4e5f194 (PR #7 merged 2026-12-19 16:55 UTC; head 90250ee)
Evidence: EVIDENCE.md; run b1564d6649806ecc (offline, CI-checked by s02.yml)
Evaluations: E09 PASS, E10 PASS, E11 PASS, E12 PASS, E13 PASS (synthetic),
             E14 BLOCKED as designed (no authoritative rounding or verified tax rule)
Beads: bdpl-d2p (closed after this record, owner OK 2026-12-19 16:57 UTC)
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (petroleum procurement specialist + tax/accounting reviewer); evidence is author-produced and owner-accepted. | Carlos | Before G1 qualification | G1 gate claim for S02 |
| E14 blocked: DS 5716 not archived, so no rounding rule is `AUTHORITATIVE` and no tax rule `VERIFIED`; every price is `SCENARIO` at best. | Carlos | Before S05 exact replay | Any exact pump-price or "current rule" claim |
| IEHD amount and its position in the IVA base unknown; every gross price excludes IEHD. | Carlos | Before S03 settlement | Gross price, tax bridge, fiscal figures |
| D02 open: compensated cost basis (parity, actual bounded by benchmark, or mix), segment and domestic allocation. | Carlos | Before S03 | Settlement claims and fund cash flows |
| Coverage of the reported "import costs" aggregates (0.36 / 0.08) assumed from the DS 5716 formula. | Carlos | Before S10 procurement comparison | Government vs governor line-by-line differences |
| Reference FX 11.75 is `REPORTED_CLAIM`; BCB series and reuse terms not acquired (S01 residual). | Carlos | Before S03 | Every USD-converted line |
| Benchmark only as EIA Gulf Coast `PROXY` (Argus Colonial 62 absent); weighted actual cost shown on synthetic lots only. | Carlos | Before S05 / S10 | Parity level, parity-vs-actual gap |

## Next permitted action

None authorized by this record. S03 (fund settlement and dual-currency journal) needs the owner's
separate go-ahead.
