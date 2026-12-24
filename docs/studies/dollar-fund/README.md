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
dollars are the comparison. The fund is protected as well as with new dollars, but shortages do not improve against the fund in bolivianos.

## The idea in short

- Diesel is bought abroad in dollars and sold in bolivianos. When the pump price is below the cost, the fund pays the difference. When it is above, the fund collects it.
- The fund starts with BOB 3 billion, about USD 255 million at 11.75, once. Nobody adds money later.
- **In dollars**, the fund pays the supplier directly. What it collects is in bolivianos, and waits until the BCB changes it into dollars.
- When the importer cannot buy enough dollars that day, the fund sells it some of its own, down to USD 106 million kept for the fund's own payments.
- Both pricing rules the owner keeps are tested: the **six-month average cost** and the **limit of BOB 1.00 a month**. Both have the safety valve, which lets the price pass the rule when the fund runs low.
- "Paths" are 5,000 made-up futures for diesel, freight and the dollar. Every design faces the same ones. A "case" adds a crisis, a recession or a border problem to all of them.

## What was found

**1. Holding the fund in dollars protects it when the dollar jumps.** Share of paths in which the fund misses a payment, 3 billion. The limit is 1%, with statistical margin.

| Case | Monthly limit: bolivianos | Monthly limit: dollars | Six-month average: bolivianos | Six-month average: dollars |
|---|---:|---:|---:|---:|
| Sri Lanka: dollar +81% for good | 0.88% | 0.04% | 1.30% | 0.10% |
| War and dollar shock: crude +75%, dollar +60% | 1.40% | 0.10 to 0.12% | 1.70% | 0.12% |
| 1973 oil embargo: crude +207% for good | 1.22% | 0.98 to 1.00% | 1.50% | 1.06 to 1.08% |
| Cases passed, of 37 | 34 | 36 | 34 | 36 |

- The 1973 embargo is the one case that still fails, because there oil jumps and not the dollar. With USD 340 million (BOB 4 billion) all 37 pass.
- Half and half also passes 36, with smaller margins in the worst cases.
- In a calmer world it makes no difference: the fund pays in more than 99.9% of paths either way.
- The gain does not depend on where the dollars come from.

**2. Less diesel goes missing only if the dollars are new to the country.** Diesel not supplied over three years, monthly limit. The six-month average gives the same within 0.1 points in these cases.

| Case | Fund in bolivianos | In dollars, from the BCB's reserves | In dollars, new to the country | In bolivianos, new dollars given to the BCB |
|---|---:|---:|---:|---:|
| Ordinary years | 5.1% | 5.1% | 4.4% | 4.4% |
| Dollar shortage | 8.4% | 8.6% | 7.1% | 7.0% |
| War and dollar shortage | 10.3% | 10.5% | 8.9% | 8.7% |

- Taking the USD 255 million from the BCB leaves it with 521 of its 776 million. That is close to 400, where this model assumes it starts to limit sales. What the fund gains, the importer loses.
- The last column shows that **new dollars** do the work, not the currency of the fund. The same dollars in the BCB's hands help as much.
- Bills to foreign suppliers follow the same pattern. In the war with a dollar shortage some bill is late in 44% of paths with bolivianos, **29% with new dollars, and 53% with dollars from the BCB**.

**3. The BCB can refill slowly, but should not refill during a shortage.**

| How the BCB refills the fund (monthly limit, new dollars) | Ordinary years: not supplied | War and dollar shortage: not supplied | Time the fund is at least 90% in dollars, ordinary years |
|---|---:|---:|---:|
| No limit, but stops in a shortage | 4.4% | 8.9% | 65% |
| At most USD 25 million a month, stops in a shortage | 4.4% | 8.9% | 53% |
| At most USD 10 million a month, stops in a shortage | 4.4% | 8.9% | 39% |
| Never | 4.4% | 8.8% | 16% |
| **Always, even in a shortage** (fund keeps its dollars for its own payments) | **5.1%** | **11.2%** | 100% |

- With the fund keeping its dollars for its own payments, stopping in a shortage gives 4.4% and 8.9%. So **a fund that is always full costs about 0.7 points of the diesel in ordinary years and 2.2 in the crisis**
  (0.5 and 1.2 with the six-month average). Every dollar for the fund is one that does not buy fuel. If the dollars came from the BCB, always refilling gives 5.9 and 12.9%.
- The job is not small. Without a monthly limit the BCB changes about USD 120 million a year, and in one path in ten about USD 300 million or more in a single month, when a shortage ends. A limit of 25 million
  a month gives the same diesel and the same payments.
