# Planning around the diesel price, a recession and the borders

Follow-up to [S11](../../slices/S11/README.md), asked for by the owner on 2026-12-23: the fund should let somebody plan ahead, for example a soybean
producer who prices the next crop 3, 6 or 12 months before. It also adds what S11 left out: a recession, and diesel leaving when the
neighbours are dearer. **Results hold inside the assumed models. They are not probabilities for Bolivia, and no rule is recommended as policy.**

Run [`675dabfec8f18f89`](evidence/675dabfec8f18f89/PLANNING.md): 14 rules, 7 amounts, 19 cases, 36 months, 5,000 new paths. The plan was committed before it
(`a43e5ab`); the trials are in [TUNING.md](../../../experiments/planning/TUNING.md).

```sh
uv run python -m bdpl.planning run                       # about 15 minutes on 4 cores
uv run python -m bdpl.planning unseen FORM.csv           # crises written by somebody else
uv run pytest tests/qualification/test_planning.py
```

## What was found

**1. How well the price can be planned.** Eight plans in ten miss by less than this. Ordinary years, 3 billion, average price paid over the period.

| Rule, all with the safety valve | 3 months | 6 months | 12 months | Rises above BOB 1 a year | Average price |
|---|---|---|---|---:|---:|
| Pass-through | −8 to +7% | −13 to +14% | −20 to +23% | 2.87 | 21.45 |
| Cap 1.00 (suggested by S11) | −6 to +6% | −11 to +11% | −18 to +21% | 0.90 | 21.78 |
| Cap 0.60 | −5 to +4% | −9 to +10% | −16 to +20% | 0.97 | 22.06 |
| Six-month average | −5 to +4% | −8 to +10% | −17 to +21% | 1.40 | 21.66 |
| Cap 0.30 | −4 to +3% | −7 to +8% | −13 to +18% | 0.98 | 22.60 |

- The rule matters for three and six months and hardly at all for twelve. A year ahead the cost itself has moved.
- With the cap of 1.00, a six-month budget is more than 10% short in 12% of plans, and a twelve-month one in 22%.
- In a war with a dollar shortage the six-month range is −11 to +30%, and the twelve-month one −19 to +44%.
- A plan has to use the published cost and the size of the fund. Assuming that today's price stays gives −12 to +19% for six months.
- In dollars, which matters to an exporter, the price on one day six months ahead is only a little easier: −18 to +20% against −20 to +22%.
- More money helps little: at 6 billion the six-month range of the cap of 1.00 is −10 to +10%.

**2. The recession does not threaten the fund.** With 5, 10 or 20% less diesel needed, the fund pays as often as before. Shortages fall from 5.1 to 4.5, 4.0 and
1.9%, because fewer dollars are needed.

**3. The border matters when the price lags.** A price that follows the cost loses little: 0.0 to 1.4% of the diesel leaves in ordinary
years, whatever gap starts it, and 4.3% if the neighbours keep their price fixed in dollars. A fixed cap of 0.60 without the valve loses 3 to 6% in
the double crisis. At the old subsidized price the same rule gives about 30%, which is what the regulator said (not official data).

**4. Three billion stays, and the range narrows to 2 to 3.** No rule passes all 19 cases at 0.5 billion.

- **0.5 billion is no longer enough.** S11 found it to be the smallest amount that passed. On new paths the war with a dollar shortage misses the 1% limit by
  a little (0.78% of paths, upper bound 1.06%), and with a border outflow on top by more (up to 2.3%).
- Two billion is the smallest amount at which nearly all rules with a valve pass everything. At 1 and 1.5 only the cap of 0.30 does.
- At 4 billion and more the fund still pays, but in the double crisis with a border outflow shortages pass the limit by a little: the fund holds the price low for
  longer, more diesel leaves, and more dollars go.

**5. The rule: a small change if planning comes first.** At 3 billion eleven rules pass. Which is left depends on the order of the criteria after shortages:

| First criterion | Left at 3 billion |
|---|---|
| Planning | Six-month and twelve-month average |
| Price jumps | Cap 0.60 |
| Average price | Six-month average |

The six-month average plans a little better than the cap of 1.00 and costs slightly less, with more sharp rises (1.40 against 0.90 a year) and a larger biggest
rise (median 3.98 against 3.20). The gap is one or two points on each side, so this is a preference, not a clear win.

## What was assumed

| Input | Value | Source |
|---|---|---|
| Need, price response, credit | As in S11 | The owner called them reasonable on 2026-12-23 |
| Neighbours' price | USD 1.56 a litre, mean of five countries; Peru 1.95 | Press, 24 Nov 2026 (El Diario, Abya Yala TV) |
| Outflow, gradual | 4% of the need for each 10 points of gap | Medinaceli's 2026 study, reported by El Deber on 21 Sep 2026: sales +2.6% for each USD 0.10 of gap |
| Outflow, with a threshold | Starts at 10, 20 or 30% | **Unknown, so a range is tested** |
| Largest outflow | 30% of the need | ANH director, Nov 2025, "not official data". The minister later said just under half |
| Recession | 5, 10 and 20% less diesel | IMF, Oct 2026: GDP −3.0% in 2026 and −1.5% in 2027. UDAPE (2025): diesel moves 1.56% for each 1% of GDP per person |

- The 30% fall in demand that YPFB's president reported after the subsidy ended is neither a smuggling share nor a price gap, and is not used as one.
- Fuel coming into Bolivia when it is the dearer country is not modelled, nor is the cost of policing the border.
- The recession lowers the need for diesel. Fewer dollars from exports are tested only through the dollar shortage.
- Forecasts use a simple straight-line rule fitted on other paths. A better forecaster could do somewhat better.

## Crises written by somebody else

The [form](../../../experiments/planning/crisis_form/) lists all 14 types of crisis, the columns to fill, the sizes already tested and the past crises already used. The rules, amounts and limits are
locked by commit `a43e5ab`. Every crisis in the form is run with every rule and amount, and all results are reported. The rules are not changed to pass them.

The test was run on 2026-12-23: [results](../unseen-crises/README.md). The owner has seen these results, so the test is independent of the author of the rules but not blind. A second reviewer would make it stronger.

## Limits and next steps

- The simulator is a copy of S11's with surroundings added; without them both give identical numbers (`EQUALS_S11`).
- No S01 to S11 code or evidence changed. S12 and later slices need the owner's go-ahead.
- Resume: the run above must give the ID `675dabfec8f18f89` while plan, inputs and code are unchanged.
