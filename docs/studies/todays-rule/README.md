# Today's price rule beside the fund

Two faults were found in the lab's own review of 2026-12-24, and the owner asked for both to be fixed before any outside review:

1. **The missing diesel.** "About 5% of the diesel is missing in ordinary years" rests on an assumed link between the central bank's reserves and the dollars importers can buy. That link had never been checked.
2. **Today's rule.** The price rule Bolivia uses now was not in the comparison.

**Results hold inside the assumed models. They are not probabilities for Bolivia, and this is not a policy recommendation.**

Run [`bed5fa7cb6ba09dd`](evidence/bed5fa7cb6ba09dd/TODAY.md): 6 rules, 4 readings of the dollar limit, 22 cases, 36 months, 5,000 new futures ("paths") each. The plan and its limits were
committed before it (`ac88139`); the trials are in [TUNING.md](../../../experiments/today/TUNING.md).

```sh
uv run python -m bdpl.today run                    # about 10 minutes on 4 cores
uv run pytest tests/qualification/test_today.py    # under a minute
```

## The answer

- **The fund still looks useful for a steadier price.** Against today's rule, the monthly limit of BOB 1.00 with BOB 3 billion has two thirds fewer sharp rises. It passes the limits set in advance in all 7 main cases and in 10 of the 15 crises.
- **The six-month average is better for planning and just misses on sharp rises.** It cuts them by 47% in ordinary years, and the limit was 50%.
- **The fund does not bring more diesel.** The missing share is nearly the same with today's rule and with the fund. Only in the crisis where the dollar rises 81% is it 1.6 points lower with the fund.
- **The size of the shortage is not known.** The same model gives from 0.6% to 30% in ordinary years, depending on how dollars are assumed to work. "5%" should not be published as a finding.

## Today's rule

