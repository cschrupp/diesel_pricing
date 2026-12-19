# S02 cost worksheet `b1564d6649806ecc`

S02 evidence worksheet: reported breakdowns, parity proxy, shocks and mix

Research arithmetic, not an official price. Every figure carries its weakest-evidence claim label; no rounding is an exact regulatory figure unless its status is AUTHORITATIVE.

## Sheets

### `GOV_2026_11_30` — Government breakdown, 30 Nov 2026 (as reported)

Basis **REPORTED_BREAKDOWN** · claim **SCENARIO** (inputs REPORTED) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| GOV_BENCHMARK | BENCHMARK | 11.67 | BOB/L | — | 11.6700 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |
| GOV_PREMIUM | PREMIUM | 1.96 | BOB/L | — | 1.9600 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |
| GOV_FREIGHT | FREIGHT | 1.62 | BOB/L | — | 1.6200 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |
| GOV_IMPORT | IMPORT_COSTS | 0.36 | BOB/L | — | 0.3600 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] | STORAGE, INSPECTION, FINANCING, CUSTOMS, OTHER_LOCAL |
| GOV_MARGIN | MARGIN | 0.80 | BOB/L | — | 0.8000 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 11.6700 | 11.6700 |
| PREMIUM | 1.9600 | 13.6300 |
| FREIGHT | 1.6200 | 15.2500 |
| IMPORT_COSTS | 0.3600 | 15.6100 |
| MARGIN | 0.8000 | 16.4100 |
| NET (pre-tax) |  | 16.4100 |
| VAT (IVA) | 2.4521 | 18.8621 |
| GROSS (unrounded) |  | 18.8621 |

Gross unrounded 18.8620689655 → rounded **18.86** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (REPORTED): GOV_BENCHMARK, GOV_FREIGHT, GOV_IMPORT, GOV_MARGIN, GOV_PREMIUM
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

### `GOVERNOR_LOW` — Governor's proposal as stated, margins 0.40 (low end)

Basis **REPORTED_BREAKDOWN** · claim **SCENARIO** (inputs REPORTED) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| GVN_LOW_BENCHMARK | BENCHMARK | 11.32 | BOB/L | — | 11.3200 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_LOW_PREMIUM | PREMIUM | 1.67 | BOB/L | — | 1.6700 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_LOW_FREIGHT | FREIGHT | 1.83 | BOB/L | — | 1.8300 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_LOW_IMPORT | IMPORT_COSTS | 0.08 | BOB/L | — | 0.0800 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] | STORAGE, INSPECTION, FINANCING, CUSTOMS, OTHER_LOCAL |
| GVN_LOW_MARGIN | MARGIN | 0.40 | BOB/L | — | 0.4000 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 11.3200 | 11.3200 |
| PREMIUM | 1.6700 | 12.9900 |
| FREIGHT | 1.8300 | 14.8200 |
| IMPORT_COSTS | 0.0800 | 14.9000 |
| MARGIN | 0.4000 | 15.3000 |
| NET (pre-tax) |  | 15.3000 |
| VAT (IVA) | 2.2862 | 17.5862 |
| GROSS (unrounded) |  | 17.5862 |

Gross unrounded 17.5862068966 → rounded **17.59** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (REPORTED): GVN_LOW_BENCHMARK, GVN_LOW_FREIGHT, GVN_LOW_IMPORT, GVN_LOW_MARGIN, GVN_LOW_PREMIUM
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

### `GOVERNOR_HIGH` — Governor's proposal as stated, margins 0.90 (high end)

