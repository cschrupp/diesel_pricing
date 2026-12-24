# The stabilization fund held in dollars

Asked for by the owner on 2026-12-24: the fund is held **fully in dollars**, daily pump sales in bolivianos cover the local costs, and the central bank (BCB) has the task
of keeping the fund filled in dollars. This study compares that design with the fund in bolivianos of [S11](../../slices/S11/README.md) and its
[follow-up](../planning/README.md). **Results hold inside the assumed models. They are not probabilities for Bolivia, and this is not a policy recommendation.**

Run [`998262da62e0bbdc`](evidence/998262da62e0bbdc/DOLLAR_FUND.md): 16 ways of holding the fund, 37 cases, 36 months, 5,000 new paths. The plan was committed before it
(`86e8bb7`); the trials are in [TUNING.md](../../../experiments/dollar/TUNING.md).

```sh
uv run python -m bdpl.dollar run                          # about 20 minutes on 4 cores
uv run pytest tests/qualification/test_dollar_fund.py     # under a minute
```

**Owner's choice, 2026-12-24, after seeing these results:** the first USD 255 million come from the BCB's own reserves. The columns "from the BCB" are therefore the main design, and new
dollars are the comparison. The fund is protected as well as with new dollars.

**Corrected on 2026-12-24.** A later study found that the way this one assumed dollars are rationed is wrong about 2025, and that the past fits several other ways
([pull request 33](https://github.com/cschrupp/diesel_pricing/pull/33)). The dollar designs were run again under its four readings ([numbers](evidence/dollar_limit_check.json)). What changed:

- "Only new dollars reduce shortages" is no longer a finding. It holds in two readings of four, and all sizes of the shortage depend on the reading.
- "Refilling during a shortage makes shortages worse" also holds in only two of the four.
- The shares of supplier bills paid late (44, 29 and 53%) are **withdrawn**. They came from the part of the assumption that 2025 contradicts. They remain in the recorded run and should not be quoted.
- The protection when the dollar jumps stands in three readings. If dollars are always scarce, this design adds no protection.

## Four readings of how many dollars the importer can buy

| Reading | What it assumes | Against 2022 to 2025 |
|---|---|---|
| **Recorded** (as in S11, used in the run) | The BCB limits dollars when its own fall below USD 400 million, and stops at 50 | Wrong about 2025: allows USD 1.9 million a day, and Bolivia spent 5.1 |
| **Fitted** | The same, but never below USD 4.5 million a day | Fits within 22% every year |
| **Always scarce** | USD 4.9 million a day, whatever the reserves | Fits within 22% every year |
| **Reserves never limit** | The BCB's reserves do not limit what the importer buys | Fits within 22% every year |

The past cannot tell the last three apart. The comparison with the past is from pull request 33.

## The idea in short

- Diesel is bought abroad in dollars and sold in bolivianos. When the pump price is below the cost, the fund pays the difference. When it is above, the fund collects it.
- The fund starts with BOB 3 billion, about USD 255 million at 11.75, once. Nobody adds money later.
- **In dollars**, the fund pays the supplier directly. What it collects is in bolivianos, and waits until the BCB changes it into dollars.
- When the importer cannot buy enough dollars that day, the fund sells it some of its own ("lends"), down to USD 106 million kept for the fund's own payments.
- Both pricing rules the owner keeps are tested: the **six-month average cost** and the **limit of BOB 1.00 a month**. Both have the safety valve, which lets the price pass the rule when the fund runs low.
- "Paths" are 5,000 made-up futures for diesel, freight and the dollar. Every design faces the same ones. A "case" adds a crisis, a recession or a border problem to all of them.

## What was found

**1. Holding the fund in dollars protects it when the dollar jumps, unless dollars are always scarce.** Share of paths in which the fund misses a payment, 3 billion, recorded reading. The limit is 1%, with statistical margin.

| Case | Monthly limit: bolivianos | Monthly limit: dollars | Six-month average: bolivianos | Six-month average: dollars |
|---|---:|---:|---:|---:|
| Sri Lanka: dollar +81% for good | 0.88% | 0.04% | 1.30% | 0.10% |
| War and dollar shock: crude +75%, dollar +60% | 1.40% | 0.10 to 0.12% | 1.70% | 0.12% |
| 1973 oil embargo: crude +207% for good | 1.22% | 0.98 to 1.00% | 1.50% | 1.06 to 1.08% |
| Cases passed, of 37 | 34 | 36 | 34 | 36 |

- The 1973 embargo is the one case that still fails, because there oil jumps and not the dollar. With USD 340 million (BOB 4 billion) all 37 pass.
- Half and half also passes 36, with smaller margins in the worst cases.
- In ordinary years it makes little difference: the fund pays in more than 99.8% of paths either way, in every reading.
- The gain does not depend on where the dollars come from.

The same under the four readings, dollars from the BCB:

| | Recorded | Fitted | Always scarce | Never limit |
|---|---:|---:|---:|---:|
| Monthly limit, cases passed of 37: bolivianos / dollars | 34 / 36 | 34 / 36 | 36 / 35 | 32 / 36 |
| Six-month average, cases passed of 37: bolivianos / dollars | 34 / 36 | 34 / 36 | 36 / 35 | 28 / 36 |
| Monthly limit, dollar +81%: bolivianos / dollars | 0.88 / 0.04% | 0.88 / 0.04% | 0.06 / 0% | 1.44 / 0.12% |
| Monthly limit, war and dollar shock: bolivianos / dollars | 1.40 / 0.10% | 1.40 / 0.10% | 0.84 / 0.92% | 2.26 / 0.26% |

- **If dollars are always scarce, the dollar fund is no safer.** It lends its dollars to the importer and cannot get them back, so it ends up holding bolivianos.
- **A fund that keeps its dollars for its own payments does not have that problem.** In the six cases checked it misses no payment in that reading, and in the other three it does as well as the main design or better.
  It leaves up to 0.3 points more diesel missing. This was noticed after seeing the results, so it is a lead to test on new crises, not a finding.

**2. Whether the dollars reduce shortages depends on the reading.** Diesel not supplied over three years, monthly limit: fund in bolivianos / in dollars from the BCB / in dollars new to the country.
The six-month average gives the same within 0.2 points.

| Case | Recorded | Fitted | Always scarce | Never limit |
|---|---:|---:|---:|---:|
| Ordinary years | 5.1 / 5.1 / 4.4% | 5.1 / 5.1 / 4.4% | 30.7 / 28.8 / 28.8% | 0.8 / 0.7 / 0.7% |
| Dollar shortage | 8.4 / 8.6 / 7.1% | 8.2 / 8.2 / 6.9% | 30.0 / 28.1 / 28.1% | 0.7 / 0.6 / 0.6% |
| War and dollar shortage | 10.3 / 10.5 / 8.9% | 10.0 / 10.1 / 8.7% | 31.7 / 29.9 / 29.9% | 0.7 / 0.7 / 0.7% |

- **How much diesel goes missing is not known.** The readings go from under 1% to about 30% in ordinary years. None of these figures should be published as a finding.
- **If the BCB rations by its reserves** (first two), only new dollars help. Taking USD 255 million from the BCB leaves it with 521 of its 776 million, and what the fund gains, the importer loses. New dollars
  in the BCB's hands, with the fund in bolivianos, help as much.
- **If it does not** (last two), the source makes no difference. When dollars are always scarce either source brings about 2 points more diesel, once, because the fund's dollars add to a fixed daily amount.
- **In no reading does taking the dollars from the BCB make shortages much worse** than the fund in bolivianos: at most 0.4 points in any of the 37 cases.

**3. The BCB can refill slowly. Whether it should stop during a shortage depends on the reading.**

A limit of USD 25 million a month gives the same missing diesel (within 0.02 points) and the same missed payments as no limit, in all four readings and the six cases checked. For the rest, compare a fund that keeps its dollars for its own payments,
dollars from the BCB, monthly limit, when refilling stops in a shortage and when it never stops. Diesel not supplied:

| Case | Recorded: stops / never stops | Fitted | Always scarce | Never limit |
|---|---:|---:|---:|---:|
| Ordinary years | 5.1 / 5.9% | 5.1 / 5.9% | 28.8 / 28.7% | 0.6 / 0.6% |
| War and dollar shortage | 10.7 / 12.9% | 10.2 / 12.3% | 29.6 / 29.2% | 0.7 / 0.6% |

- If the BCB rations by its reserves, a fund that is always full costs 0.8 points of the diesel in ordinary years and about 2 in the crisis. Otherwise it costs nothing.
- "Stops in a shortage" means that when dollars are always scarce the fund is never refilled. A real rule needs a clear definition of a shortage.

The next figures are from the recorded reading, monthly limit, new dollars:

- The job is not small. Without a monthly limit the BCB changes about USD 120 million a year, and in one path in ten about USD 300 million or more in a single month, when a shortage ends.
- Waiting has a price. The bolivianos lose value: about USD 20 million over three years in ordinary years and 36 in the crisis. Never refilling costs 28 and 53, and the fund slowly turns into one in bolivianos.
- In ordinary years the fund is at least 90% in dollars 65% of the time, and out of them at some point in about a third of paths. "Filled in dollars" is a goal over time, not a daily promise.

**4. Prices do not change.** Recorded reading. Sharp rises (above BOB 1 in a month) stay at 0.9 a year with the monthly limit and 1.4 with the six-month average. Eight six-month budgets in ten still miss by at most 11% and 10%.

**5. How much money.** Cases in which the fund pays, of 37, and sharp rises a year in ordinary years. Monthly limit, recorded reading.

| Starting money | Bolivianos | Dollars | Sharp rises a year |
|---|---:|---:|---:|
| BOB 1 billion, USD 85 million | 32 | 35 | 1.8 |
| 2 billion, 170 million | 34 | 36 | 1.2 |
| **3 billion, 255 million** | **34** | **36** | **0.9** |
| 4 billion, 340 million | 36 | 37 | 0.7 |
| 6 billion, 511 million | 36 | 37 | 0.55 |

A smaller fund in dollars pays as reliably as a larger one in bolivianos. The larger amount still buys a steadier price.

## When it breaks, and what follows

Recorded reading, except where another is named.

- **With the valve, a rise of the dollar alone does not break it.** If the dollar and diesel jump in the same month and stay there, a fund in bolivianos breaks when the dollar doubles and diesel rises 240%. The fund in
  dollars did not break up to the largest tested, dollar +200% with diesel +400%. It survives because the price follows the cost within days, not because it absorbs the shock.
- **What still breaks it is a sudden jump of oil itself**, as in 1973, in about 1% of paths. The first payment is missed the month the shock starts, the delay is typically 11 to 12 days (20 in bolivianos), and about BOB 60 million is owed (90 in bolivianos).
- **Without the valve, dollars do not save it.** With the monthly limit alone, 44% of ordinary paths miss a payment, typically first in month 17, with BOB 5 billion owed at the worst moment. In bolivianos it is 45%. In the war with a dollar shortage it is
  87 against 89%, and one fifth of the diesel is missing. If somebody can hold the valve shut, the fund fails in either currency.
  In the other readings it is 30 to 46% of ordinary paths.
- **What the BCB's refusal to refill does.** The fund goes on paying, with bolivianos. It loses the protection of point 1 little by little.

## Does it depend on the assumptions?

The four readings above are the main test. Before them, inside the recorded reading, the level at which the BCB starts to limit dollars (250 or 700 million), its opening dollars (USD 1,232 million) and a supplier credit line
95% used were changed one at a time. The order of the designs stayed the same. That is a weaker test, because all of them keep the assumption that the BCB rations by its reserves.

## What was assumed

| Input | Value | Source |
|---|---|---|
| Rules, valve, need, supplier credit, crises | As in the S11 follow-up, locked there | Same |
| The BCB's own dollars | USD 776 million; it limits sales below 400 and stops at 50 | Level: BCB, November 2026. **The limits are an assumption, and wrong about 2025.** See the four readings |
| "The BCB keeps the fund filled" | It changes the fund's bolivianos into dollars at that day's rate. It gives no money | Reading of the owner's design, in line with "no later loans" |
| Speed of refilling | From nothing to no limit | **Unknown, so a range is tested** |
| The size the fund aims for, and the floor of the valve | The same number of dollars at all times | Follows from holding dollars |
| Dollars kept back for the fund's own payments | USD 106 million | The valve's floor, BOB 1.25 billion, at 11.75 |

## Limits

- The four readings were run after the recorded results were known. They explain and correct; they are not a new test.
- Today's price rule is not in this study. Pull request 33 compares it with the fund in bolivianos.
- **The owner's 15 crises had already been seen** with the fund in bolivianos. They are a fair comparison between designs, not an unseen test of this one. That needs new crises.
- Not modelled: interest earned on the dollars or paid on a loan that brings them, better credit from suppliers because of the dollars, and the risk that somebody uses the fund for something else.
- Who bears the loss while bolivianos wait is a choice. Here the fund does. If the BCB took it, the loss would move to the BCB.
- A refill during a shortage together with lending to the importer is refused by the plan: it would pass the BCB's dollars around the BCB's own limit.
- The simulator is a copy of the locked one with the dollars added. With a fund in bolivianos both give identical numbers, and a separate recomputation written without the package matches the dollar designs day by day.
- No accepted code, evidence or dashboard changed.
- The check of the readings changes one line of the simulator in memory: `uv run python experiments/dollar/dollar_limit_check.py OUT.json`, about 7 minutes on 4 cores. With the recorded reading it repeats the recorded run exactly.
- Resume: the run above must give the ID `998262da62e0bbdc` while plan, inputs and code are unchanged.
