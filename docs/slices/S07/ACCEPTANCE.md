# S07 human acceptance record

```
Slice: S07 — Point-in-time forecasts and anchors
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S07 authorized 2026-12-22 12:59 UTC ("done, lets move forward");
             PR #17 merged by the owner 2026-12-22 20:41 UTC ("ok, merge done, proceed with the next step")
Candidate: main @ cf53920 (PR #17 merged; head b940c54)
Evidence: EVIDENCE.md; run c84668ae7a1998b2 (offline, CI-checked by s07.yml)
Evaluations: E38 PASS, E39 PASS, E40 PASS, E41 PASS (no measured curve held), E42 PASS (research: both
             challengers NOT_RETAINED), E43 PASS (research: every anchor REJECTED), CHV-04 PASS
             (retrospective proxy prices and synthetic fixtures)
Beads: S07 issue closed after this record under the standing OK
```

Accepting S07 accepts its negative results: `NO_CHANGE` stays in use and no anchor is retained, so P07 and H04 have no
supporting evidence yet.

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (econometrician); evidence is author-produced and owner-accepted. | Carlos | Before G3 qualification | G3 gate claim for S07 |
| Retrospective series with assumed release dates; no archived first releases (ALFRED). Carried from S01. | Carlos | Before any out-of-sample claim | Every forecast score |
| Monthly US Gulf Coast proxy only; Argus benchmark not held, daily quotes not tracked. | Carlos | Before any exact claim | Forecast level and the two-month decision horizon |
| No measured forward curve; forward anchor and forward-anchored band `BLOCKED` on observed prices. | Carlos | When a curve is licensed or acquired | Any forward-anchor claim |
| Log AR(1) would have passed the retention rule but was entered only as a baseline. It is a lead, not a selection. | Carlos | New test with the rule fixed beforehand | Choice of forecast in use |
| No forecast of the exchange rate, freight, premium or volume; ETS, VAR, regime, GARCH and outside-predictor models not built. | Carlos | Before G3 qualification | Landed-cost and joint-risk forecasts |
| Pass thresholds and the 35% anchor weight are candidates. Nominal anchors only; no price index archived. | Carlos | Before any policy recommendation | Anchor and retention verdicts |
| Observed windows use a fixed exchange rate and fixed local costs; supply is not run through S04; corridor and phased launch not tested with an anchor. | Carlos | Before G3 qualification | Fund need and anchor comparison |
| "Late origins" were visible to the author: not a pristine holdout. | Carlos | S08 | CHV-04 later-period results |
| The adaptive controller's prices have no second full implementation. | Carlos | Before G2 qualification | Numerical assurance of those arms |

## Next permitted action

None authorized by this record. S08 follows the owner's separate instruction and is recorded in its own slice.