Basis **REPORTED_BREAKDOWN** · claim **SCENARIO** (inputs REPORTED) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| GVN_HIGH_BENCHMARK | BENCHMARK | 11.32 | BOB/L | — | 11.3200 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_HIGH_PREMIUM | PREMIUM | 1.67 | BOB/L | — | 1.6700 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_HIGH_FREIGHT | FREIGHT | 1.83 | BOB/L | — | 1.8300 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |
| GVN_HIGH_IMPORT | IMPORT_COSTS | 0.08 | BOB/L | — | 0.0800 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] | STORAGE, INSPECTION, FINANCING, CUSTOMS, OTHER_LOCAL |
| GVN_HIGH_MARGIN | MARGIN | 0.90 | BOB/L | — | 0.9000 | REPORTED_CLAIM | U02 column, governor's proposal as stated, reconciled in R2 §2.3; corroborated as a reported proposal [R08] |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 11.3200 | 11.3200 |
| PREMIUM | 1.6700 | 12.9900 |
| FREIGHT | 1.8300 | 14.8200 |
| IMPORT_COSTS | 0.0800 | 14.9000 |
| MARGIN | 0.9000 | 15.8000 |
| NET (pre-tax) |  | 15.8000 |
| VAT (IVA) | 2.3609 | 18.1609 |
| GROSS (unrounded) |  | 18.1609 |

Gross unrounded 18.1609195402 → rounded **18.16** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (REPORTED): GVN_HIGH_BENCHMARK, GVN_HIGH_FREIGHT, GVN_HIGH_IMPORT, GVN_HIGH_MARGIN, GVN_HIGH_PREMIUM
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

### `GOV_PREM_FREIGHT_USD100` — Government breakdown with premium and freight at USD 100/m3 each

Basis **REPORTED_BREAKDOWN** · claim **SCENARIO** (inputs SCENARIO) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

FX: REFERENCE 11.75 BOB/USD (REPORTED_CLAIM; Rate used in the reported 30 Nov 2026 calibration (TC 11.75); BCB series not acquired (S01 residual))

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| GOVUSD_BENCHMARK | BENCHMARK | 11.67 | BOB/L | — | 11.6700 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |
| GOVUSD_PREMIUM | PREMIUM | 100 | USD/m3 | 11.75 | 1.1750 | ASSUMPTION | R2 §2.3 what-if: premium at USD 100 per 1,000 L |  |
| GOVUSD_FREIGHT | FREIGHT | 100 | USD/m3 | 11.75 | 1.1750 | ASSUMPTION | R2 §2.3 what-if: freight at USD 100 per 1,000 L |  |
| GOVUSD_IMPORT | IMPORT_COSTS | 0.36 | BOB/L | — | 0.3600 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] | STORAGE, INSPECTION, FINANCING, CUSTOMS, OTHER_LOCAL |
| GOVUSD_MARGIN | MARGIN | 0.80 | BOB/L | — | 0.8000 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 11.6700 | 11.6700 |
| PREMIUM | 1.1750 | 12.8450 |
| FREIGHT | 1.1750 | 14.0200 |
| IMPORT_COSTS | 0.3600 | 14.3800 |
| MARGIN | 0.8000 | 15.1800 |
| NET (pre-tax) |  | 15.1800 |
| VAT (IVA) | 2.2683 | 17.4483 |
| GROSS (unrounded) |  | 17.4483 |

Gross unrounded 17.4482758621 → rounded **17.45** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (SCENARIO): GOVUSD_FREIGHT, GOVUSD_PREMIUM
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

### `PPI_PROXY_2026_08` — Import parity proxy, Aug 2026 EIA Gulf Coast benchmark

Basis **IMPORT_PARITY** · claim **SCENARIO** (inputs SCENARIO) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

