# S06 human acceptance record

```
Slice: S06 — Rule-based stabilization and phased launch (capped, adaptive, corridor and launch controllers)
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S06 authorized 2026-12-22 05:40 UTC ("lets continue"); PR #15
             merged by the owner 2026-12-22 07:03 UTC
Candidate: main @ b49bfcd (PR #15 merged; head ff29893)
Evidence: EVIDENCE.md; run 12284bebadfccfcc (offline, CI-checked by s06.yml)
Evaluations: E32 PASS, E33 PASS, E34 PASS, E35 PASS, E36 PASS, E37 PASS, CHV-03 PASS,
             CHV-02 PASS (proxy only; exact replay BLOCKED) (all synthetic fixtures)
Beads: S06 issue closed after this record under the standing OK
```

This record closes the S05 residual "decisions are not settled through S03 or driven into S04".

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (control engineer + fiscal economist); evidence is author-produced and owner-accepted. | Carlos | Before G2 qualification | G2 gate claim for S06 |
| All shock paths are synthetic, without probabilities; the longest is 37 months, so 5–10 year drift is not tested. | Carlos | S08 | Every fund, arrears and stockout figure |
| Parameters are candidates, not decisions: D04 emergency band (+10%, at most 2 in a row and 3 in 12 months, ceiling at cost plus levy), weakest adaptive band 1.50, levies, D10 seed and recipient of the wind-down surplus. | Carlos | D04 and D10 decisions, before any policy recommendation | Every controller comparison |
| Demand has no price elasticity (carried from S04); all arms share the same demand. | Carlos | Before G2 qualification | Volumes, fund totals and stockouts |
| Fund in BOB only: no USD reserve, hedge or credit line. The corridor is defined in USD but settles in BOB. | Carlos | S09 | Fund adequacy and corridor cost |
| Supply is a national aggregate with one importer, 100% prepaid imports and assumed cash, lead time and buffer. | Carlos | Before S08 calibration | Stockout days and lost cargoes |
| VAT is accrued but not declared or paid within the runs; the levy inside the VAT base is an assumption. | Carlos | Before S10 / exact replay | Fund cash and price levels |
| Chávez replay is `CHV_PROXY`: the article's quotes were never supplied, so its totals are not reproduced. | Carlos | Before any exact claim about the article | CHV-02 results |
| Emergencies keep the monthly calendar and notice (no mid-month emergency); launch phases do not look ahead to a known loss. | Carlos | Before G2 qualification | Emergency and launch behaviour |
| Prices with a levy, the adaptive and launch prices, and the supply coupling lack a second full implementation; identity checks and unit tests cover them. | Carlos | Before G2 qualification | Numerical assurance of those arms |

## Next permitted action

None authorized by this record. S07 needs the owner's separate go-ahead.
