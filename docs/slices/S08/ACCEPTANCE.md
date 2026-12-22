# S08 human acceptance record

```
Slice: S08 — Joint scenarios and risk experiment
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S08 authorized 2026-12-22 20:41 UTC ("ok, merge done, proceed with the next step");
             PR #19 merged by the owner 2026-12-22 21:31 UTC ("done")
Candidate: main @ 5ca2e8c (PR #19 merged; head 4bc6e74)
Evidence: EVIDENCE.md; run 607308893d6bc770 (offline, CI-checked by s08.yml)
Evaluations: E44 PASS, E45 PASS, E46 PASS, E47 PASS, E48 PASS (mechanism only: no real challenge seed exists),
             E49 PASS (research), CHV-05 PASS (assumed exchange rate, quotas and costs)
Beads: S08 issue closed after this record under the standing OK
```

Accepting S08 accepts the machinery and its conditional results. No share in it is a probability for Bolivia, and no rule
came near the 1% candidate limit.

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| **The assumed exchange rate is too calm.** Found after the run: public USDT/BOB offers (Aug 2024 to Dec 2026) moved about 6.6% a month; the median 28-month `BASE` path moves about 1.0%, `FX_SEVERE` 2.2%, `FX_V01` 4.3%. The owner asked for observed history on 2026-12-22. Follow-up run: [observed exchange rate](fx_history/README.md). | Carlos | Review of the follow-up, before any use of the S08 shares | Every S08 share |
| Quotas, logistics, demand and dependence are invented; only diesel returns are observed. | Carlos | Before G3 qualification | Every S08 share |
| No real challenge seed. A reviewer, not the author, must create it with `bdpl risk challenge`. | Carlos | Before S11 selects anything | Any selection claim |
| No independent reviewer (statistician); evidence is author-produced and owner-accepted. | Carlos | Before G3 qualification | G3 gate claim for S08 |
| Exact replays cover up to 37 months; ten-year results rest on the same simulator without an exact replay beyond that. | Carlos | Before G3 qualification | 120-month results |
| No joint inflation, block seasonality, supplier or route outage, random demand, mid-month shock or importer credit. | Carlos | S08-GEO, S09 and later slices | Completeness of the stresses |
| Monthly US Gulf Coast proxy only; Argus benchmark not held. Carried from S01. | Carlos | Before any exact claim | Price levels |
| The 1% limit and the S06 controller parameters are candidates. | Carlos | Before any policy recommendation | Ranking of arms |

## Next permitted action

None authorized by this record. Work after S08 follows the owner's separate instructions and is recorded in its own place.
