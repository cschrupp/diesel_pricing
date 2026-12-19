# S03 human acceptance record

```
Slice: S03 — Fund settlement and dual-currency journal
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; PR #9 merged by the owner 2026-12-19 17:39 UTC
Candidate: main @ 4db4745 (PR #9 merged; head 2fe4560)
Evidence: EVIDENCE.md; run 7638a68fd783537c (offline, CI-checked by s03.yml)
Evaluations: E15 PASS, E16 PASS, E17 PASS, E18 PASS, E19 PASS, E20 PASS, E21 PASS (all synthetic fixtures;
             reported-price book SCENARIO)
Beads: bdpl-9vg (closed after this record under the standing OK)
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (accountant + treasury risk expert); evidence is author-produced and owner-accepted. | Carlos | Before G1 qualification | G1 gate claim for S03 |
| D02 open: compensated cost basis C is whatever a tape names (S02 net or explicit). | Carlos | Before S05 replay | Every claim J and fund cash flow |
| Claim trigger (sale vs delivery vs import), settlement lag and clearing priority are assumptions (oldest due first, partial payments allowed). | Carlos | Before S05 | Arrears timing, days outstanding |
| Cent allocation unverified: books keep exact decimals; only facility interest is rounded to centavos. | Carlos | Before S05 exact replay | Any exact settlement figure |
| VAT period, refund rules and IEHD unverified; IEHD excluded (S02 residual); tax rule `ASSUMED`. | Carlos | Before S10 fiscal comparison | Fiscal bridge, treasury cash |
| Reference FX 11.75 `REPORTED_CLAIM` (S02 residual); all marks in fixtures synthetic or reported. | Carlos | Before S04 | NAV and USD valuations |
| No inventory or physical supply (S04); purchases expensed. No real NAV (no price index acquired). | Carlos | S04 / before S08 | NAV, cost recovery, real terminal capital |
| Consolidation boundary: fund, importers, treasury booked; YPFB/refinery, FX provider and lenders outside. | Carlos | Before S10 | Consolidated fiscal position |
| Finding: at posted Bs 18.86 vs reported net 16.41, J = −0.0018 BOB/L (two-decimal rounding), ≈ 88,200 BOB/week at 7 M L/day. Illustrative volume. | Carlos | Informational | Fund drift at the calibrated price |

## Next permitted action

None authorized by this record. S04 (physical and FX supply constraint) needs the owner's separate go-ahead.
