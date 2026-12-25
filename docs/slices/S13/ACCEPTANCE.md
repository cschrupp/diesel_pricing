# S13 human acceptance record

```
Slice: S13 — Stakeholder experience and evidence export (dashboard in Spanish)
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S13 started by the owner 2026-12-24 03:00 UTC;
             UI review 2026-12-24 04:03 UTC (too cryptic for the public; rebuilt) and 04:29 UTC
             ("much better now", ready for independent review);
             PR #31 merged by the owner 2026-12-25 05:34 UTC, after the corrections below
Candidate: main @ d1895cf (PR #31 merged; head d73ecc6)
Evidence: README.md; the page reads recorded runs and checks their SHA-256 sums (CI-checked by s13.yml)
Evaluations: E71 PASS, E72 PASS, E73 PASS on automated checks and the owner's review, E74 PASS, E75 PASS
Beads: S13 issue closed after this record under the standing OK
```

After the owner's second review, and before the merge, the page was corrected with the [study of today's rule](../../studies/todays-rule/README.md):
missing diesel became a range, today's rule became the comparison, and the price in force was dated. The merge is the owner's only recorded answer to those corrections.

Accepting S13 accepts the page and its downloads. No rule is adopted or recommended: the owner keeps the six-month average and the cap of BOB 1 a month side by side.

## Change after acceptance

On 2026-12-25 at 05:35 UTC the owner approved switching the page to the [fund held in dollars](../../studies/dollar-fund/README.md), before the independent review.
The switch is in PR #34, with this record. It is accepted when the owner merges that PR. The residuals below that name figures were restated for it.

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| Nobody new to the project has tried the page. R2 asks for a policy user and a UI/QA reviewer who are not the author. | Carlos | Before the page is shown to the public | "Understandable to anybody" |
| Not checked with a screen reader. Keyboard, phone width and dark mode are tested automatically. | Carlos | Before the page is shown to the public | Accessibility |
| How much diesel would be missing is not known: 0.5%, 5% or 28% in ordinary years with the fund in dollars, by the dollars assumed. The supply test of the older studies uses one assumption. | Carlos | Before any published figure | Shares of missing diesel, "passes" |
| The breakdown and the simulations start from 30 November 2026 (BOB 18.86). The price in force and the price history are typed in from the press and do not update themselves. | Carlos | Before the page is shown to the public | Prices called current |
| With the fund in dollars only two rules were run, without the supply test. The other 12 are with the fund in bolivianos, and the page says so. | Carlos | Before a proposal is written | "Comparar", other rules |
| The 15 crises had been seen before the fund in dollars was designed. | Carlos | Before G4 qualification | Crises passed in dollars |
| Decree 5792 (18 December 2026) is not modelled. | Carlos | Before a proposal is written | Today's rule |
| "Otros estudios" comes from earlier simulators with other assumptions. | Carlos | Before those figures are quoted | Hedges, purchases, support |
| A running scenario cannot be cancelled, and the read-only copy does not calculate. | Carlos | If the page is hosted | Scenarios |
| Whether and where to host the page (D12) is not decided. | Carlos | Before the page is shown to the public | Access |
| The page's author is also the author of the studies. | Carlos | Before G4 qualification | G4 gate claim for S13 |

## Next permitted action

None authorized by this record. S12 and S14 need their own go-ahead from the owner.
