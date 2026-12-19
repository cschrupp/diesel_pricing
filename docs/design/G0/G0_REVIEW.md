# G0 design acceptance record — R2 + R2-A1

```
Review: APPROVE WITH EXPLICIT RESIDUALS
Design digest:
  R2 base commit 942d50ee52ce701cf1093b7d6644924541cba845
  R2 SHA256SUMS (sha256) 9ed40e8626360e84e0438b6927e47b2364c839f0cb7b87f9d00ccf247a661a89
    (`sha256sum -c SHA256SUMS` in docs/design/R2: all OK, 2026-12-19)
  R2-A1 at main c6fca2c:
    AMENDMENT_EN.md        64148a3aefc6b5be42ffba6f67d9570a0b189716ff8feee3b824b87e9fb9032a
    ENMIENDA_ES.md         79791e5e065a35086350e442491847cf34695fa15505e603ba88b8d2bba533ed
    EVALUATION_MATRIX.csv  fca55175f3f9601a636ccb1d1995598dcc6329183ac4cc498d2d6667f8e92940
    README.md              4a79b5df53163a3e97e8df63f45dc83609091ed04fed7c9f523a43423b3f8feb
    REFERENCES_ADDENDUM.md 731f58c032d02debdcb51297168364071b2c0ba93748bf6621ed7288607364f3
    SLICE_BACKLOG.csv      49238da3c644722e41f47217b4d75b0de484cdd2b90fc96f24b05fa8e76ed2f1
Reviewed files: docs/design/R2/* and docs/design/R2-A1/* (16 slices, 100 evaluations, 40 references)
Reviewer and date: Carlos (project owner, approver), 2026-12-19 05:53 UTC
```

## Decisions

All decisions below adopt the recommended design default from
`docs/design/R2/DECISION_REGISTER.md`, as amended by R2-A1. Decisions marked
"before S0x" are accepted as the starting position; their open sub-questions
are dispositioned at that slice.

| ID | Disposition | Recorded decision |
|---|---|---|
| D01 | ACCEPTED | Full research demo, no operational policy; exact/proxy gating on every price claim. |
| D02 | ACCEPTED (starting position; regulator questions at S02) | PPI + actual/mixed cost, reference FX separate from executable FX; no unverified cost entitlement. |
| D03 | ACCEPTED | Daily BOB/USD ledger, accrual/payable and cleared cash, finite external funding, separate energy token. |
| D04 | ACCEPTED (candidate for S05/S06) | Monthly ordinary price, 7-day notice; bounded transparent emergency rule with explicit infeasibility; no unconditional guarantee. |
| D05 | ACCEPTED (research only) | Research sweep approved. Candidate <1% conditional shortfall over 36 months, 3% ordinary cap and emergency limits are test values, not policy targets. Q4 policy limits remain open. |
| D06 | ACCEPTED | Frozen point-in-time dataset, explicit gaps, independent held-out scenarios; labeled synthetic data where real data is unavailable, with no exact national claim. |
| D07 | ACCEPTED | Comparators P00–P12 plus P06-CHV (R2-A1) with orthogonal tax/procurement/hedge/social toggles. Exact current rule only with legal evidence; governor variant reported/normalized, not endorsed. |
| D13 | ACCEPTED | G0 authorizes S00 only. Discover the actual Beads skill before mapping slices; real Beads backlog creation requires separate owner approval after private Beads qualification. No created issue IDs, no automatic pushes/merges. |
| D14 | ACCEPTED | 206–324 reviewed hours for the full design (R2-A1). Prioritize S00–S06; reduce conditional scope (S12 first) if needed. |
| D15 | ACCEPTED (scope only) | S08-GEO mandatory. Severity sets, exposure, risk limits and claim levels remain OPEN until S08-GEO calibration and Q4. |

D08–D12 remain OPEN and are dispositioned before their slices (S13, S12, S06/S09, S10, S13/S14).

## R2-A1 dispositions

- Chávez benchmark (P06-CHV) eligible as a P06 configuration and reported targets only.
- Retain the 17.4 vs 17.5 USD million wide-band discrepancy pending unrounded inputs.
- Exact replay blocked without original dated observations; proxy replay must be labeled.
- External transfers and borrowing are not self-financing; credit terms, legal feasibility and FX availability remain unverified.

## Findings

None blocking.

## Residual limitations accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent design reviewer; G0 reviewed by the owner as approver. | Carlos | Before G1 qualification | All gate claims; an independent reviewer is still required for slice qualification and G5. |
| Exact legal baseline (ANH/MHE effective-dated rule set) incomplete. | Carlos | S01 | P01 exact replay; any "current rule" claim. |
| Market data rights (Argus/CME) not secured. | Carlos | S01 | Exact price replay; proxy only until resolved. |
| Private Beads persistence (HA-DEQ) not accepted. | Carlos | Before real backlog creation | Task tracking; S00 proceeds without real Beads issue IDs. |

## Authorized next action

S00 — Reproducible baseline and experiment custody (E01–E03), only after the
owner separately says to start it. S00 acceptance still requires its own
review and human acceptance record.

## Explicitly excluded actions

- Any slice other than S00; any scientific implementation beyond S00.
- Creating or initializing the real Beads workspace or backlog.
- Merges, releases or publication without separate owner authorization.
- Representing any candidate threshold or comparator result as public-policy advice.
- Editing R1, R2 or R2-A1 payloads (successors only).
