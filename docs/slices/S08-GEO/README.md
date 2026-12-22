# S08-GEO — External geopolitical stress laboratory

Status: **accepted with residuals**, see [ACCEPTANCE.md](ACCEPTANCE.md) (authorized 2026-12-22, "yes, proceed", with the dollar shortage as one of its linked
stresses). Contract in [R2 SLICES.md §S08-GEO](../../design/R2/SLICES.md), R2 §7.4 and §9.1a, and the
[stress catalogue](../../design/R2/GEO_SCENARIO_CATALOG.md); evaluations GEO-01 to GEO-12 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv).

Story: a risk analyst puts every pricing rule through the same outside crises (war, shipping, sanctions, refinery loss, a
recession, a shortage of dollars) and sees where each one stops protecting. **No event has a probability here.** The number of
cases that fail is not one either. No rule is ranked or recommended.

## Run it

```sh
uv sync --locked
uv run pytest tests/qualification/test_s08_geo.py                  # about 1.5 minutes, reduced plan
uv run python -m bdpl geo run                                      # full plan, about 4 minutes on 4 cores
uv run python -m bdpl geo case GS11_MID_6M --arm ADAPTIVE          # one case and one rule, month by month
uv run python -m bdpl geo commit FILE                              # reviewer: digest of a file of unseen cases
uv run python -m bdpl geo unseen FILE                              # run those cases once their digest is in the plan
uv run python experiments/s08_geo/make_inputs.py                   # regenerate the plan (deterministic)
```

Exit codes: `0` ok, `1` a run check failed, `2` invalid input, `3` run already recorded.

## What it builds

No S01–S08 file changes except the command line and the status record, so earlier evidence runs keep their IDs.

| Piece | Where | Notes |
|---|---|---|
| Events and plan | `geo/contracts.py`, `experiments/s08_geo/geo.json` | 12 families, 114 cases, 4 continuations, 13 overlays, 3 reverse-stress grids. `probability` exists only to be null. |
| Shock tape | `geo/shocks.py` | Fourteen channels, day by day. Direct and decomposed diesel never mix. Two events on one channel need a declared rule: same cause counts once, separate causes combine, anything else is refused. |
| Dollars | `geo/shocks.py` `reserve_path` | The central bank's liquid reserves lose the extra cost of dearer fuel plus any other outflow. Below a threshold they ration daily dollars. |
| Physical events | `geo/physical.py` | Each cargo gets a supplier, a route and a lane. Closures, delays, lost suppliers and defaults hit only those. Settled by the unmodified S03, S04 and S06 engines. |
| Overlays, reverse stress | `geo/experiment.py` | Events on top of the 10,000 ordinary S08 `BASE` paths, and grids of size by duration, with the S08 fast simulator. |
| Evidence | `geo/indicators.py` | What five past crises looked like; whether crude helps the diesel forecast. |
| Hand fixtures | `geo/arithmetic.py` | GEO-02 through the S02 engine, GEO-03 equivalence. |

## Acceptance mapping

| Eval | Requirement | Result (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| GEO-01 | Past windows with dated data; coverage and gaps; no causal claim | **PARTIAL** (research): diesel and crude for five windows. Freight, premium, volumes and routes were not found | `test_geo01_*` |
| GEO-02 | 25.2932 net, 29.0726… gross, BOB 4,939.83M gap | **PASS**, exact, in the S02 engine and in independent fractions | `test_geo02_*` |
| GEO-03 | Refinery shock with crude unchanged; both modes agree; duplicates refused | **PASS** | `test_geo03_*` |
| GEO-04 | Only mapped cargoes hit; litres conserved; shortage visible | **PASS** | `test_geo04_*` |
| GEO-05 | No ineligible cargo; missed deliveries and claims visible; no invented substitute | **PASS** | `test_geo05_*` |
| GEO-06 | Temporary, permanent, escalating; duration unknown to the rule | **PASS**: decisions are identical until the continuations differ | `test_geo06_*`, `test_demand_*`, `test_mid_month_*` |
| GEO-07 | Shared cause once, separate causes combined, ambiguity refused | **PASS** | `test_geo07_*` |
| GEO-08 | Basis failure, late payout, volume mismatch | **INTERFACE ONLY**: tapes carry the price a hedge settles on, with one worked example. The hedge itself is S09 | `test_geo08_*` |
| GEO-09 | No invented dollars; USD gap shown despite BOB on hand | **PASS** for imports. Hedge collateral is S09 | `test_geo09_*` |
| GEO-10 | Do outside indicators help, at matched origins? | **PARTIAL** (research): crude does not. The Geopolitical Risk index could not be downloaded | `test_geo10_*` |
| GEO-11 | No probability for unweighted sets; smallest tested breach; non-monotonic cells flagged | **PASS**. The robust frontier is S11 | `test_geo11_*` |
| GEO-12 | Reviewer's unseen cases | **MECHANISM ONLY**: commit and replay rehearsed. No unseen set exists yet | `test_geo12_*` |

## Assumptions to know before reading a number

- **The link from reserves to dollars for fuel is assumed.** The data show the level of liquid reserves, not how many dollars were
  sold for diesel each day. Here rationing starts at USD 400M, because reserves fell through that level in January 2023, when
  dollars became scarce, and sales stop at USD 50M. Three other mappings are run beside it.
- **In normal times inflows just cover needs**, and nobody reacts: no new debt, gold sale or import cut. A lasting rise in diesel
  therefore always ends in rationing.
- **The importer has no credit** (S08). Once it is short of BOB it may never catch up, so shortages last longer than they would
  with bank finance. This drives many of the "still short" results.
- **Suppliers, routes and shares are invented.** Nothing here says Bolivia imports through Hormuz, the Red Sea or any named corridor.
- Overlays add an event to paths resampled from 2006–2026, which already contain past crises. Read them as "one more crisis".
- The exchange rate and the outflow of dollars are separate settings of one event. The model does not derive one from the other.
- When dollars are rationed, the dearer rate and the shortage reach every rule alike. Extra stock in the overlays has no cost charged.
- A substitute's higher price falls on the importer: the fund pays the national reference cost.

## Questions for the reviewers (energy economist, logistics specialist, statistician)

1. Is USD 400M a sensible level for rationing to begin, and is a straight line down to 50M sensible?
2. Which suppliers and routes does the importer use, and in what shares? Contract or customs records would replace the invented map.
3. Are the severities wide enough? In 2022 and 2026 diesel roughly doubled; the largest single shock in
   the atlas lifts it by 60%, though the reverse-stress grid goes higher.
4. Will one of you write the unseen cases (GEO-12) before S11 selects anything?
