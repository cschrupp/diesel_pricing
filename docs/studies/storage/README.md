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

Evidence: [`823f0a2620fd6af2`](evidence/823f0a2620fd6af2/STORAGE.md), 10,000 paths of 36 months, full pass-through unless stated.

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

## Suppliers' credit limit

Added on 2026-12-23 after the owner pointed to the contracts with Vitol and Trafigura. Suppliers ship on credit up to a limit, bills fall due after
120 days, and an order that does not fit is refused. War and dollar shortage, full pass-through, litres not served:

| USD 500M limit | 10 days, fixed orders | 10 days, replace what was sold | 30 days, fixed orders | 30 days, replace what was sold |
|---|---:|---:|---:|---:|
| Line empty in normal times | 12.5% | 12.4% | 10.9% | 10.8% |
| Half used | 14.5% | 14.4% | 12.7% | 12.4% |
| Full | 17.4% | 17.5% | 15.3% | 15.3% |
| No credit, unpaid orders wait (S08) | 43.0% | 17.7% | 24.2% | 15.1% |

- **With a limit, the order habit stops mattering**: the pile-up of unpaid orders cannot happen. The 43% of S08-GEO and S10 needs orders that wait without
  limit, which the press reports contradict. For S11 a credit line with a limit is the better assumption.
- **A full line gives no cushion.** It does no better than paying before shipping. An empty one covers about 50 days of imports.
- **The empty line is not free.** Paying down USD 500M takes dollars from reserves of USD 776M. The model starts with the line empty and
  does not charge for that, so the rows compare situations, not choices.
- **Late bills are the danger.** With USD 800M owed, and suppliers that stop everything while any bill is overdue, 78% is not served, against 17% if they keep
  shipping. This is a harsh reading of an unknown contract term.

What is known, from the press and YPFB's accounts; no contract was seen:

| Fact | Source |
|---|---|
| Revolving line of USD 500M from Trafigura. Some tenders missed because it was in use. No gasoline from Trafigura since 2022 | [El Deber, 17 November 2026](https://eldeber.com.bo/economia/credito-us-500-millones-trafigura-respalda-abastecimiento-diesel_1794944005) |
| "At least" USD 500M | [Visión 360, 2 December 2026](https://www.vision360.bo/noticias/2026/12/02/79910-velasco-acusa-al-gobierno-de-estar-amarrado-a-trafigura-ejecutivo-responde-que-debe-pagar-deudas-para-diversificar-proveedores) |
| Just over USD 500M owed to Vitol and Trafigura in June, paid at 120 days | [eju.tv, June 2026](https://eju.tv/2026/06/vitol-y-trafigura-entregan-combustibles-a-credito-a-bolivia-la-deuda-llega-a-mas-de-us-500-millones/) |
| Close to USD 800M owed to both in August, according to YPFB's president | [El Post, 31 August 2026](https://elpost.com.bo/2026/08/31/las-deudas-de-ypfb-alcanzan-a-toda-la-cadena-de-combustibles/) |
| Up to USD 1,056M owed in August according to the hydrocarbons minister: Vitol 583 (462 from 2025), Trafigura 473 (289 from 2025) | [Nueva Presencia, 28 August 2026](https://nuevapresencia.com/ypfb-acumula-deuda-de-us-1-056-millones-con-vitol-y-trafigura/) |
| Owed at 31 December 2025: Vitol 177, Trafigura 217 (two companies), in USD million | [YPFB, notes to the 2025 accounts, note 13.2](https://www.ypfb.gob.bo/sites/default/files/2026-07/12.%20YPFB%20NOTAS%20A%20LOS%20ESTADOS%20FINANCIEROS%202025.pdf) |

The debt figures cover gasoline, diesel and crude, and differ between sources. They are amounts owed, not limits. The diesel share is not known yet.
**How full the line is remains unknown.** Trafigura's line would be about 95% used on the minister's August figure, and about 43% on the balance in YPFB's
accounts at the end of 2025. The minister's amounts "from 2025" (751 together) are also far above that balance (394), so his total may count purchases and
not only unpaid bills. For the same reason it does not show that suppliers kept shipping while bills were late. Read the results as a range, from 12% not
served with an empty line to 17% with a full one. The 17% holds at every limit tested (300 to 800) if suppliers keep shipping.

No limit for Vitol was found. The interest or premium on this credit is not modelled.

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
- `tests/qualification/storage_oracle.py` settles one path in plain Python without the package, for five rule and size combinations and twelve credit cases.
- Crises start in month 3, 9, 15 or 21, a quarter of the paths each.

## Limits

- Demand is 7 million litres a day, as in earlier slices. YPFB reports dispatching 5.7. At that rate the same tanks hold about a quarter more days.
- Tanks are treated as one national pool that is fully usable. Real tanks sit in 16 plants, and some fuel always stays at the bottom.
- New tanks are available from the first day. Building them would take years.
- The harm of a litre not served and how often crises come are stated, not estimated.
- The planner knows prices and dollar limits but not the importer's boliviano problems, so it is a ceiling for trading, not for supply.
- The link from reserves to dollars for fuel is assumed, as in S08-GEO.
- An earlier full run, `e08071e95f921d92` (in the branch history), had no credit part. All its other results are identical here.
- Trial runs of 2,500 paths were seen before the plan was fixed. The 90-day size and the exclusion of price gains from the size choice were
  added after them, before the full run. Refill thresholds and pass rules did not change. The trial runs are not kept.

## Questions for reviewers

1. What are the credit limits of Vitol and Trafigura, how much is in use for diesel, and what happens when a bill is late?
2. How much of the listed capacity is usable, and are the new Senkata tanks in service?
3. What harm does a missing litre do, for example at harvest?
