# S13 — Dashboard in Spanish and evidence export

Status: **candidate, waiting for the owner's UI review** (started by the owner on 2026-12-24). Contract in [R2 SLICES.md §S13](../../design/R2/SLICES.md) and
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

| R2 §11.2 workflow | Section | Notes |
|---|---|---|
| 1 Executive overview | Resumen | Two proposals, cost breakdown of the reported price with its date, a proxy reference, what the fund cannot fix |
| 2 Policy studio | Comparar, Probar un escenario | 14 recorded rules, a cap of one's own, fund size, largest charge |
| 3 Risk lab | Probar un escenario | Up to three events on the 5,000 recorded paths; bands of eight in ten |
| 3a Stress atlas | Crisis, Otros estudios | 15 crises month by month; war and dollar shortage from S08-GEO |
| 4 Fund, dollars, supply | Crisis | Fund balance, missed payments, debt and litres not served, month by month |
| 5 Forecast | Planificar, Otros estudios | Budget 3, 6 and 12 months ahead; S07 forecast errors |
| 6 Purchasing, taxes, support | Otros estudios | S10 tables, S09 hedges |
| 7 Frontier | Comparar | Every rule and fund size, failures included, and a plain message when none passes |
| 8 Evidence | Evidencia | Run IDs, digests, data status, blocked replicas, gaps, glossary, downloads |

## How it is built

- `ui/evidence.py` copies numbers from recorded runs into one bundle, after checking each run against its `SHA256SUMS`. A missing or altered file
  stops the page. The bundle's ID is a digest of its content, and every view and download carries it.
- `ui/scenario.py` runs a scenario on the locked simulator of the [planning study](../../studies/planning/README.md), with its paths and seeds. A recorded crisis asked for again gives
  the recorded numbers exactly. Results are marked exploratory.
- `ui/page/` is one page of plain HTML, CSS and JavaScript with no library and no outside request. It formats and divides; it does no science.
- `ui/server.py` uses Python's standard library. See [SECURITY.md](SECURITY.md).

This settles D08 with fewer parts than the candidate (Dash or Bokeh): no runtime dependency was added, and the same page works with and without a server.
No S01 to S11 engine file changed, so their run IDs hold.

## Acceptance mapping

| Eval | Requirement | Result | Tests |
|---|---|---|---|
| E71 | Same run ID in every view and download | **PASS** | `test_e71_*` |
| E72 | Negative charge, wrong exchange rate, missing sources | **PASS**: a message by field, the old result is removed, nothing is corrected silently | `test_e72_*` |
| E73 | Failures, proxies and warnings visible; Spanish; keyboard | **PASS** on automated checks. **Open:** the owner's review | `test_e73_*` |
| E74 | No formula, path or oversized run; no restricted data | **PASS** | `test_e74_*` |
| E75 | Downloads match the engine and can be repeated | **PASS** | `test_e75_*` |

## Known limits

- A scenario says whether the fund pays, not whether the rule "supplies": that limit compares all 14 rules and 7 amounts.
- A scenario takes a few seconds per rule and cannot be cancelled. One runs at a time.
- Seeds and paths cannot be changed from the page. Lost cargoes are ordered again after five days, as in the locked simulator; the page says so.
- "Otros estudios" comes from earlier simulators with other assumptions. The page warns against comparing those figures with the rest.
- Not checked with a screen reader or by a person who had not seen the project.
