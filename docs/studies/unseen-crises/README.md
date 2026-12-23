# The rules against crises they had never seen

On 2026-12-23 the owner uploaded 15 crises (17 events), after the rules, amounts and limits were locked in [the planning study](../planning/README.md) (run `675dabfec8f18f89`).
Every crisis was run with all 14 rules and 7 amounts, on the same 5,000 paths. No rule, amount or limit was changed. **Results hold inside the assumed models. They are not probabilities for Bolivia.**

```sh
uv run python experiments/planning/unseen/make_evidence.py OUT_FOLDER     # about 12 minutes on 4 cores
uv run python -m bdpl.planning unseen experiments/planning/unseen/crises.csv   # the locked test alone
```

Files: [the crises](../../../experiments/planning/unseen/crises.csv), [all results](evidence/results.json). The owner's research notes are private and not included; the hash of the uploaded form is in the results.

## Verdict

**No rule passes all 15 at BOB 3 billion.** With the safety valve, most pass 12. Without it, none passes any.

| Crises passed, of 15 | 0.5 bn | 1 bn | 1.5 bn | 2 bn | 3 bn | 4 bn | 6 bn |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cap 1.00 + valve | 11 | 12 | 12 | 12 | **12** | 12 | 9 |
| Six-month average + valve | 11 | 12 | 12 | 12 | **11** | 10 | 8 |
| Cap 0.60 + valve | 11 | 12 | 12 | 12 | **12** | 15 | 10 |
| Cap 0.30 + valve | 11 | 12 | 12 | 12 | **13** | 15 | 10 |
| Fixed caps and pass-through without the valve | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

At 4 billion the caps of 0.60 and 0.30 pass all 15, but both fail the supply limit by a little in the planning study's double crisis. No rule and amount passes both sets.
At 6 billion the fund nearly always pays, but shortages pass the limit: a lower price for longer uses more scarce dollars.

## When it breaks, and what happens

"Breaks" means that the fund owes more than BOB 10 million past its due date. The limit is 1% of paths, with statistical margin. At 3 billion:

| Crisis | Cap 1.00 | Six-month average | Cap 0.60 | First missed payment | Typical length | Typical amount owed |
|---|---:|---:|---:|---|---|---|
| 1973 oil embargo: crude +207%, permanent | 1.2% | 1.3% | 1.2% | The month it starts | 17 to 18 days | BOB 90 million |
| Sri Lanka: dollar +81%, permanent | 0.9% | 1.2% | 0.8% | Mostly 16 to 19 months after the start | 2 months | BOB 200 to 270 million |
| War and dollar shock: crude +75%, dollar +60% | 1.4% | 1.9% | 1.8% | The month it starts | 40 days | BOB 170 to 280 million |

- **Why.** The cost jumps in one month, and the price follows only after 7 days' notice and at most to cost plus BOB 1. Until then the fund pays the gap: about half of the 3 billion goes in the first month.
- **After.** Nearly every broken path pays its debt. At most 0.2% still owe at the end of the three years, and no later loan is used.
- **The fourth miss.** In the 1990 Gulf shock the six-month average pays, but shortages are 6.92% against a limit of 6.85%.

**The fund survives because the price moves, not because it absorbs the crisis.** At 3 billion and the cap of 1.00, typical path. Without any crisis the highest price of the three years is about 27.

| Crisis | Pump price before → highest | Diesel not supplied, three years | Without the crisis |
|---|---|---:|---:|
| 1973 oil embargo | 18.9 → 53 | 28% | 5% |
| Lasting scarcity (+65% for good) | 18.9 → 41 | 20% | 5% |
| War and dollar shock | 18.9 → 54 | 16% | 5% |
| 1979 Iran | 18.9 → 36 | 12% | 5% |
| Sri Lanka | 18.9 → 49 | 4% | 5% |
| 1990 Gulf | 18.9 → 34 | 7% | 5% |

The shortages come from dollars, not from the fund: the fund holds bolivianos. In the lasting shocks there are too few dollars for the dearer cargoes.

**Coming down again.** After the 1990 shock the world price is back in month 20. The six-month average is down to BOB 20.5 seven months later. The caps also slow falls: at the end of the three years the price is still 23.5 with the cap of 1.00 and 25.8 with 0.60, against a cost of about 21.
The fund ends with 5.0, 8.5 and 12.8 billion. The average price paid is 23.2, 24.6 and 25.5.

## Cargoes lost: the locked test is too mild

The simulator orders a lost cargo again five days later. The author of the crises meant that nothing replaces it. In the locked run the 35% export ban therefore changes nothing, and that pass proves little.
A second run, outside the test, changes one line so that the closed share cannot be made up while it is closed:

| Diesel not supplied, cap of 1.00, 3 billion | Without the crisis | Locked test | Nothing replaced |
|---|---:|---:|---:|
| Border closure, half of the cargoes for 5 months | 5.3% | 6.9% | 9.1% |
| Export ban, 35% for 4 months | 5.3% | 5.3% | 7.1% |
| Two shocks, the second with 40% lost for 3 months | 5.3% | 5.9% | 7.2% |

The verdict is the same: the fund pays and the same rules pass. No pricing rule brings the missing fuel.

## Limits

- "Supplies" compares a rule with the best rule in the same crisis. Passing does not mean that there is enough diesel.
- The dollar rate of Sri Lanka is entered without a loss of dollars, as its author chose. The model then shows fewer shortages than usual, because a dearer price lowers demand. A real currency crisis would also take dollars away.
- Month 1 of the form is the month after the launch, so the lasting scarcity begins one month in.
- The 1973 and 1979 figures are crude prices, the 1986 and 1990 ones heating oil and the 2005 one pump diesel in the United States. The percentages were recalculated from the figures given; the sources themselves were not checked again.
- The owner had seen the planning results before choosing the crises. The test is independent of the author of the rules, not blind.
- These crises are now seen. Choosing another rule because of them needs new crises to test it.
- Upward jumps in fuel need, such as a harvest, are not covered.
