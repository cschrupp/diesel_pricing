# S01 data and legal evidence report `425940cecebf33dc`

## Series quality

| Series | Class | Vintage | Obs | Missing | Gaps | Range |
|---|---|---|---|---|---|---|
| V01_EIA_GULF_ULSD_M_TRANSCRIBED | PROXY | RETROSPECTIVE | 243 | 0 | 0 | 2006-06-01 – 2026-08-01 |
| EIA_GULF_ULSD_M | PROXY | RETROSPECTIVE | 243 | 0 | 0 | 2006-06-01 – 2026-08-01 |
| EIA_GULF_ULSD_D | PROXY | RETROSPECTIVE | 5351 | 208 | 0 | 2006-06-14 – 2026-12-15 |
| ARGUS_ULSD_COLONIAL_62_D | OBSERVATION | POINT_IN_TIME | 0 | 0 | 0 | not acquired |
| BCB_OFFICIAL_FX_D | OBSERVATION | POINT_IN_TIME | 0 | 0 | 0 | not acquired |

## Reconciliation

- E04 V01_EIA_GULF_ULSD_M_TRANSCRIBED vs EIA_GULF_ULSD_M: **MATCH** (243/243 matched, 0 differences)

## Legal and source completeness

- P01_ANH_REPLAY (E08): **BLOCKED**, results must be labelled `ANH_PROXY`
  - LEGAL_SET: instrument DS_5716: REFERENCED; instrument DS_5741: REFERENCED; instrument DS_5729: REPORTED_ONLY; instrument DS_5740: REPORTED_ONLY; instrument DS_5764: REPORTED_ONLY; instrument RM_177_2026: REFERENCED; instrument RAN_0048_2026: REPORTED_ONLY; instrument RAN_0050_2026: REPORTED_ONLY
  - BENCHMARK_QUOTES: series ARGUS_ULSD_COLONIAL_62_D: source ARGUS_ULSD_COLONIAL_62 MISSING
  - OFFICIAL_FX: series BCB_OFFICIAL_FX_D: source BCB_FX REFERENCED
  - CALCULATION_TAPE: source ANH_CALCULATION_TAPE: MISSING
- P06_CHV_REPLAY (CHV-01): **BLOCKED**, results must be labelled `CHV_PROXY`
  - DATED_QUOTES_AND_WEIGHTS: source CHAVEZ_R40_DATASET: MISSING
