# The all-dollar fund beside today's price rule

The [study of today's rule](../todays-rule/README.md) compared the price rule Bolivia uses now with a fund held in bolivianos. The owner's design is a fund [held fully in dollars](../dollar-fund/README.md): BOB 3 billion, about USD 255 million, taken once
from the central bank's (BCB) own reserves. This study repeats the comparison with that fund, on the same futures and with the same limits.

**Results hold inside the assumed models. They are not probabilities for Bolivia, and this is not a policy recommendation.**

Run [`3a5f9a95661fdbaf`](evidence/3a5f9a95661fdbaf/TODAY_DOLLAR.md): today's rule and four funds (two price rules, each in bolivianos and in dollars), 22 cases, 4 readings of how many dollars the importer can buy, 36 months, 5,000 futures ("paths") each.
The plan was committed before it (`9f2a26b`).

```sh
uv run python -m bdpl.today_dollar run                    # about 7 minutes on 4 cores
uv run pytest tests/qualification/test_today_dollar.py    # under a minute
```

## The answer

**The conclusions are the same.** In dollars or in bolivianos, both price rules give a steadier price than today's rule, allow a better six-month budget, and cost drivers a little more.

- **What drivers would notice hardly changes.** In ordinary years sharp rises, the budget range and the average price are equal to within 0.01 rises a year, 0.1 points and BOB 0.02 a litre.
- **The monthly limit does better in crises.** It passes every limit set in advance in 12 of the 15 crises, against 10 in bolivianos, because the fund almost never misses a payment when the dollar jumps. It passes in all 7 main cases, as before.
- **The six-month average still just misses on sharp rises.** It cuts them by 47% in ordinary years, and the limit was 50%. Dollars do not help with that. It passes the other limits in all 7 main cases and in 14 of the 15 crises.
- **It does not bring more diesel,** unless dollars are always scarce.

## In numbers

Ordinary years. "Sharp rise": more than BOB 1 in a month. "Budget": how far the average price of the next six months lands from a good forecast, in 8 cases of 10. "Fitted" reading, the main one of the earlier study.

| | Today's rule | Limit of BOB 1.00, bolivianos | Limit of BOB 1.00, dollars | Six-month average, bolivianos | Six-month average, dollars |
|---|---:|---:|---:|---:|---:|
| Sharp rises a year | 2.74 | 0.89 | 0.89 | 1.45 | 1.44 |
| Six-month budget | -14 to +14% | -10 to +10% | -10 to +10% | -7 to +9% | -7 to +9% |
| Average price, BOB a litre | 21.28 | 21.64 | 21.65 | 21.52 | 21.54 |
| Fund misses a payment | no fund | 0.04% | 0.02% | 0.12% | 0.02% |
| Importer runs short of bolivianos | 52% of paths | 28% | 26% | 32% | 31% |
| Diesel not supplied (its size is not known, see below) | 4.9% | 4.8% | 4.8% | 4.8% | 4.8% |

**From the prices of 22 December 2026** the order is the same:

| | Today's rule | Limit of BOB 1.00, bolivianos | Limit of BOB 1.00, dollars | Six-month average, bolivianos | Six-month average, dollars |
|---|---:|---:|---:|---:|---:|
| Sharp rises a year | 2.40 | 0.76 | 0.76 | 1.27 | 1.26 |
| Six-month budget | -13 to +14% | -10 to +10% | -10 to +10% | -7 to +8% | -7 to +8% |
| Average price, BOB a litre | 19.11 | 19.34 | 19.36 | 19.29 | 19.30 |
| Fund misses a payment | no fund | 0.02% | 0.02% | 0.06% | 0.02% |

On real daily prices since 2006, with a fixed dollar, the results are the same in either currency: 2.3 sharp rises a year with today's rule, 0.4 with the monthly limit, 1.0 with the average. No fund missed a payment in 209 overlapping windows.

## Where the currency matters

**When the dollar jumps.** Share of paths in which the fund misses a payment. The limit is 1%, with statistical margin.

| Fitted reading | Limit of BOB 1.00: bolivianos / dollars | Six-month average: bolivianos / dollars |
|---|---:|---:|
| Dollar rises 81% for good, as in Sri Lanka in 2022 | 1.3 / 0.04% | 2.1 / 0.08% |
| War with a dollar shock | 3.5 / 0.08% | 4.4 / 0.1% |
| 1990 Gulf shock | 1.0 / 0.5% | 1.5 / 0.7% |
| 1973 oil embargo | 2.6 / 2.2% | 3.8 / 3.4% |

Daily prices are harder on a fund than the monthly ones of the dollar fund study, so these shares are higher than there.

**Under other readings of how dollars are rationed.** Cases passed on every limit, of 22 (bolivianos / dollars), and cases in which the fund pays:

| | As in S11 | Fitted | Dollars always scarce | Reserves never limit |
|---|---:|---:|---:|---:|
| Limit of BOB 1.00: useful | 17 / 19 | 17 / 19 | 17 / 18 | 15 / 18 |
| Limit of BOB 1.00: the fund pays | 18 / 21 | 18 / 21 | 21 / 21 | 15 / 20 |
| Six-month average: useful | 2 / 2 | 2 / 2 | **12 / 5** | 2 / 2 |
| Six-month average: the fund pays | 17 / 21 | 18 / 21 | 21 / 20 | 14 / 18 |

- **If dollars are always scarce, holding them does not protect the fund.** In the war with a dollar shock the fund in dollars misses payments more often (1.4 against 1.1% with the monthly limit, 2.0 against 1.2% with the average), because it sells its dollars to
  the importer. This repeats what the dollar fund study found.
- **The 12 against 5 is a matter of a hair.** In that reading the average cuts sharp rises by 51 to 52% in bolivianos and by about 50% in dollars, on either side of the limit. It should not be read as a real difference between the two funds.

**Missing diesel, against today's rule.** With the first two readings and the last, the dollar fund changes it by between 1.8 points less (when the dollar rises 81%, as with the fund in bolivianos) and 0.3 points more.
If dollars are always scarce it is 1.2 points lower or better in every case, because the fund's dollars add to a fixed daily amount. How much is missing is not known: from 0.6% to 30% in ordinary years with today's rule.

**The fund is not always in dollars.** In ordinary years it is at least 90% in dollars 58 or 59% of the time, and has none at some point in about 4 paths of 10. The rest waits in bolivianos for the BCB to change it.

## What it costs

Drivers pay BOB 0.37 a litre more on average with the monthly limit and 0.26 with the average, against 0.36 and 0.24 in bolivianos. As before, most of it is not lost: today's rule leaves the importer about BOB 0.5 billion short of its costs over three years.

The USD 255 million come out of the BCB's reserves, and with today's rule they stay there. The comparison counts that.

## How it was done

- **Nothing new was chosen.** Futures, cases, readings, price rules and limits come from the study of today's rule. The way the fund is held is the main design of the dollar fund study. No earlier study was edited.
- **The simulator joins the two earlier ones.** With the fund in bolivianos it repeats the study of today's rule: all 264 rows present in both are equal. With monthly prices it repeats the dollar fund study day by day.
- **Separate check.** The second program of the earlier study, which shares no code with the simulator, was extended with the fund in dollars. It agrees day by day on prices, sales, debt, dollars and bolivianos: 4 funds, 3 cases, 4 readings.
- **A first run failed one of its checks** because the check compared fields in the wrong order. The check was corrected and the run repeated, with the same numbers ([notes](../../../experiments/today_dollar/TUNING.md)).

## What it cannot say

- The futures and the crises had been seen in the earlier study. The limits were fixed before that one, but this is not an unseen test.
- All the limits of the two earlier studies remain: public Gulf prices instead of Argus, monthly exchange rate, and a dollar limit that the past cannot settle.
- Author and checker are the same, Claude, so this is not the independent review.
