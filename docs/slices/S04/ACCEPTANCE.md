# S04 human acceptance record

```
Slice: S04 — Physical and FX supply constraint
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S04 authorized 2026-12-19 17:53 UTC ("proceed"); PR #11 merged by
             the owner 2026-12-19 18:11 UTC
Candidate: main @ f7698f4 (PR #11 merged; head bb7f76e)
Evidence: EVIDENCE.md; run bad171df1bf49bb4 (offline, CI-checked by s04.yml)
Evaluations: E22 PASS, E23 PASS, E24 PASS, E25 PASS, E26 PASS (all synthetic fixtures; national
             USD-quota book SCENARIO)
Beads: S04 issue closed after this record under the standing OK
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (petroleum logistics + financial risk); evidence is author-produced and owner-accepted. | Carlos | Before G2 qualification | G2 gate claim for S04 |
| National aggregate only: one tank farm, one storage capacity, synthetic routes. | Carlos | Data gate before any regional claim | Any regional or terminal-level supply figure |
| S04 keeps its own importer book; the S03 settlement journal still expenses purchases. Joining inventory and sales to S03 claims is S05 work. | Carlos | S05 | Consolidated cash, NAV, claims on actual sales |
| Importer cash per litre, executable FX, daily USD quota, domestic output and cost are tape inputs (synthetic or `ASSUMPTION`); no BCB, ANH or YPFB series acquired. S03 residual "reference FX 11.75 `REPORTED_CLAIM`" not resolved. | Carlos | Before S05 replay / S08 calibration | Every FX gap, stockout timing and cash figure |
| Payment terms simplified: `PREPAY` ships only when fully paid, `ON_ARRIVAL` invoiced on arrival; sales are cash on the day; no demurrage cost, partial rejection, transit loss or replacement cargo. | Carlos | Before S09/S10 | Cash ladder timing, supplier risk |
| Demand exogenous (no price elasticity); rationing (pro rata or eligible first) is a declared rule. | Carlos | Before S06 policy comparison | Unserved litres by segment |
| Stockout cause attribution overlaps (a day counts under every cause of every late lot); not additive. | Carlos | Informational | Cause tables |
| Finding (scenario, assumed inputs): at 7 M L/day with USD capped at 6 M/day, 20.5% of demand is unserved over 10 days while importer BOB cash stays above BOB 300 M. Illustrative only. | Carlos | Informational | National USD-quota book |

## Next permitted action

None authorized by this record. S05 (decision calendar and baseline comparators) needs the owner's
separate go-ahead.
