# S13 — Dashboard in Spanish and evidence export

Status: **accepted with residuals** on 2026-12-25 ([record](ACCEPTANCE.md)). Contract in [R2 SLICES.md §S13](../../design/R2/SLICES.md) and
[R2 §11.2](../../design/R2/DESIGN_PROPOSAL_R2.md); evaluations E71 to E75 in the [consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Story: somebody who reads Spanish and does not write code can compare the pricing rules, see when they fail, plan a purchase, try a
crisis of their own and take the evidence away. **It shows model results, not probabilities for Bolivia, and recommends no rule.** The six-month
average and the cap of BOB 1 a month stand side by side, because the owner keeps both for now.

## Run it

```sh
uv sync --locked
uv run python -m bdpl ui serve                     # http://127.0.0.1:8713/, with scenarios
uv run python -m bdpl ui build --out panel.html    # the same page as one read-only file, no server
uv run python -m bdpl ui scenario escenario.json   # repeat a scenario downloaded from the page

uv run pytest tests/qualification/test_s13_dashboard.py
uv sync --locked --group ui && uv run playwright install chromium && uv run pytest tests/ui
```

Exit codes: `0` ok, `2` invalid input or missing evidence, `3` the output file already exists.

## What it shows

The page is written for somebody who knows nothing about the project, after the owner's first review (2026-12-24: impressive numbers, but a stakeholder
"would not understand a thing"). It opens with a story. Tables and tools come after it.

| Section | For whom | What it does |
|---|---|---|
| La historia | Anybody | Eight short chapters: the problem, what a litre is made of (with sliders), the fund, a crisis step by step, planning, what the fund cannot do, the two rules, how sure this is |
| Las fórmulas | Who wants the arithmetic | Nine formulas in words (the last is today's rule), each with an example in bolivianos, the symbols of DS 5716, and a twelve-month account to try |
| Cómo se hizo | Who doubts it | How the futures were made, the two tests, ten studies with question, method and result, every assumption with its source, gaps, glossary |
| Explorar | Who wants more | The five tools below |
| Evidencia | Reviewers | Runs, digests, downloads |

Corrected on 2026-12-24 with the [study of today's rule](../../studies/todays-rule/README.md):

- **Missing diesel is a range.** The same model gives 0.5%, 5% or 28% in ordinary years, by how many dollars are assumed. The page shows the three with the reason, and a range for each crisis.
  Where only one reading was run ("Comparar", in bolivianos), it shows the difference from the best rule, not a level. The scenarios and "Otros estudios" say that they use one assumption.
- **Both rules stand beside today's rule**, not beside a monthly copy of the cost.
- **The price in force is dated** (BOB 17.18 since 24 December) and is the default for a budget. The breakdown and the simulations still start from 30 November, and the page says so. The check with the prices of 22 December is on the page.

Switched on 2026-12-25 to the [fund held in dollars](../../studies/dollar-fund/README.md), approved by the owner that day. USD 255 million come once from the central bank's own reserves:

- **The story, formulas, crises, budgets and live scenarios use the fund in dollars.** The central bank changes the fund's bolivianos and gives no money. The fund in bolivianos stays beside it as a comparison.
- **The added protection is shown with its limit.** It holds in three of the four readings of how dollars are rationed. If dollars are always scarce there is none.
- **Figures that exist only for the fund in bolivianos are labelled so, never carried over.** They are the other 12 rules and the supply test.
- The comparison with today's rule, the ranges of missing diesel and the budgets in a crisis come from the [same comparison made in dollars](../../studies/todays-rule-dollar/README.md).
  The month-by-month chart of missing diesel was removed, because the dollar study did not record it.
- The withdrawn shares of late supplier bills are not on the page.

Coverage of the R2 workflows:

| R2 §11.2 workflow | Section | Notes |
|---|---|---|
| 1 Executive overview | La historia | Two proposals, cost breakdown of the reported price with its date, what the fund cannot fix |
| 2 Policy studio | Comparar, Probar un escenario | 14 recorded rules, a cap of one's own, fund size, largest charge |
| 3 Risk lab | Probar un escenario | Up to three events on the 5,000 recorded paths; bands of eight in ten |
| 3a Stress atlas | Crisis, Otros estudios | 15 crises month by month; war and dollar shortage from S08-GEO |
| 4 Fund, dollars, supply | Crisis | Dollars in the fund and bolivianos waiting to be changed, month by month; missed payments, debt, and a range for litres not served |
| 5 Forecast | Planificar, Otros estudios | Budget 3, 6 and 12 months ahead; S07 forecast errors |
| 6 Purchasing, taxes, support | Otros estudios | S10 tables, S09 hedges |
| 7 Frontier | Comparar | Every rule and fund size, failures included, and a plain message when none passes |
| 8 Evidence | Evidencia | Run IDs, digests, data status, blocked replicas, gaps, glossary, downloads |

## How it is built

- `ui/evidence.py` copies numbers from recorded runs into one bundle, after checking each run against its `SHA256SUMS`. A missing or altered file
  stops the page. The bundle's ID is a digest of its content, and every view and download carries it.
- `ui/scenario.py` runs a scenario on the locked simulator of the [dollar fund study](../../studies/dollar-fund/README.md), with its paths and seeds. It has no corridor rule, so 13 of the 14 rules can be asked for. A recorded crisis asked for again gives
  the recorded numbers (the run rounds them to nine digits). Results are marked exploratory.
- `ui/page/` is one page of plain HTML, CSS and JavaScript with no library and no outside request. The story, formulas and methods are in `relato.js`.
  Results are only formatted. Three things are calculated in the page: the price of a litre, budgets, and the twelve-month account. The last is a simplified teaching
  example and says so; a test repeats the litre and the account with separate code.
- The price history and the changes in averaging come from the press, with links. They are the only figures not taken from a recorded run or plan, apart from the sources of the assumptions.
- `ui/server.py` uses Python's standard library. See [SECURITY.md](SECURITY.md).

This settles D08 with fewer parts than the candidate (Dash or Bokeh): no runtime dependency was added, and the same page works with and without a server.
No S01 to S11 or study engine file changed, so their run IDs hold.

## Acceptance mapping

| Eval | Requirement | Result | Tests |
|---|---|---|---|
| E71 | Same run ID in every view and download | **PASS** | `test_e71_*` |
| E72 | Negative charge, wrong exchange rate, missing sources | **PASS**: a message by field, the old result is removed, nothing is corrected silently | `test_e72_*` |
| E73 | Failures, proxies and warnings visible; Spanish; keyboard | **PASS** on automated checks. The owner reviewed the page on 2026-12-24, before the corrections and the switch above | `test_e73_*`, `test_the_*`, `test_missing_*` |
| E74 | No formula, path or oversized run; no restricted data | **PASS** | `test_e74_*` |
| E75 | Downloads match the engine and can be repeated | **PASS** | `test_e75_*` |

## Known limits

- A scenario says whether the fund pays, not whether the rule "supplies". That limit was only set for the fund in bolivianos.
- The 15 crises had already been seen when the fund in dollars was designed.
- A scenario takes a few seconds per rule and cannot be cancelled. One runs at a time.
- Seeds and paths cannot be changed from the page. Lost cargoes are ordered again after five days, as in the locked simulator; the page says so.
- "Otros estudios" comes from earlier simulators with other assumptions. The page warns against comparing those figures with the rest.
- Not checked with a screen reader or by a person who had not seen the project.
