# S09 human acceptance record

```
Slice: S09 — Hedge and reserve risk
Decision: ACCEPTED WITH EXPLICIT RESIDUALS
Accepted by: Carlos (project owner): standing OK 2026-12-19 17:21 UTC for the acceptance record and the
             Beads close after merge; S09 authorized 2026-12-22 23:56 UTC ("yes, proceed with the next step");
             PR #24 merged by the owner 2026-12-23 01:22 UTC
Candidate: main @ 2dec248 (PR #24 merged; head c4824ba)
Evidence: EVIDENCE.md; run 1bf8ed72cc07a90c (offline, CI-checked by s09.yml)
Evaluations: E50 to E53 PASS, E54 PASS for the method (hypothetical quotes), CHV-06 PASS, CHV-07 PASS,
             GEO-08 and GEO-09 PASS for the hedge parts
Beads: S09 issue closed after this record under the standing OK
```

Accepting S09 accepts the machinery and its conditional results. No trade is authorized, no hedge price is a quote, and no hedge is recommended.

## Residuals accepted

| Residual | Owner | Expiry | Affected claims |
|---|---|---|---|
| Option and forward prices are hypothetical. No market quote, forward curve or option chain is held, and market access is unknown. | Carlos | Before any claim about a real hedge | Every hedge result |
| Margins, fees, recovery after a seller's failure and credit terms are assumed round numbers. | Carlos | Before G3 qualification | Futures, collars, seller's failure, credit line |
| Prices and margin calls are monthly. A faster or larger call inside a month is not seen. | Carlos | Before any use of futures or collar results | Share of unmet margin calls |
| Bolivia's Argus reference is not held. US Gulf spot diesel stands in for it when measuring the gap with New York. | Carlos | Before G3 qualification | Basis results |
| The pricing rules do not see the dollar account. A rule designed with it could do better or worse. | Carlos | S11 | Benefit of every use of the money |
| The rule for keeping a hedge does not weigh missed payments against litres not served. Its form was settled after a trial run. | Carlos | S11 | The 52 rejections |
| Futures on a quarter of the imports under pass-through are a lead only. They need a new test fixed beforehand. | Carlos | Before any selection of that hedge | That result |
| Atlas cases use one start date, and payouts in cases that lose cargoes do not feed back into the fund. | Carlos | Before S11 compares those cases | GEO-08 table |
| Swaps and fixed-price physical contracts are not built. | Carlos | Before a claim that hedging was fully explored | Scope of "no hedge passes" |
| No independent reviewer (derivatives or treasury specialist). | Carlos | Before G3 qualification | G3 gate claim for S09 |

## Next permitted action

None authorized by this record. S11 needs its own go-ahead from the owner.
