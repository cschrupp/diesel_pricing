# S05 human acceptance record

```
Slice: S05 — Decision calendar and baseline comparators
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S05 authorized 2026-12-19 18:11 UTC ("proceed with S05"); PR #13
             merged by the owner 2026-12-19 18:59 UTC
Candidate: main @ 0bb534a (PR #13 merged; head e71bd3b)
Evidence: EVIDENCE.md; run e38b67e6aec44111 (offline, CI-checked by s05.yml)
Evaluations: E27 PASS, E28 PASS, E29 PASS, E30 PASS (proxy only; exact replay BLOCKED_LEGAL), E31 PASS
             (all synthetic fixtures)
Beads: S05 issue closed after this record under the standing OK
```

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| No independent reviewer (regulatory specialist + temporal-integrity engineer); evidence is author-produced and owner-accepted. | Carlos | Before G2 qualification | G2 gate claim for S05 |
| No exact ANH replay: `P01_ANH_REPLAY` stays `BLOCKED` in S01 (RAN 0048/0050, DS 5729/5740/5764 not archived; Argus quotes, BCB FX and ANH worksheets missing). P01 is `ANH_PROXY`; trigger basis, threshold inclusion, timing and FX averaging are `ASSUMED` versions. | Carlos | Before any exact claim about an announced price | Every P01 result |
| All quotes synthetic; holiday calendar is an `ASSUMPTION` list (no annual decree, no regional days, US benchmark holidays ignored). | Carlos | Before S07/S08 calibration | Every price path, cutoff roll and gap figure |
| Non-benchmark cost lines are the reported 30 Nov 2026 BOB/L figures held fixed (premium and freight do not move with FX or time); tax and rounding stay the S02 `ASSUMED` rule. | Carlos | Before S10 / exact replay | Price levels and oracle gaps |
| Decisions are not settled through S03 or driven into S04; the daily price schedule is the hand-off. The S04 residual "join supply and settlement" moves with it. | Carlos | S06 | Fund cash, claims, supply consequences of any policy |
| Rule-change audit compares a recorded report with a re-run (`retroactive_changes`); no append-only decision store across runs. | Carlos | Before S13 export | Tamper evidence across runs |
| D04 parameters (7-day cutoff, preceding roll, 12:00 cutoff / 18:00 publication, stale limits) are candidate values; emergency rules and caps out of scope. | Carlos | S06 | Notice and predictability metrics |
| Finding (synthetic): in a +25% shock the daily-trigger ANH proxy moved the price three times in six days with one day's notice each; monthly rules gave 7–8 days' notice and under-recovered cost on average. Illustrative only, no ranking. | Carlos | Informational | Comparator table |

## Next permitted action

None authorized by this record. S06 (capped, adaptive, corridor and launch controllers) needs the owner's
separate go-ahead.
