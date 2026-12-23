# S09 — Hedging fuel prices and holding dollars

Status: **accepted with residuals**, see [ACCEPTANCE.md](ACCEPTANCE.md) (authorized 2026-12-22, "yes, proceed with the next step"). Contract in
[R2 SLICES.md §S09](../../design/R2/SLICES.md) and R2 §8.1; evaluations E50 to E54, CHV-06, CHV-07 and the hedge parts of
GEO-08 and GEO-09.

Story: a risk manager has one sum of money, USD 128M (about BOB 1.5 billion, the size of the S08 fund seed). Does it protect
better as a hedge against dearer diesel, as dollars put aside, as bolivianos in the fund, or as working capital for the importer?

**No market quote is held. Every option and forward price is hypothetical. Nothing here authorizes a trade.**

## Run it

```sh
uv sync --locked
uv run pytest tests/qualification/test_s09_hedge.py                          # about 40 seconds, reduced plan
uv run python -m bdpl hedge run                                              # full plan, about 6 minutes on 4 cores
uv run python -m bdpl hedge tape experiments/s09/tapes/e50_call.json --full  # one hand tape, with its journal
uv run python -m bdpl hedge path DIESEL_FALL --arm CAP_060 --programme FUTURES_6M   # one path, month by month
uv run python experiments/s09/make_inputs.py                                 # regenerate the plan and tapes (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` run already recorded.

## What it builds

No S01 to S08-GEO file changes except the command line and the status record, so earlier evidence runs keep their IDs.

| Piece | Where | Notes |
|---|---|---|
| Hedge account | `hedge/account.py` | Dollars apart from the fund. Double entry, exact decimals: premium first, payout later, margin, collateral, forced closing, seller's failure, credit line. Cash is never negative; what cannot be paid stays in view. |
| Instruments | `hedge/contracts.py` | Futures, bought calls and collars, in whole contracts of 42,000 gallons. Never more than the documented imports of the month. Calls are never sold. |
| Hypothetical quotes | `hedge/quotes.py` | Average payoff over separate price paths, plus a seller's margin of 20%. A fair-price version is run beside it. |
| Basis | `hedge/quotes.py`, `experiments/s09/data/` | Hedges settle on New York diesel, the lab's local price is US Gulf. The observed ratio of each month travels with that month. |
| Comparison | `hedge/kernel.py`, `hedge/experiment.py` | The S08 simulator with the dollar account beside it. With no extra money it equals the accepted S08 simulator bit for bit. |
| Exact replay | `hedge/exact.py` | Chosen hedged paths settled again by the exact account and the unmodified S03, S04 and S06 engines. |

**How dollars leave the account.** They are sold for bolivianos in two cases: the fund cannot pay a claim due today, or the
importer has bolivianos but the day's dollars are used up. Money held as collateral or kept back for a margin call is out of
reach. The pricing rules never see the account or its future transfers.

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E50 | Payoffs match contract units and strikes; the sold leg's debt is captured | **PASS**, by hand and by an independent oracle on every day of 13 tapes | `test_e50_*`, `test_every_hand_tape_*` |
| E51 | Premium up front, delayed settlement | **PASS** | `test_e51_*` |
| E52 | Margin calls, collateral, no double use | **PASS** | `test_e52_*` |
| E53 | Import volume falls; basis diverges | **PASS**: cover refused above documented imports, overhedging flagged, basis loss shown | `test_e53_*`, `test_basis_*` |
| E54 | Hedge, no hedge and dollar reserve at equal money; hypothetical quotes labelled | **PASS** as a method. Research: the numbers rest on hypothetical quotes | `test_e54_*`, `test_the_retention_rule_*` |
| CHV-06 | Same totals, different payment order | **PASS**: the opening cash needed goes from 0 to USD 399,999 | `test_chv06_*` |
| CHV-07 | Treasury, levy and credit kept apart; credit may be refused | **PASS**: credit is debt with interest; a refused line gives nothing | `test_chv07_*` |
| GEO-08 | Basis failure, late payout, volume mismatch | **PASS** on six atlas cases and one war where half the rise reaches New York. Cases that lose cargoes are audited, not fed back | `test_geo08_*` |
| GEO-09 | Bolivianos on hand, no dollars, collateral due | **PASS**: the shortfall in dollars is shown and nothing is converted | `test_geo09_*` |

## Assumptions to know before reading a number

- **The quotes are made here.** They stand for a volatility of about 35% at a fair price and 42% with the seller's margin. A real
  quote may differ a lot. Discounting is ignored.
- **The price model has some momentum**, as the monthly averages it is drawn from do (correlation of one month's change with the
  next: 0.28). Futures therefore gain a little on average: USD 7M to 15M in the base condition. If prices return to their
  long-run average instead, while the seller keeps quoting as before, the same futures lose USD 86M to 107M on average.
- **The money works by itself.** The pricing rules do not know about the dollar account, so they do not lower prices because of it.
  A rule built around the account could do better or worse.
- **Margins, fees, recovery and credit terms are round numbers.** No exchange, dealer or lender was asked.
- Prices and margin calls move month by month. Within a month a real margin call can come faster and be larger.
- The importer has no bank credit (S08). Working capital stands in for it.
- Bolivia's reference is an Argus assessment (US Gulf Coast). It is not held, so the gap between it and New York is approximated by US Gulf spot.
- Dollars set aside at the start come out of the central bank's reserves in the crisis runs, except in the `ABROAD` rows.
- Swaps and fixed-price physical contracts are not built.

## Questions for the reviewer (derivatives or treasury specialist)

1. What would a dealer charge today for six-month calls on 7 million litres a day, half covered, and who would sell to Bolivia?
2. Are 10% margin and a 20% reserve against price falls sensible for ULSD futures?
3. Would a state buyer be asked for collateral on bought calls, or for a guarantee on collars?
4. Is the rule for keeping a hedge too strict? It rejects one that is slightly but clearly worse in a single condition.
