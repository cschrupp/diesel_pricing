# S02 — Auditable economic price

Status: **accepted by the owner with explicit residuals on 2026-12-19** ([record](ACCEPTANCE.md)). Contract in
[R2 SLICES.md §S02](../../design/R2/SLICES.md) and R2 §4.1; evaluations E09–E14 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); decision D02 in the
[G0 record](../../design/G0/G0_REVIEW.md).

Stop rule honoured: an unverified tax interpretation labels the result `SCENARIO`. No tax
amount, legal rounding sequence or exchange rate is invented; absent ones are named.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_pricing_*.py tests/qualification/test_s02_price.py
uv run python -m bdpl price worksheet                  # experiments/s02/worksheet.json -> experiments/runs/s02/<run_id>/
uv run python -m bdpl price sheet experiments/s02/sheets/gov_2026_11_30.json   # one sheet, JSON on stdout
uv run python -m bdpl price worksheet --dry-run        # full report on stdout, nothing written
```

Exit codes: `0` ok, `2` invalid input or a sheet that cannot be priced honestly (double count,
inverted FX, missing observation, false legal claim), `3` custody error (run already recorded,
catalogue digest mismatch).

## What it builds

| Piece | Where | Notes |
|---|---|---|
| Contracts | `src/bdpl/pricing/contracts.py` | `Unit` (USD/L, USD/gal, USD/m3, BOB/L, BOB/m3 only), `FxRate` (BOB/USD only; `REFERENCE` vs `EXECUTABLE`; USD/BOB rejected unless mapped explicitly), `CostComponent` (category, currency, evidence class, source, `includes`, `excluded_reason`, optional S01 `ObservationRef`), `TaxRuleVersion` (VAT, IEHD placeholder with legal status and VAT-base position, `RoundingRule`), `CostSheet` (basis `IMPORT_PARITY` / `ACTUAL_LOT` / `REPORTED_BREAKDOWN`), `ActualCostBook` (lots, domestic supply, losses; volume conservation enforced). |
| Pricing service | `src/bdpl/pricing/engine.py` | `calculate_reference`: every line to BOB/L in `Decimal` (precision 50, no intermediate rounding), net → IEHD → VAT (inclusive, VAT = rate × gross) → gross. `weighted_actual_cost`: C_mix = (Σ Q_i C_i + Q_dom C_dom) / Q_delivered. `shock`: USD benchmark × (1+c), FX × (1+f), BOB lines untouched. `compare`: side by side only under the same tax rule and FX. |
| Double counting (E12) | `check_double_counting` | A category embedded in one line (`includes`) cannot be charged again by another line; a zero line with `excluded_reason` is how an embedded cost is shown. An executable rate that embeds the spread cannot be combined with an `FX_SPREAD` charge. |
| Claim labels | `Claim` | Weakest input wins: `EXACT` > `PROXY` > `REPORTED` > `SCENARIO` > `SYNTHETIC`. A tax rule that is not `VERIFIED` caps the result at `SCENARIO`. `input_claim` shows the cost-line evidence before the tax cap. |
| Legal gate (E14) | `legal_gate` | A `VERIFIED` tax rule or `authoritative` rounding must cite S01 registry instruments that are `ARCHIVED`, have a verified effective date and are in force on the sheet date; otherwise pricing fails rather than claim it. Today every instrument is `REFERENCED` or `REPORTED_ONLY`, so no rounding is authoritative. |
| Rounding (E14) | `RoundingStatus` | `AUTHORITATIVE` only through the gate. Otherwise `ASSUMED` (displayed, labelled), or `BLOCKED_TIE` when HALF_UP / HALF_EVEN / HALF_DOWN disagree: the rounded price is withheld and all candidates are reported. |
| Worksheet (Out) | `src/bdpl/pricing/worksheet.py`, `bdpl price` | Waterfall, source-to-component table, standardized comparison, shocks, weighted mix and parity-versus-actual. `report.json` (exact decimals as strings), `WORKSHEET.md`, `SHA256SUMS` in a digest-named directory, never overwritten. Run ID = plan, input file digests, `bdpl.pricing` source, cited instruments and the S01 observations actually used. |
| Inputs | `experiments/s02/` | Plan `worksheet.json`; sheets for the government breakdown, the governor's proposal (margins 0.40 and 0.90), the R2 USD 100/m3 what-if, an import-parity proxy whose benchmark is resolved from the S01 fixture (EIA Gulf Coast Aug 2026, `PROXY`), and synthetic sheets/books for shocks and mix. |

## Acceptance mapping

| Eval | Requirement | Result in evidence run `b1564d6649806ecc` | Tests |
|---|---|---|---|
| E09 | 16.41 / 0.87 = 18.8620689655…; 18.86 under assumed tax | **PASS**: net 16.41, gross 18.8620689655, rounded 18.86 (`ASSUMED`), claim `SCENARIO` (inputs `REPORTED`) | `test_e09_*` (unit, qualification) |
| E10 | 11.32+1.67+1.83+0.08 + 0.40/0.90 → 15.30–15.80 net; 17.5862–18.1609 gross | **PASS**, plus R2 §2.3 checks: midpoint gap 0.9885, VAT on 15.55 = 2.3236, benchmark shares 61.9 / 71.1 / 71.6–74.0 % | `test_e10_*` |
| E11 | USD/gal, USD/m3, BOB/USD; inverse FX rejected or mapped | **PASS**: 1 gal = 3.785411784 L, 1 m3 = 1000 L; FX applied to USD lines only; USD/BOB rejected unless `map_inverse=True` (disclosed in reasons); a BOB/USD rate < 1 is rejected as inverted. R2 what-if (premium and freight USD 100/m3 each at 11.75) = 17.45 | `test_e11_*`, `test_gallon_benchmark_conversion`, `test_cli_sheet_and_invalid_inputs` |
| E12 | Premium including freight / FX spread: reject or explicit exclusion; independent sum | **PASS**: double counts rejected with the offending pair named; explicit zero exclusion accepted; Σ lines = Σ categories = net | `test_e12_*` |
| E13 | Commodity +30 %, FX +20 %, local unchanged → benchmark +56 %; total separate; mix conserved | **PASS**: benchmark +56.0000 %, USD premium/freight +20 %, BOB lines 0 %, net +44.30 % (synthetic). Σ Q_i C_i + Q_dom C_dom = C_mix × Q_delivered exactly; losses raise unit cost | `test_e13_*` |
| E14 | Tie, missing IEHD, exact/proxy legal fixture | **BLOCKED as designed**: no authoritative rule exists (DS 5716 not archived), so every sheet is `ASSUMED`; a tie (gross 18.865) is `BLOCKED_TIE`; missing IEHD is reported on every sheet; an authoritative rule passes only with an archived, in-force synthetic instrument | `test_e14_*`, `test_exact_claim_only_with_observations_and_verified_law` |

See [ACCEPTANCE.md](ACCEPTANCE.md), [EVIDENCE.md](EVIDENCE.md) and [CHECKPOINT.md](CHECKPOINT.md).

## Questions for the reviewers (D02, dispositioned at S02)

These are left open by design; the code makes each one an explicit input.

1. **Compensated cost** (regulator): an efficient allowed parity benchmark, actual audited cost bounded by the benchmark, or a mix? The worksheet reports parity and weighted actual cost side by side and chooses neither.
2. **IEHD** (tax reviewer): amount per litre, and whether it sits inside the IVA base. Until then `iehd_status = UNAVAILABLE` and every gross price excludes it.
3. **Rounding sequence** (tax reviewer): DS 5716 Art. 3 reportedly fixes USD/L to four decimals and the final price to two. Which value is rounded at four decimals, in what order, and the tie rule.
4. **Reported "import costs" aggregate** (procurement): which of storage, inspection, financing, customs and other local costs the 0.36 (government) and 0.08 (governor) lines include. Coverage is assumed from the DS 5716 formula and flagged.
5. **Reference FX** (both): BCB official series and reuse terms (S01 residual). 11.75 is the rate used in the reported 30 Nov calibration, labelled `REPORTED_CLAIM`.
6. **Segment and domestic allocation** (regulator): eligible segment and how domestic refinery output is costed; the mix takes an independent domestic cost and never assumes parity.