FX: REFERENCE 11.75 BOB/USD (REPORTED_CLAIM; Rate used in the reported 30 Nov 2026 calibration (TC 11.75); BCB series not acquired (S01 residual))

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| PPI_BENCHMARK | BENCHMARK | 4.208 | USD/gal | 11.75 | 13.0617 | PROXY | EIA Gulf Coast ULSD monthly spot, v0.1 transcription (S01 fixture); PROXY for Argus ULSD Colonial 62 (V01_EIA_GULF_ULSD_M_TRANSCRIBED@2026-08-01 raw 5a77055d70da row 244) |  |
| PPI_PREMIUM | PREMIUM | 100 | USD/m3 | 11.75 | 1.1750 | ASSUMPTION | Illustrative USD 100 per 1,000 L (R2 §2.3 what-if) |  |
| PPI_FREIGHT | FREIGHT | 100 | USD/m3 | 11.75 | 1.1750 | ASSUMPTION | Illustrative USD 100 per 1,000 L (R2 §2.3 what-if) |  |
| PPI_INSURANCE | INSURANCE | 0 | USD/L | 11.75 | 0.0000 | ASSUMPTION | Assumed inside the freight what-if | excluded: assumed included in the CIF-style freight figure; to verify |
| PPI_IMPORT | IMPORT_COSTS | 0.36 | BOB/L | — | 0.3600 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] | STORAGE, INSPECTION, FINANCING, CUSTOMS, OTHER_LOCAL |
| PPI_MARGIN | MARGIN | 0.80 | BOB/L | — | 0.8000 | REPORTED_CLAIM | U01/U02 government breakdown, reconciled in docs/design/R2/DESIGN_PROPOSAL_R2.md §2.3; ANH notice 30 Nov 2026 [R06] |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 13.0617 | 13.0617 |
| PREMIUM | 1.1750 | 14.2367 |
| FREIGHT | 1.1750 | 15.4117 |
| INSURANCE | 0.0000 | 15.4117 |
| IMPORT_COSTS | 0.3600 | 15.7717 |
| MARGIN | 0.8000 | 16.5717 |
| NET (pre-tax) |  | 16.5717 |
| VAT (IVA) | 2.4762 | 19.0480 |
| GROSS (unrounded) |  | 19.0480 |

Gross unrounded 19.0479574216 → rounded **19.05** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (SCENARIO): PPI_FREIGHT, PPI_INSURANCE, PPI_PREMIUM
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

### `SYN_PARITY` — Synthetic import parity for shock tests

Basis **IMPORT_PARITY** · claim **SYNTHETIC** (inputs SYNTHETIC) · rounding **ASSUMED** · tax rule `TAX_IVA13_INCL_ASSUMED`

FX: REFERENCE 10.00 BOB/USD (SYNTHETIC; Synthetic test value (S02 E13 fixture))

**Source-to-component table**

| Component | Category | As given | Unit | FX | BOB/L | Evidence | Source | Includes / excluded |
|---|---|---:|---|---:|---:|---|---|---|
| SYN_BENCHMARK | BENCHMARK | 1.00 | USD/L | 10.00 | 10.0000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_PREMIUM | PREMIUM | 0.15 | USD/L | 10.00 | 1.5000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_FREIGHT | FREIGHT | 0.12 | USD/L | 10.00 | 1.2000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_STORAGE | STORAGE | 0.10 | BOB/L | — | 0.1000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_INSPECTION | INSPECTION | 0.02 | BOB/L | — | 0.0200 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_FINANCING | FINANCING | 0.10 | BOB/L | — | 0.1000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_CUSTOMS | CUSTOMS | 0.04 | BOB/L | — | 0.0400 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_OTHER_LOCAL | OTHER_LOCAL | 0.10 | BOB/L | — | 0.1000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |
| SYN_MARGIN | MARGIN | 0.80 | BOB/L | — | 0.8000 | SYNTHETIC | Synthetic test value (S02 E13 fixture) |  |

**Waterfall (BOB/L)**

| Step | Δ | Cumulative |
|---|---:|---:|
| BENCHMARK | 10.0000 | 10.0000 |
| PREMIUM | 1.5000 | 11.5000 |
| FREIGHT | 1.2000 | 12.7000 |
| STORAGE | 0.1000 | 12.8000 |
| INSPECTION | 0.0200 | 12.8200 |
| FINANCING | 0.1000 | 12.9200 |
| CUSTOMS | 0.0400 | 12.9600 |
| OTHER_LOCAL | 0.1000 | 13.0600 |
| MARGIN | 0.8000 | 13.8600 |
| NET (pre-tax) |  | 13.8600 |
| VAT (IVA) | 2.0710 | 15.9310 |
| GROSS (unrounded) |  | 15.9310 |