The regulator (ANH) averages the last seven quotations of diesel, and changes the price when that average moves 5% or more from the one behind the current price
([ANH, 10 December 2026](https://www.reduno.com.bo/economia/anh-revela-como-se-calcula-el-precio-final-del-diesel-20261210185516)). There is no fund: the importer, YPFB, keeps or bears any difference.

With public Gulf prices the rule repeats the dates of the three price changes of December 2026 (quotations of the 3rd, 9th and 14th, in force a day later). With four quotations, as
[El Diario](https://www.eldiario.net/portal/2026/12/05/primero-100-luego-7-y-ahora-4-dias-para-modificar-el-precio-del-diesel/) reported, it does not. The run includes that version too, and it changes little.

Ordinary years. "Sharp rise": more than BOB 1 in a month. "Budget": how far the average price of the next six months lands from a good forecast, in 8 cases of 10.

| Rule | Sharp rises a year | Six-month budget | Average price | Fund misses a payment | Importer runs short of bolivianos |
|---|---:|---:|---:|---:|---:|
| Today's rule | 2.7 | -14 to +14% | 21.28 | no fund | 52% of paths |
| Limit of BOB 1.00 a month, valve, 3 billion | 0.9 | -10 to +10% | 21.64 | 0.04% | 28% |
| Six-month average, valve, 3 billion | 1.5 | -7 to +9% | 21.52 | 0.12% | 32% |
| Limit of BOB 1.00 a month, valve, 1 billion | 1.9 | -11 to +12% | 21.92 | 0.10% | 14% |

On real daily prices since 2006, with a fixed dollar, sharp rises are 2.3 a year with today's rule, 0.4 with the monthly limit and 1.0 with the average. Neither fund missed a payment in 209 (overlapping) three-year windows.

**What it costs.** Drivers pay BOB 0.36 a litre more on average with the monthly limit, and 0.24 with the average. Most of it is not lost. Today's rule leaves the importer about BOB 0.5 billion short of its costs over three years,
because the price reacts late and only outside the band. The fund's rules cover the cost and leave the fund at about 3.2 billion.

**Who gains in planning.** Only a buyer who uses a forecast made with the published rule, the cost and the state of the fund. One who simply assumes that today's price will stay gains almost nothing: -12 to +18% with today's rule and
with the monthly limit, -11 to +18% with the average. A fund meant to help farmers plan therefore needs a published price outlook.

**Where the monthly limit fails:** the 1973 embargo, the 1990 Gulf shock, Sri Lanka, and war with a dollar shock (the fund misses payments in too many paths), and lasting scarcity (too few rises avoided). A fund of 1 billion is not
enough in any case under the fitted link: it avoids too few sharp rises.

## The missing diesel

The assumed link was applied to the reserves of 2022 to 2025 and compared with what Bolivia spent on imported diesel. USD million a day; 2023 and 2024 were used to fit, the other two years were not.

| Reading | 2022 | 2023 (fit) | 2024 (fit) | 2025 | Missing in ordinary years | War and dollar shortage |
|---|---:|---:|---:|---:|---:|---:|
| **What Bolivia spent** | **5.7** | **5.0** | **4.7** | **5.1** | | |
| As in S11 | 7.0 | 5.2 | 3.5 | **1.9** | 4.9% | 10.2% |
| Same, but never below USD 4.5 million a day (fitted) | 7.0 | 5.5 | 4.6 | 4.6 | 4.9% | 9.9% |
| Always USD 4.9 million a day | 4.9 | 4.9 | 4.9 | 4.9 | 30% | 31% |
| Reserves never limit | 7.0 | 5.8 | 5.2 | 5.0 | 0.6% | 0.7% |

(Missing diesel with today's rule. With the fund it is at most 0.4 points lower in these cases.)

- **The link of S11 is wrong about 2025.** It allows 1.9 million a day; Bolivia spent 5.1. The fitted one repairs that.
- **The repair does not change the 5%.** The 5% comes from somewhere else: when diesel gets dearer, the model needs more dollars but gives the country no more income. Reserves run down and dollars are rationed. In the 27% of paths with
  dear diesel (above USD 1.30 a litre on average) 16% is missing; in the rest, 0.9%.
- **The past cannot tell which reading is right.** Three of the four come within 22% of every year, yet they give 0.6, 5 and 30%. Bolivia spent about the same each year whatever the reserves were. The dollar has floated since June 2026, so the past may not repeat either.
- **It matters little for choosing a rule.** Under all four readings the monthly limit passes in 6 or 7 of the 7 main cases, and in 9 or 10 of the 15 crises.

## What changes in the two open pull requests

**The dashboard (pull request 31)**

- The missing diesel "aun sin crisis" (about 5%), and all other shares of missing diesel, need to become ranges with the reason next to them. They must not be shown as findings.
- "Sin suavizar" is a monthly copy of the cost. It is not today's rule. The comparison should be with today's rule: 2.7 sharp rises a year, against 0.9 and 1.5.
- The start price of Bs 18.86 is of 30 November. From the prices of 22 December the order of the rules is the same: 2.4, 0.8 and 1.3 sharp rises, and 2.6% missing under the fitted link.

**The fund in dollars (pull request 32).** Its main cases were rerun with the four readings ([numbers](evidence/dollar_fund_links.json), made with [this script](../../../experiments/today/dollar_fund_links.py)). With the link of S11 they are the published ones.

| Monthly limit, 3 billion | As in S11 | Fitted | Always 4.9 million | Never limits |
|---|---:|---:|---:|---:|
| Ordinary years, missing: bolivianos / dollars from the BCB / new dollars | 5.1 / 5.1 / 4.4% | 5.1 / 5.1 / 4.4% | 30.7 / 28.8 / 28.8% | 0.8 / 0.7 / 0.7% |
| War and dollar shortage, missing: the same three | 10.3 / 10.5 / 8.9% | 10.0 / 10.1 / 8.7% | 31.7 / 29.9 / 29.9% | 0.7 / 0.7 / 0.7% |
| War and dollar shortage, some bill paid late: the same three | 44 / 53 / 29% | 2 / 2 / 2% | 4 / 4 / 4% | 2 / 2 / 2% |
| Sri Lanka, fund misses a payment: bolivianos / dollars from the BCB | 0.9 / 0.04% | 0.9 / 0.04% | 0.06 / 0% | 1.4 / 0.1% |
| War with a dollar shock, fund misses a payment: the same two | 1.4 / 0.1% | 1.4 / 0.1% | 0.8 / 0.9% | 2.3 / 0.3% |

- **Stands under three of the four readings:** a fund in dollars is much safer when the dollar jumps. It does not hold for that design if dollars are always scarce:
  in the war with a dollar shock 0.9% of paths miss a payment, as with bolivianos. The main reason is that the fund lends its dollars to the importer, and has too few left for its own payments. A fund that keeps them missed none in the
  four cases checked, without any refill ([numbers](evidence/dollar_fund_lending.json)). This was asked after the results were seen, so it is a lead for a proper test, not a finding. With the fitted link, keeping them changes little.
- **Depends on the reading:** "only new dollars reduce shortages". It holds with the first two. With the last two the limit does not look at the reserves, so the source makes no difference.
- **Should be withdrawn:** the late bills of 44, 29 and 53%. They come from the part of the link that 2025 contradicts.

The locked studies (S11, planning, unseen crises) were not edited. Their shortage figures carry the same caution, and so does their limit on supply.

## How it was done

- **Daily prices.** The accepted futures are monthly. Each month gets the day-to-day movement of the real month since 2006 whose change was most alike. Monthly means stay within a few percent.
- **Same simulator.** The daily version is a copy of the accepted one. With monthly costs and the old link it gives the same numbers, exactly. The valve is checked every 7 days, because costs now move daily.
- **Separate check.** A second program without shared code repeats prices, sales, purchases, debt and the fund's position day by day, for 5 rules, 2 cases and 3 links.
- **Limits, set before the run.** Against today's rule: at least 50% fewer sharp rises, a six-month budget range at least 3 points narrower, at most 0.5 points more missing diesel, and missed payments under 1% of paths with statistical margin (none in the real-history windows).

## What it cannot say

- Quotations are the public Gulf price. The regulator uses Argus, which is not public. The exchange rate, freight and import costs move once a month here, and Decree 5792 (18 December) lets the regulator update those costs inside the band. That is not modelled.
- Even where "reserves never limit", some futures ration dollars during exchange-rate stress, as in the earlier studies.
- Customs records what arrived, not what was paid that month. USD 394 million was owed to suppliers at the end of 2025, so some of the "spending" was credit.
- The 15 crises had been seen. They are no longer an unseen test. Author and checker are the same, Claude, so this is not the independent review.
