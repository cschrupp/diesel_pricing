# Storage and refill timing study

Status: **candidate, awaiting merge**. Asked for by the owner on 2026-12-23, to run before S11. It is an addition, not one of the
16 design slices.

Questions: what would good traders be worth, what would more tanks do, how much storage does Bolivia have, what would more cost, and
how much is enough? **Every share below is conditional on an assumed model and event. None is a probability for Bolivia.**

## Run it

```sh
uv sync --locked
uv run pytest tests/qualification/test_storage.py     # under half a minute, reduced plan
uv run python -m bdpl.storage                         # full plan, about 3 minutes on 4 cores
uv run python experiments/storage/make_inputs.py      # regenerate the plan (deterministic)
```

It has its own command so that files shared with S09 and S10 stay untouched. No accepted file changes, so earlier run IDs hold.

## Answers

Evidence: [`e08071e95f921d92`](evidence/e08071e95f921d92/STORAGE.md), 10,000 paths of 36 months, full pass-through unless stated.

1. **Traders.** With 30 days of stock, a trader who knew every future price would save BOB 0.12 a litre on real 2007 to 2026 prices and
   0.25 on the simulated ones. That is a ceiling. The simple rule "fill when diesel is 5% below its 12-month average" lost money against
   holding ten days in all three price sets (0.02 to 0.05 a litre).
2. **Tanks.** In a war with a dollar shortage, going from 5 to 10 days cuts litres not served from 17.3% to 16.1%. Going from 10 to 30 cuts
   them to 15.0%, and 90 days to 13.8%. The crisis lasts six months, so stock only delays the shortage. It also uses the same scarce dollars.
3. **Orders matter more.** S08 orders a fixed volume and never cancels, so unpaid orders pile up and later cargoes wait behind them.
   With orders that only replace what was sold, the same crisis leaves 17.7% unserved, not 43.0%, with ten days of stock and nothing else changed.
   For 30 days it is 15.1%, not 24.2%. **The S08-GEO and S10 statement that 30 days of stock nearly halves the shortage depends on that order
   schedule.** Under capped pump prices the order habit matters less and stock matters more.
4. **Size.** Ten days costs least per litre kept (USD 0.23) and needs no new tanks. The step to 15 costs 0.63, to 20 about 0.97, and beyond
   20 about 1.4 to 1.5, whatever the size. So 15 to 20 days is a sensible base. More pays only if a litre not served does more
   than about USD 1.5 of harm **and** shortages also happen in ordinary years. In that case the best size is the largest tested, 90 days.

The central case fixed beforehand (one crisis every 10 years, USD 2 of harm a litre) gives 15 days if only crises count and 90 if
the shortages of ordinary simulated years count too. No single best size follows from the data held.

## Pass rule fixed before the full run

A timing rule replaces "keep the tanks full" only if it is cheaper under two price models and loses at most 0.5 points more litres in every scenario.

| Rule | Result |
|---|---|
| Buy when cheap | **Rejected**: dearer under the base price model |
| Add stock only while dollars are plentiful | **Rejected**: it acts exactly like full tanks, because they fill before dollars get scarce |
| Small stock, fill at the first sign of scarce dollars | **Passes**: saves USD 2.9M a year (2.6 to 3.3) and loses 0.05 to 0.23 points more litres |
| Cheap or early warning | **Passes**: saves USD 0.6M a year (0.3 to 0.9), loses up to 0.16 points |

In ordinary years the warning rule saves about USD 1 for each extra litre it leaves unserved. If a litre is worth more than that, full tanks are better.

## Storage and costs used

| Item | Value | Source |
|---|---|---|
| Diesel tanks in operation | 85,289 m³ | Sum of the tank list of [YPFB Logística](https://www.ypfblogistica.com.bo/operaciones), read 2026-12-22 |
| Added at Senkata in 2023 | 20,000 m³ diesel | [Infodiez, 11 July 2023](https://www.infodiez.com/proyecto-ica-de-senkata-consolida-10-dias-de-autonomia-para-diesel-y-gasolina/). Not in the list above as far as can be seen; to be confirmed |
| Building cost | USD 324/m³ | Same project: USD 11.65M for 36,000 m³ of diesel and gasoline tanks |
| Low building cost | USD 150/m³ | Near the top of the [IEA range](https://iea.blob.core.windows.net/assets/661e43e8-38df-4df0-a5ce-0af753696e40/Insights_Series_2018_Costs_and_Benefits_of_Emergency_Stockholding.pdf) for very large terminals, EUR 110 to 150 |
| Stock today | more than five days | [YPFB statement, 19 December 2026](https://prensamercosur.org/2026/12/19/bolivia-ypfb-sostiene-el-abastecimiento-de-diesel-con-reservas-mientras-se-retrasan-cargas-en-puertos-chilenos/) |

S10's BOB 2.2 billion is **only the fuel** for 20 more days. Tank use is a yearly fee in its price; building tanks is not in it.
From today's 5 days, a 30-day reserve needs USD 232M of fuel and about USD 45M of new tanks (21 to 70).

## Method

- `storage/kernel.py` follows the S08 simulator line by line and adds stock decisions. With S08's own order schedule it gives the same prices, litres
  and money every day, for all eight pump price rules on 400 paths.
- A separate stock account pays for extra fuel. The dollars come from the same reserves and daily limit as all other fuel; S10 took them from outside.
- A reserve of K days needs tanks for K + 5 days, because cargoes come every five days.
- `storage/planner.py` finds the best possible trades by dynamic programming. It is checked against brute force.
- `tests/qualification/storage_oracle.py` settles one path in plain Python without the package, for five rule and size combinations.
- Crises start in month 3, 9, 15 or 21, a quarter of the paths each.

## Limits

- Demand is 7 million litres a day, as in earlier slices. YPFB reports dispatching 5.7. At that rate the same tanks hold about a quarter more days.
- Tanks are treated as one national pool that is fully usable. Real tanks sit in 16 plants, and some fuel always stays at the bottom.
- New tanks are available from the first day. Building them would take years.
- The harm of a litre not served and how often crises come are stated, not estimated.
- The planner knows prices and dollar limits but not the importer's boliviano problems, so it is a ceiling for trading, not for supply.
- The link from reserves to dollars for fuel is assumed, as in S08-GEO.
- Trial runs of 2,500 paths were seen before the plan was fixed. The 90-day size and the exclusion of price gains from the size choice were
  added after them, before the full run. Refill thresholds and pass rules did not change. The trial runs are not kept.

## Questions for reviewers

1. Does the importer cancel or shrink orders it cannot pay for? This changes results more than any tank size.
2. How much of the listed capacity is usable, and are the new Senkata tanks in service?
3. What harm does a missing litre do, for example at harvest?