Gross unrounded 15.9310344828 → rounded **15.93** (ASSUMED).

- IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
- rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
- weakest input evidence (SYNTHETIC): SYN_BENCHMARK, SYN_CUSTOMS, SYN_FINANCING, SYN_FREIGHT, SYN_INSPECTION, SYN_MARGIN, SYN_OTHER_LOCAL, SYN_PREMIUM, SYN_STORAGE
- tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified

## Standardized comparisons

### `GOV_VS_GOVERNOR`

E10: both reported breakdowns under the same assumed tax rule. Arithmetic only; differences are not shown to be attainable savings.

Identical assumptions: tax `TAX_IVA13_INCL_ASSUMED (ASSUMED)`, FX none.

| Row (BOB/L) | GOV_2026_11_30 | GOVERNOR_LOW | GOVERNOR_HIGH | Δ GOVERNOR_LOW | Δ GOVERNOR_HIGH |
|---|---:|---:|---:|---:|---:|
| BENCHMARK | 11.6700 | 11.3200 | 11.3200 | -0.3500 | -0.3500 |
| PREMIUM | 1.9600 | 1.6700 | 1.6700 | -0.2900 | -0.2900 |
| FREIGHT | 1.6200 | 1.8300 | 1.8300 | 0.2100 | 0.2100 |
| IMPORT_COSTS | 0.3600 | 0.0800 | 0.0800 | -0.2800 | -0.2800 |
| MARGIN | 0.8000 | 0.4000 | 0.9000 | -0.4000 | 0.1000 |
| NET | 16.4100 | 15.3000 | 15.8000 | -1.1100 | -0.6100 |
| VAT | 2.4521 | 2.2862 | 2.3609 | -0.1659 | -0.0911 |
| GROSS | 18.8621 | 17.5862 | 18.1609 | -1.2759 | -0.7011 |

Claims: GOV_2026_11_30 SCENARIO, GOVERNOR_LOW SCENARIO, GOVERNOR_HIGH SCENARIO

## Shocks

### `E13` on `SYN_PARITY`: commodity 0.30, FX 0.20

E13 compound shock; local BOB lines unchanged.

| Category | Change % |
|---|---:|
| BENCHMARK | 56.0000 |
| PREMIUM | 20.0000 |
| FREIGHT | 20.0000 |
| STORAGE | 0.0000 |
| INSPECTION | 0.0000 |
| FINANCING | 0.0000 |
| CUSTOMS | 0.0000 |
| OTHER_LOCAL | 0.0000 |
| MARGIN | 0.0000 |
| NET | 44.3001 |
| GROSS | 44.3001 |

## Weighted actual cost

### `SYN_MIX` — Synthetic weighted actual cost: two lots and domestic output (claim SYNTHETIC)

| Lot | Volume L | Net BOB/L |
|---|---:|---:|
| LOT_A | 6000000 | 15.6000 |
| LOT_B | 3000000 | 14.9850 |
| domestic | 1000000 | 9.0000 |

Losses 100000 L; delivered 9900000 L; total 147555000.00 BOB; **C_mix 14.9045 BOB/L** (net, pre-tax).

## Import parity versus weighted actual cost

| Pair | Parity ex-margin (FX) | Actual mix (FX) | Actual − parity | Claim |
|---|---:|---:|---:|---|
| SYN_PARITY_VS_MIX | 13.0600 (REFERENCE 10.00) | 14.9045 (EXECUTABLE 12.00, EXECUTABLE 12.50) | 1.8445 | SYNTHETIC |

Parity is a marginal reference at reference FX; the mix is what the lots cost at executable FX plus independently costed domestic supply. Neither is cash paid (S03).

