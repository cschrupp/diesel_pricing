# S11 evidence

| Run | How produced | Contents |
|---|---|---|
| [`77ec183a326d4bcf`](evidence/77ec183a326d4bcf/FRONTIER.md) | `uv run python -m bdpl frontier run --out docs/slices/S11/evidence` on 2026-12-23, offline, tracked inputs only | 25 rules, up to 13 contributions, 17 cases, 36 months; 10,000 paths in ordinary years and 5,000 in the others; 2,725 combinations, all reported |

The run ID is a digest of the plan, the inputs and the code. CI (`.github/workflows/s11.yml`) runs the full plan again and compares the
report field by field.

**What was seen before the plan was fixed.** Trials used a separate stream of paths and are listed in
[TUNING.md](../../../experiments/s11/TUNING.md). The rules, amounts, limits and tolerances were then committed (`8e1b227`), and this is the
only full evaluation run. The valve, and its BOB 1.25 billion floor, were designed during those trials. One case, the observed exchange rate,
reuses paths already seen, so it is a check and not independent evidence. The author of the rules also wrote the crises. **A secret
test set from somebody else is still missing.**

## Headline results

BOB 1 billion is about USD 85 million at 11.75. Results are conditional on the assumed models, **not probabilities for Bolivia**.

**The smallest starting contribution that keeps the fund paying**, in BOB billions.

| Rule | Ordinary years | All 17 cases |
|---|---:|---:|
| Monthly cap of 0.60, 1.00 or 1.50 with the safety valve | 0.25 | **0.5** |
| Pass-through, four-month average, cap 2.00 or wide corridor, with the valve | 0.25 | 1 |
| Full monthly pass-through | 8 | none up to 12 |
| Fixed caps, adaptive cap, phased launch, four-month average, Chávez corridors, without a valve | none up to 16 | none |

- With no contribution, every rule fails: the first bills arrive before enough money does.
- The amount depends on the valve far more than on the cap. Without it, even BOB 16 billion does not make a fixed cap safe.
- The details of the valve matter. If it opens only on the monthly date, 16.3% of paths miss a payment at 1.5 billion and 10.0% at 3. If each
  opening is limited to BOB 4.00, 6.7% and 5.2%.
- Amounts are the tested steps, not exact values. 0.5 is the smallest step that passed.

**What a larger contribution buys: a steadier price.** Cap of 1.00 with the valve, ordinary years.

| Contribution, BOB billions | USD millions | Rises above BOB 1 in a month, per year | Paths where the valve never opens |
|---:|---:|---:|---:|
| 0.5 | 43 | 1.83 | 0% |
| 1.5 | 128 | 1.56 | 12% |
| 3 | 255 | 0.89 | 42% |
| 6 | 511 | 0.53 | 64% |
| 12 | 1,021 | 0.25 | 83% |

- Pass-through has 2.86 such rises a year.
- **At 0.5 billion the fund starts below its own floor**, so the valve is open from the first month and drivers rebuild the fund through
  a surcharge of up to BOB 1.00. It pays its bills but steadies little.
- The price is a little higher on average: 21.80 at 3 billion against 21.32 with pass-through.
- **The valve does not remove large jumps.** The largest monthly rise has a median of 4.04 at 1.5 billion, against 3.34 with pass-through, and
  3.04 at 3 billion. One path in twenty has a rise above 14 under either rule.
- At 3 billion the fund ends the 36 months with a median of 3.27, and below its starting amount in 44% of paths.

**When a fund without a valve breaks, and what follows.** Contribution of 3 billion.

| Rule | Ordinary: breaks in | Month, median | Extra days without fuel, average | War and dollar shortage: breaks in | Month, median | Extra days without fuel, average |
|---|---:|---:|---:|---:|---:|---:|
| Cap 0.60 | 54.7% | 16 | 106 | 90.2% | 10 | 230 |
| Cap 1.00 | 45.2% | 18 | 57 | 89.6% | 11 | 154 |
| Adaptive cap 0.60 to 1.50 | 41.7% | 18 | 32 | 83.1% | 10 | 120 |
| Pass-through | 18.3% | 25 | 1 | 46.6% | 16 | 1 |
| Cap 1.00 with the valve | 0.0% | | | 0.1% | | |

Extra days are averages over the broken paths, against the same rule with its bills paid by somebody else.

- **What triggers it.** With a cap of 1.00, the median break in ordinary years comes with diesel 49% and the dollar 6% above the start, and a
  price BOB 5.9 below cost. A lasting rise of 50% in diesel, of 40% in the dollar, or of 20% in both, is enough at 3 billion.
- **How fast.** About 70 days from half empty to the first missed payment, 38 in the double crisis.
- **What follows.** Suppliers are owed up to BOB 4.8 billion (median peak) and the fund owes for 16 months. New orders are refused. In 37% of the broken
  paths pumps then lose extra fuel, about four months later.
- **Pass-through breaks differently.** It owes less, for less time, and almost no fuel is lost.
- With the valve and 3 billion, no tested shock up to +120% breaks the fund. At 1.5 billion, both prices doubling does.

**One crisis, month by month** (war and dollar shortage in month 3, 3 billion). The cost goes from 18.86 to 29.07. With the valve the price
reaches 28.46 the next month and no payment is missed. With the cap alone the price climbs by 1.00 a month, payments are missed from month 5,
and 3.8 billion is owed by month 8.

**The fund does not solve the shortage of dollars.**

- In that same crisis pumps run short in months 8 to 10 **under every rule**, by 39 to 66%.
- In ordinary years about 5% of litres are not served whichever rule pays, and about 10% in the double crisis. **No rule reaches 99% in any
  case**, so with that strict limit no rule qualifies (E62).
- 20 days of stock instead of 10 brings the lowest figure from 5.2 to 4.6%. A supplier line that is nearly full raises it to 7.5%. Keeping half
  of the fund in dollars gives 5.0%, since those dollars come from the same reserves.

**Choosing between the rules that pass.** With shortages first and price jumps second, or the reverse, the cap of 1.00 with the valve
is among the last standing from 3 billion up. Below that, a version that keeps only 0.75 billion for bills comes first in ordinary years,
but it fails in 2 to 4 of the 17 cases. If the lowest average price comes first, pass-through with the valve wins up to 3 billion.
At 12 billion the capped rules fail the supply limit in 2 cases.

## Tests

In `tests/qualification/test_s11_frontier.py`. The oracle `s11_oracle.py` recomputes the fund, the stock, the credit and the price day by
day without importing `bdpl`, in six cases. Where every litre is served, prices and fund equal the accepted S08 simulator on the 11 rules
both have. Money and litres balance to within 0.0005 in the full run.

No comparison was made with the simulator of the storage study, which follows the same credit rules.

## Inputs

| Input | Source | Terms |
|---|---|---|
| Diesel and exchange rate paths, crises | Accepted S08, S08 follow-up and S08-GEO plans | As labelled there |
| Need, home output, credit used | YPFB 2025 supply figures and accounts | Reported, not audited here |
| Price response | Prices of DS 5503 and DS 5716; ministry statements in Prensa Mercosur (25 Dec 2025) and Bloomberg Línea (2 Jan 2026) | Derived, rough |
| Credit limit | Press figure for one supplier's line | Reported, no contract seen |
| Rules, valve, contributions, limits | `experiments/s11/frontier.json` | `ASSUMPTION` |
