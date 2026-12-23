# S10 evidence

| Run | How produced | Contents |
|---|---|---|
| [`22264dee98530b26`](evidence/22264dee98530b26/MEASURES.md) | `uv run python -m bdpl measures run --out docs/slices/S10/evidence` on 2026-12-23, offline, tracked inputs only | Cost bridge; 27 tax cases; 3 holiday plans × 3 rules and 7 purchasing options × 4 events × 3 rules on 10,000 paths; 1,890 engine runs; 5 voucher programmes; 4 instruments |

The run ID is a digest of the plan, the inputs and the code. CI (`.github/workflows/s10.yml`) runs the full plan again and compares
the report field by field.

**What was seen before the plan was fixed.** Trial runs used 2,500 paths and the final values of every input. The plan was then
committed (`a8437a4`) and the first full run followed: `f3331ff3dfcc688b`, kept in the branch history. It showed lost-supplier cases
from one start date only, and a check found that the date decided the comparison: today's programme lost 623 million litres in
one sanctions case and 0 to 35 million if the event began 5 to 45 days later. The plan now runs ten start dates, with the
pass-through rule only. This was changed after seeing results. No offer, cost, share or pass rule changed, and the other tables are
identical in both runs.

The same caution applies to single-date supplier results in the S08-GEO atlas.

## Headline results

Costs of 30 November 2026. Path results are conditional on the S08 model and the event, **not probabilities for Bolivia**.

**The governor's proposal, on the same benchmark (E55).** BOB per litre before tax.

| Margin in the proposal | Stated gap | Of which a lower world price | Premium, freight, import costs | Margin | Gap on the same benchmark |
|---|---:|---:|---:|---:|---:|
| 0.40 | −1.11 | −0.35 | −0.36 | −0.40 | −0.76 |
| 0.90 | −0.61 | −0.35 | −0.36 | +0.10 | −0.26 |

- About a third to more than half of the stated gap is a different benchmark, which is not a saving.
- His freight is higher than the government's. The cost lines are lower because of premium and import costs. Without the import
  line, the gap is −0.48 to +0.02.

**A year without VAT (E56, E57).**

- The largest cut is BOB 2.45 a litre if VAT paid on purchases is refunded, 1.23 if half of it is lost, and 0.12 if the VAT paid at
  the border is lost.
- When VAT returns, the price rises 14.94% in one month with costs unchanged.
- The treasury gives up about BOB 6.3 billion in the year. If sellers keep half the cut, buyers get half of that money and sellers
  the other half.
- A 0.60 monthly cap hides the return but does not remove it: the price needs 5 months to catch up, and the fund pays BOB 705M of
  tax in the meantime. On the simulated paths the fund ends BOB 1.6 billion worse off on average.
- Bringing VAT back in 12 steps cuts the average rise in the first month after from 2.86 to 0.37, and costs the treasury about
  BOB 3.4 billion more.

**Buying differently (E60), with invented offers.**

| Option | Change in cost, BOB/L before tax | Litres not served, ordinary paths | War and dollar shortage |
|---|---:|---:|---:|
| Today's programme | 0 | 10.4% | 43.0% |
| Cheapest mix | −0.28 | 10.1% | 42.3% |
| At most 40% per supplier and route | +0.03 | 10.4% | 43.2% |
| 30 days of stock instead of 10 | +0.12 | 7.9% | 24.2% |
| Governor's stated costs (low margin) | −0.76 | 10.0% | 42.9% |

Full pass-through, 10,000 paths.

- **Lower purchase costs barely help supply in a crisis.** The shortage comes from dollars and importer cash, and a few cents a
  litre change neither much.
- **More stock helps most and has a price.** Twenty more days cost BOB 0.12 a litre before tax (0.07 to 0.19), and USD 186M to buy
  first. That is BOB 2.2 billion, more than the 1.5 billion fund.
- **The cheapest mix is more fragile when its main route fails.** With the main corridor half closed for 90 days and one supplier failing in part, it leaves 311
  million litres unserved, today's programme 225, and the 40% limit 127. In the sanctions cases, which hit every supplier alike, the 40% limit
  makes no difference and the cheapest mix does better in some cases and worse in others.
- With 30 days of stock, no tested event of 30 days or less leaves a litre unserved.
- When the largest route is closed, no mix of the invented offers delivers more than 90% of the fuel. The report says so instead
  of giving a price.

**Vouchers (E58).** In five worked programmes nothing is paid beyond the appropriation. With twice as many claims as money, BOB 900 is
paid and 900 is recorded as unmet. Setting money aside before issuing each voucher turns unmet claims into a waiting list.

**The same budget, four ways (E59), with invented groups.** Of every BOB 100, how much reaches vulnerable people:

| Instrument | Middle | Range | Spending capped |
|---|---:|---:|---|
| Lower VAT on all diesel | 18 | 0 to 37 | no |
| Cash to vulnerable people | 59 | 26 to 82 | yes |
| Capped fuel vouchers | 20 | 3 to 52 | yes |
| Payment to public transport | 24 | 4 to 58 | yes |

The ranges overlap, so the order is not certain. In the middle case cash matches the VAT cut once 25% of the intended people collect it.
Cash is also defined here as aimed at vulnerable people, while the others reach them through fuel use.

In the war case, holding the price for everyone for six months costs BOB 6.2 billion. Vulnerable people bear BOB 1.3 billion of the
rise in the middle case. Covering that in cash needs a budget of 2.2 billion, with a very wide range (0.4 to 10.3).

## Tests

37 tests in `tests/qualification/test_s10_measures.py`. The oracle `tests/qualification/s10_oracle.py` recomputes the bridge, the
tax return, the capped catch-up, the cheapest mix and the fund path without importing `bdpl`. Today's option gives the same numbers as the
accepted S08-GEO run on the four events and three rules, and on the lost-supplier cases at their original date.

## Inputs

| Input | Source | Terms |
|---|---|---|
| Government and governor cost lines | S02 cost sheets, as reported | Reported figures, not verified |
| Paths, events, exposure map | Accepted S08 and S08-GEO plans | As labelled there |
| Offers, stock costs, groups, delivery rates, voucher cases | `experiments/s10/measures.json` | Invented, labelled `ASSUMPTION` or `SYNTHETIC` |
