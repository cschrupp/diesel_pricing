# S09 evidence

| Run | How produced | Contents |
|---|---|---|
| [`1bf8ed72cc07a90c`](evidence/1bf8ed72cc07a90c/HEDGE.md) | `uv run python -m bdpl hedge run --out docs/slices/S09/evidence` on 2026-12-23, offline, tracked inputs only | 19 uses of the same money × 4 pricing rules × 10,000 paths × 36 months in the base condition; the main ones again in 7 other conditions and 5 crises; 135 hedged runs settled again by the exact engines; 13 hand tapes |
| [`3a1ae104ae79a422`](failed_runs/3a1ae104ae79a422/HEDGE.md) | The first full run, same plan. **It failed one of its own checks** and is kept | Same |

The run ID is a digest of the plan, the inputs and the code. CI (`.github/workflows/s09.yml`) runs the full plan again and
compares the report field by field.

**Why the first run failed.** The check "a bought call never creates a debt" failed on one use of the money. A rounding margin in
the simulator let one path in 10,000 buy a contract it was less than one cent short of. The purchase now stops at the cash there
is, and a test covers it. The plan and the rules did not change, and neither did any decision.

**What was seen before the plan was fixed.** Trial runs on 2,500 paths, with the main results of sections 1 to 3 and 5. The form of
the rule for keeping a hedge was settled after the first of them. Futures on a quarter of the imports looked best in that trial
under pass-through but were planned for the base condition only; they were added to the other conditions so that the rule could
decide on them. A wrong futures payout in the crisis table was found and corrected. Then the plan was committed (`1db7c3a`).

## Headline results

These are shares of simulated paths under stated assumptions. **They are not probabilities for Bolivia, and the prices of the
hedges are hypothetical.**

**No hedge passes the rule fixed beforehand: 52 of 52 are rejected.** The rule keeps a hedge only if it does better than the same
money in the fund, with the importer and in dollars, and worse in nothing, in every condition tested.

**Share of paths where the fund misses a payment**, base condition:

| Use of USD 128M | Pass-through | Cap 0.60 | Adaptive | Launch from an empty fund |
|---|---:|---:|---:|---:|
| No extra money | 50.8% | 68.3% | 58.1% | 85.4% |
| Bolivianos in the fund | 27.5% | 58.0% | 52.3% | 63.8% |
| Bolivianos with the importer | 50.8% | 68.3% | 58.1% | 85.4% |
| **Dollars put aside** | **26.9%** | **57.7%** | **44.2%** | **52.8%** |
| Six-month calls on half the imports | 37.5% | 65.8% | 51.7% | 70.8% |
| The same calls at a fair price | 28.5% | 64.0% | 47.7% | 63.3% |
| Collars | 44.8% | 66.8% | 55.3% | 83.2% |
| Futures on half | 37.4% | 67.4% | 54.7% | 82.1% |
| Futures on a quarter | 19.3% | 65.1% | 47.2% | 63.4% |

**Mean share of litres not served**, base condition:

| Use of USD 128M | Pass-through | Cap 0.60 | Adaptive | Launch from an empty fund |
|---|---:|---:|---:|---:|
| No extra money | 2.6% | 22.1% | 10.0% | 9.0% |
| Bolivianos in the fund | 2.1% | 18.4% | 9.4% | 8.5% |
| Bolivianos with the importer | 1.9% | 18.3% | 7.6% | 6.3% |
| Dollars put aside | 2.1% | 18.3% | 8.2% | 7.3% |
| Six-month calls on half the imports | 1.9% | 17.3% | 6.4% | 5.6% |
| Futures on a quarter | 1.9% | 16.9% | 6.2% | 5.1% |

What this says:

- **Dollars simply put aside are the steadiest use for keeping the fund paid.** No call or collar is clearly better at that,
  under any pricing rule and in any of the eight conditions.
- **Hedges do better on fuel served** under the rules that limit price rises. They pay when diesel is dear, which is when cargoes go
  unpaid. So the choice depends on which failure matters more. The rule does not weigh one against the other, and rejects both ways.
- **The seller's margin decides much of it.** With the 20% margin, calls cost USD 47M more than they pay back on average under
  pass-through, more than a third of the money. At a fair price they cost 8M.
- **Futures and collars can take the cash away.** With half the imports covered, a margin call goes unmet in 54% of paths for
  futures and in 28% for collars under pass-through. The trade is then closed at a loss.
- **A lead, not a result:** futures on a quarter of the imports, under pass-through, beat the three alternatives in the base
  condition. They are rejected because they do worse when prices return to their average (missed payments 10.0% against 5.8% for
  dollars), and slightly worse than the importer's working capital on litres in two more conditions.
- **No use of this money comes near the 1% limit under discussion (D05).** The best figure in the base condition is 19.3%.

**Crises** (given the event; war is diesel +30%, premium +25% and freight +50% for six months):

| Pass-through, missed payments / litres not served | War | War, half the rise reaches New York | Dollar shortage | Both |
|---|---:|---:|---:|---:|
| No extra money | 66% / 17.4% | 66% / 17.4% | 70% / 20.7% | 92% / 43.0% |
| Dollars put aside | 28% / 18.6% | 28% / 18.6% | 32% / 22.6% | 41% / 43.1% |
| Six-month calls | 14% / 15.8% | 27% / 17.0% | 39% / 22.0% | 37% / 39.8% |

- Calls help most in the war they were bought for. If New York follows only half of the rise, most of the advantage goes.
- In a dollar shortage without a war, calls do worse than plain dollars on missed payments: a diesel hedge does not pay when only the
  exchange rate moves.
- Dollars taken from the central bank to fill the account bring rationing forward. That is why the litres row does not improve. The
  `ABROAD` rows show the same money from outside: 16.3% of litres not served in the war instead of 18.6%.
- When cargoes do not arrive, a payout does not replace them. In the closed-route case the hedge covers more litres than were served in up
  to four months.

**Would New York protect against US Gulf prices?** Over 243 months a hedge held six months would have removed 98% of the variance of
the price change, and 87% over one month. The gap reached 21.5% in November 2022. Bolivia's own reference is not held.

**Whose money (CHV-07).** As a credit line, the dollar reserve would leave a debt of USD 110M to 125M after 36 months, on assumed terms.
Collecting the same sum from consumers would take BOB 0.23 per litre, and would arrive month by month instead of at the start.

## How to read a rejection

The rule is strict on purpose: R2 section 10 asks a hedge to outperform the unhedged alternative at equal money, or be rejected. With 10,000 paired paths a
small difference counts. A rejection here means "not shown to be better with these hypothetical quotes", not "never hedge". A real
quote can be put in the plan and the comparison run again.

## Inputs

| Input | Source | Terms |
|---|---|---|
| New York Harbor diesel, monthly | [`experiments/s09/data/`](../../../experiments/s09/data/README.md) (US EIA through FRED, `MDFUELNYH`) | US public domain |
| US Gulf diesel, monthly | Tracked S01 file (US EIA through FRED) | US public domain |
| Contract size, 42,000 gallons | R2 reference R21 | Public contract specification |
| Quotes, margins, fees, recovery, credit terms | Made here, labelled `HYPOTHETICAL` or `ASSUMPTION` | Not data |

## Tests

53 tests in `tests/qualification/test_s09_hedge.py`. The oracle `tests/qualification/s09_oracle.py` settles every hand tape again
in exact fractions without importing `bdpl`, and is compared on every day. Other tests check that the simulator without extra money
equals S08 bit for bit, that nothing before a price change depends on it, and that earlier run IDs still hold.