- Waiting has a price. The bolivianos lose value: about USD 20 million over three years in ordinary years and 36 in the crisis. Never refilling costs 28 and 53, and the fund slowly turns into one in bolivianos.
- In ordinary years the fund is out of dollars at some point in about a third of paths, holding bolivianos instead. "Filled in dollars" is therefore a goal over time, not a daily promise.

**4. Prices do not change.** Sharp rises (above BOB 1 in a month) stay at 0.9 a year with the monthly limit and 1.4 with the six-month average. Eight six-month budgets in ten still miss by at most 11% and 10%.

**5. How much money.** Cases in which the fund pays, of 37, and sharp rises a year in ordinary years. Monthly limit.

| Starting money | Bolivianos | Dollars | Sharp rises a year |
|---|---:|---:|---:|
| BOB 1 billion, USD 85 million | 32 | 35 | 1.8 |
| 2 billion, 170 million | 34 | 36 | 1.2 |
| **3 billion, 255 million** | **34** | **36** | **0.9** |
| 4 billion, 340 million | 36 | 37 | 0.7 |
| 6 billion, 511 million | 36 | 37 | 0.55 |

A smaller fund in dollars pays as reliably as a larger one in bolivianos. The larger amount still buys a steadier price.

## When it breaks, and what follows

- **With the valve, a rise of the dollar alone does not break it.** If the dollar and diesel jump in the same month and stay there, a fund in bolivianos breaks when the dollar doubles and diesel rises 240%. The fund in
  dollars did not break up to the largest tested, dollar +200% with diesel +400%. It survives because the price follows the cost within days, not because it absorbs the shock.
- **What still breaks it is a sudden jump of oil itself**, as in 1973, in about 1% of paths. The first payment is missed the month the shock starts, the delay is typically 11 to 12 days (20 in bolivianos), and about BOB 60 million is owed (90 in bolivianos).
- **Without the valve, dollars do not save it.** With the monthly limit alone, 44% of ordinary paths miss a payment, typically first in month 17, with BOB 5 billion owed at the worst moment. In bolivianos it is 45%. In the war with a dollar shortage it is
  87 against 89%, and one fifth of the diesel is missing. If somebody can hold the valve shut, the fund fails in either currency.
- **What the BCB's refusal to refill does.** The fund goes on paying, with bolivianos. It loses the protection of point 1 little by little.

## Does it depend on the assumptions?

The order of the designs stays the same if the BCB starts to limit dollars at 700 or at 250 million instead of 400, if it begins with USD 1,232 million, or if supplier credit is 95% used. New dollars always help most. Dollars from the BCB are
never better than bolivianos by more than 0.1 points, and with supplier credit nearly full they are worse in the crisis: 17.5% of the diesel missing against 16.1%.

## What was assumed

| Input | Value | Source |
|---|---|---|
| Rules, valve, need, supplier credit, crises | As in the S11 follow-up, locked there | Same |
| The BCB's own dollars | USD 776 million; it limits sales below 400 and stops at 50 | Level: BCB, November 2026. **The limits are an assumption** |
| "The BCB keeps the fund filled" | It changes the fund's bolivianos into dollars at that day's rate. It gives no money | Reading of the owner's design, in line with "no later loans" |
| Speed of refilling | From nothing to no limit | **Unknown, so a range is tested** |
| The size the fund aims for, and the floor of the valve | The same number of dollars at all times | Follows from holding dollars |
| Dollars kept back for the fund's own payments | USD 106 million | The valve's floor, BOB 1.25 billion, at 11.75 |

## Limits

- **The owner's 15 crises had already been seen** with the fund in bolivianos. They are a fair comparison between designs, not an unseen test of this one. That needs new crises.
- Not modelled: interest earned on the dollars or paid on a loan that brings them, better credit from suppliers because of the dollars, and the risk that somebody uses the fund for something else.
- Who bears the loss while bolivianos wait is a choice. Here the fund does. If the BCB took it, the loss would move to the BCB.
- A refill during a shortage together with lending to the importer is refused by the plan: it would pass the BCB's dollars around the BCB's own limit.
- The simulator is a copy of the locked one with the dollars added. With a fund in bolivianos both give identical numbers, and a separate recomputation written without the package matches the dollar designs day by day.
- No accepted code, evidence or dashboard changed.
- Resume: the run above must give the ID `998262da62e0bbdc` while plan, inputs and code are unchanged.
