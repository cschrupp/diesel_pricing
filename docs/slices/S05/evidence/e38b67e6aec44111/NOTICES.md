# S05 decision calendar and baseline replay `e38b67e6aec44111`

S05 decision calendar and baseline comparators (E27-E31), synthetic quotes

Overall status **PASS**. Research replay on synthetic or labelled proxy inputs: not an official price, not the ANH calculation, and no comparator is recommended. Times are UTC; days are Bolivian (America/La_Paz, UTC-4).

## `S05_BASELINE` — Baseline comparators, Dec 2026 to Jun 2027: +25% benchmark shock (15 Feb to 31 Mar), FX 11.75 to 12.40 (1 Mar), late revision of 15 Jan

Status **PASS** · 2026-12-01 to 2027-06-30 · calendar BO_NATIONAL_2026_2028 (America/La_Paz, holidays ASSUMPTION) · initial price 18.86 BOB/L

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| INFORMATION_BEFORE_CUTOFF | PASS | every used quote released by the cutoff and dated on or before it |
| WINDOW_AS_DECLARED | PASS | declared quote count, inside the lookback, newest quotes within the age limit |
| STATISTIC_RECOMPUTES | PASS | benchmark and FX statistics equal the mean of the recorded quotes |
| CALENDAR_RULE | PASS | business-day cutoff rolled as declared, real day counts, short notice blocked |
| VERSION_IN_FORCE | PASS | latest version effective and adopted by the cutoff; digests match |
| FALLBACK_BOUNDED | PASS | consecutive stale-data fallbacks within each version's limit |
| PRICE_CHAIN | PASS | each decision starts from the previous price; holds never move it |
| SCHEDULE_FROM_NOTICES | PASS | daily price equals the latest effective announced change |
| EXACT_GATED | PASS | no EXACT label without an EXACT_AVAILABLE S01 target |
| ORACLE_ISOLATED | PASS | oracle has no decisions or notices; no decision carries its label |

**Comparators** (no ranking: P00 is an infeasible bound, not a target)

| Policy | Family | Status | Label | Decisions | Changes | Last price | Mean gap vs oracle | Mean abs gap | Days below oracle |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `P00_ORACLE` | P00_ORACLE | ORACLE | ORACLE | — | — | — | — | — | — |
| `P01_ANH_PROXY` | P01_ANH | REPLAYED | ANH_PROXY | 143 | 4 | 21.63 | -0.056872 | 0.627348 | 84 |
| `P01_ANH_EXACT` | P01_ANH | BLOCKED_LEGAL | ANH_PROXY | — | — | — | — | — | — |
| `P02_MONTHLY` | P02_MONTHLY_PASS_THROUGH | REPLAYED | COMPARATOR | 6 | 4 | 21.02 | -0.488287 | 1.255676 | 94 |
| `P03_MA7` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 6 | 6 | 21.00 | -0.214325 | 0.858353 | 109 |
| `P03_MA30` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 6 | 4 | 21.02 | -0.358051 | 1.227987 | 94 |
| `P03_MA60` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 6 | 4 | 21.80 | -0.532391 | 1.127206 | 84 |
| `P03_MA90` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 6 | 4 | 21.50 | -0.779891 | 0.996262 | 116 |

### `P00_ORACLE` — Same-day realized economic price (infeasible information, bound only)

_infeasible same-period information; economic bound only; see oracle_

### `P01_ANH_PROXY` — ANH rule proxy: MA7 with ≥5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.

Versions: `P01_ANH_PROXY.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 18858a38a9019338); `P01_ANH_PROXY.V2` from 2027-04-15 (adopted 2027-03-10T15:00:00Z, ASSUMED, ccd99041d47ca868)

Notices (4 of 143 epochs; status counts {'CHANGE': 4, 'NO_CHANGE': 139}):

- **2027-02-18** `CHANGE` 18.86 → **19.81** BOB/L · cutoff 2027-02-17T16:00:00+00:00 (2027-02-17) · published 2027-02-17T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (18858a38a9019338) · decision `24d8cb8afe398b0d`
  - benchmark window: 7 quotes 2027-02-08..2027-02-16, mean 4.0241142857 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.8056755 → 19.81 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.805676 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved 7.0357% vs 3.7596 (fires when |change| >= 5.00%, ASSUMED)
  - price 18.86 -> 19.81 BOB/L effective 2027-02-18
- **2027-02-20** `CHANGE` 19.81 → **20.74** BOB/L · cutoff 2027-02-19T16:00:00+00:00 (2027-02-19) · published 2027-02-19T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (18858a38a9019338) · decision `ee71739c83b75899`
  - benchmark window: 7 quotes 2027-02-10..2027-02-18, mean 4.2852714285 USD/gal; FX 11.7500 BOB/USD; S02 gross 20.7374426 → 20.74 (ASSUMED, claim SYNTHETIC)
  - S02 gross 20.737443 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved 6.4898% vs 4.0241142857142857142857142857142857142857142857143 (fires when |change| >= 5.00%, ASSUMED)
  - price 19.81 -> 20.74 BOB/L effective 2027-02-20
- **2027-02-24** `CHANGE` 20.74 → **21.72** BOB/L · cutoff 2027-02-23T16:00:00+00:00 (2027-02-23) · published 2027-02-23T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (18858a38a9019338) · decision `e41f78cedab9dc4d`
  - benchmark window: 7 quotes 2027-02-12..2027-02-22, mean 4.5601285714 USD/gal; FX 11.7500 BOB/USD; S02 gross 21.7180892 → 21.72 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.718089 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved 6.4140% vs 4.2852714285714285714285714285714285714285714285714 (fires when |change| >= 5.00%, ASSUMED)
  - price 20.74 -> 21.72 BOB/L effective 2027-02-24
- **2027-04-09** `CHANGE` 21.72 → **21.63** BOB/L · cutoff 2027-04-08T16:00:00+00:00 (2027-04-08) · published 2027-04-08T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (18858a38a9019338) · decision `c3613707d6951f89`
  - benchmark window: 7 quotes 2027-03-30..2027-04-07, mean 4.2969571428 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.6272255 → 21.63 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.627226 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved -5.7711% vs 4.5601285714285714285714285714285714285714285714286 (fires when |change| >= 5.00%, ASSUMED)
  - price 21.72 -> 21.63 BOB/L effective 2027-04-09

### `P01_ANH_EXACT` — ANH rule exact replay: MA7 with ≥5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.
_EXACT replay requested but P01_ANH_REPLAY is BLOCKED: no decision and no price is produced_

Gaps:

- LEGAL_SET: instrument DS_5716: REFERENCED
- LEGAL_SET: instrument DS_5741: REFERENCED
- LEGAL_SET: instrument DS_5729: REPORTED_ONLY
- LEGAL_SET: instrument DS_5740: REPORTED_ONLY
- LEGAL_SET: instrument DS_5764: REPORTED_ONLY
- LEGAL_SET: instrument RM_177_2026: REFERENCED
- LEGAL_SET: instrument RAN_0048_2026: REPORTED_ONLY
- LEGAL_SET: instrument RAN_0050_2026: REPORTED_ONLY
- BENCHMARK_QUOTES: series ARGUS_ULSD_COLONIAL_62_D: source ARGUS_ULSD_COLONIAL_62 MISSING
- OFFICIAL_FX: series BCB_OFFICIAL_FX_D: source BCB_FX REFERENCED
- CALCULATION_TAPE: source ANH_CALCULATION_TAPE: MISSING

### `P02_MONTHLY` — Monthly full pass-through of the prior calendar month's mean benchmark, no cap

Versions: `P02_MONTHLY.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, ca6af37365101927)

Notices (6 of 6 epochs; status counts {'CHANGE': 4, 'NO_CHANGE': 2}):

- **2027-01-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2026-12-24T16:00:00+00:00 (2026-12-24, rolled from 2026-12-25: holiday (Navidad)) · published 2026-12-24T22:00:00+00:00 · notice 8 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `71db9328f70ae9a9`
  - benchmark window: 21 quotes 2026-11-02..2026-11-30, mean 3.7581666666 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8568167 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.856817 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-02-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2027-01-25T16:00:00+00:00 (2027-01-25) · published 2027-01-25T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `ed912be35d111eb7`
  - benchmark window: 23 quotes 2026-12-01..2026-12-31, mean 3.7596 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8619306 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.861931 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-03-01** `CHANGE` 18.86 → **18.89** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `ee501feb2e9effc6`
  - benchmark window: 21 quotes 2027-01-01..2027-01-29, mean 3.7671095238 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8887234 → 18.89 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.888723 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.89 BOB/L effective 2027-03-01
- **2027-04-01** `CHANGE` 18.89 → **21.37** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `8093b8a5ec48aac7`
  - benchmark window: 20 quotes 2027-02-01..2027-02-26, mean 4.2280 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.3675873 → 21.37 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.367587 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.89 -> 21.37 BOB/L effective 2027-04-01
- **2027-05-01** `CHANGE` 21.37 → **23.14** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `4692fc133eca19fa`
  - benchmark window: 23 quotes 2027-03-01..2027-03-31, mean 4.6995 USD/gal; FX 12.4000 BOB/USD; S02 gross 23.1428843 → 23.14 (ASSUMED, claim SYNTHETIC)
  - S02 gross 23.142884 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.37 -> 23.14 BOB/L effective 2027-05-01
- **2027-06-01** `CHANGE` 23.14 → **21.02** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (ca6af37365101927) · decision `3d80cf65213e25fa`
  - benchmark window: 22 quotes 2027-04-01..2027-04-30, mean 4.1346227272 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.0160022 → 21.02 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.016002 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 23.14 -> 21.02 BOB/L effective 2027-06-01

### `P03_MA7` — Monthly price from the mean of the last 7 benchmark quotes known at cutoff

Versions: `P03_MA7.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 75236153c2d19be8)

Notices (6 of 6 epochs; status counts {'CHANGE': 6}):

- **2027-01-01** `CHANGE` 18.86 → **18.84** BOB/L · cutoff 2026-12-24T16:00:00+00:00 (2026-12-24, rolled from 2026-12-25: holiday (Navidad)) · published 2026-12-24T22:00:00+00:00 · notice 8 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `8fdd95b7ee2fcaac`
  - benchmark window: 7 quotes 2026-12-15..2026-12-23, mean 3.7531428571 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8388925 → 18.84 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.838893 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.84 BOB/L effective 2027-01-01
- **2027-02-01** `CHANGE` 18.84 → **18.87** BOB/L · cutoff 2027-01-25T16:00:00+00:00 (2027-01-25) · published 2027-01-25T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `e0957b58ba1f44b0`
  - benchmark window: 7 quotes 2027-01-14..2027-01-22, mean 3.7622714285 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8714618 → 18.87 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.871462 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.84 -> 18.87 BOB/L effective 2027-02-01
- **2027-03-01** `CHANGE` 18.87 → **21.23** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `8f05770632621c9e`
  - benchmark window: 7 quotes 2027-02-11..2027-02-19, mean 4.4233 USD/gal; FX 11.7500 BOB/USD; S02 gross 21.2299066 → 21.23 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.229907 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.87 -> 21.23 BOB/L effective 2027-03-01
- **2027-04-01** `CHANGE` 21.23 → **23.11** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `a618b7cfc144c8fa`
  - benchmark window: 7 quotes 2027-03-16..2027-03-24, mean 4.6907714285 USD/gal; FX 12.4000 BOB/USD; S02 gross 23.1100193 → 23.11 (ASSUMED, claim SYNTHETIC)
  - S02 gross 23.110019 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.23 -> 23.11 BOB/L effective 2027-04-01
- **2027-05-01** `CHANGE` 23.11 → **21.02** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `0a93a84c1b1d0467`
  - benchmark window: 7 quotes 2027-04-14..2027-04-22, mean 4.1343714285 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.0150560 → 21.02 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.015056 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 23.11 -> 21.02 BOB/L effective 2027-05-01
- **2027-06-01** `CHANGE` 21.02 → **21.00** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (75236153c2d19be8) · decision `61f23d423b08e771`
  - benchmark window: 7 quotes 2027-05-14..2027-05-24, mean 4.1308285714 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.0017164 → 21.00 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.001716 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.02 -> 21.00 BOB/L effective 2027-06-01

### `P03_MA30` — Monthly price from the mean of the last 30 benchmark quotes known at cutoff

Versions: `P03_MA30.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 5e3c57018aa27931)

Notices (6 of 6 epochs; status counts {'CHANGE': 4, 'NO_CHANGE': 2}):

- **2027-01-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2026-12-24T16:00:00+00:00 (2026-12-24, rolled from 2026-12-25: holiday (Navidad)) · published 2026-12-24T22:00:00+00:00 · notice 8 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `7098e97294101cd3`
  - benchmark window: 30 quotes 2026-11-12..2026-12-23, mean 3.7580933333 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8565551 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.856555 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-02-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2027-01-25T16:00:00+00:00 (2027-01-25) · published 2027-01-25T22:00:00+00:00 · notice 7 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `82096e4fcc30827c`
  - benchmark window: 30 quotes 2026-12-14..2027-01-22, mean 3.7602233333 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8641546 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.864155 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-03-01** `CHANGE` 18.86 → **19.43** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `f30458e092e6c75f`
  - benchmark window: 30 quotes 2027-01-11..2027-02-19, mean 3.91947 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.4323213 → 19.43 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.432321 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 19.43 BOB/L effective 2027-03-01
- **2027-04-01** `CHANGE` 19.43 → **22.90** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `61efa8038a850d68`
  - benchmark window: 30 quotes 2027-02-11..2027-03-24, mean 4.6350533333 USD/gal; FX 12.4000 BOB/USD; S02 gross 22.9002290 → 22.90 (ASSUMED, claim SYNTHETIC)
  - S02 gross 22.900229 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 19.43 -> 22.90 BOB/L effective 2027-04-01
- **2027-05-01** `CHANGE` 22.90 → **22.01** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `fd150eb469a1d62f`
  - benchmark window: 30 quotes 2027-03-12..2027-04-22, mean 4.3983066666 USD/gal; FX 12.4000 BOB/USD; S02 gross 22.0088278 → 22.01 (ASSUMED, claim SYNTHETIC)
  - S02 gross 22.008828 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 22.90 -> 22.01 BOB/L effective 2027-05-01
- **2027-06-01** `CHANGE` 22.01 → **21.02** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA30.V1` (5e3c57018aa27931) · decision `0494e2db4b7065e1`
  - benchmark window: 30 quotes 2027-04-13..2027-05-24, mean 4.1344566666 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.0153770 → 21.02 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.015377 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 22.01 -> 21.02 BOB/L effective 2027-06-01

### `P03_MA60` — Monthly price from the mean of the last 60 benchmark quotes known at cutoff

Versions: `P03_MA60.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 27047281c250f407)

Notices (6 of 6 epochs; status counts {'CHANGE': 4, 'NO_CHANGE': 2}):

- **2027-01-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2026-12-24T16:00:00+00:00 (2026-12-24, rolled from 2026-12-25: holiday (Navidad)) · published 2026-12-24T22:00:00+00:00 · notice 8 d · version `P03_MA60.V1` (27047281c250f407) · decision `fd0be2b6ac21b231`
  - benchmark window: 60 quotes 2026-10-01..2026-12-23, mean 3.758345 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8574530 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.857453 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-02-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2027-01-25T16:00:00+00:00 (2027-01-25) · published 2027-01-25T22:00:00+00:00 · notice 7 d · version `P03_MA60.V1` (27047281c250f407) · decision `ad17622f37d6897c`
  - benchmark window: 60 quotes 2026-11-02..2027-01-22, mean 3.7590333333 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8599088 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.859909 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-03-01** `CHANGE` 18.86 → **19.15** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA60.V1` (27047281c250f407) · decision `000511565034885a`
  - benchmark window: 60 quotes 2026-11-30..2027-02-19, mean 3.8404133333 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.1502597 → 19.15 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.150260 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 19.15 BOB/L effective 2027-03-01
- **2027-04-01** `CHANGE` 19.15 → **21.26** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA60.V1` (27047281c250f407) · decision `1bf8d2ae74dc0140`
  - benchmark window: 60 quotes 2026-12-31..2027-03-24, mean 4.2007083333 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.2648285 → 21.26 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.264829 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 19.15 -> 21.26 BOB/L effective 2027-04-01
- **2027-05-01** `CHANGE` 21.26 → **21.93** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA60.V1` (27047281c250f407) · decision `bbe9c0ab361ded40`
  - benchmark window: 60 quotes 2027-01-29..2027-04-22, mean 4.3767616666 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.9277064 → 21.93 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.927706 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.26 -> 21.93 BOB/L effective 2027-05-01
- **2027-06-01** `CHANGE` 21.93 → **21.80** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA60.V1` (27047281c250f407) · decision `ea59b7424910c2a8`
  - benchmark window: 60 quotes 2027-03-02..2027-05-24, mean 4.343135 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.8010949 → 21.80 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.801095 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.93 -> 21.80 BOB/L effective 2027-06-01

### `P03_MA90` — Monthly price from the mean of the last 90 benchmark quotes known at cutoff

Versions: `P03_MA90.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 5920835c4825d267)

Notices (6 of 6 epochs; status counts {'CHANGE': 4, 'NO_CHANGE': 2}):

- **2027-01-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2026-12-24T16:00:00+00:00 (2026-12-24, rolled from 2026-12-25: holiday (Navidad)) · published 2026-12-24T22:00:00+00:00 · notice 8 d · version `P03_MA90.V1` (5920835c4825d267) · decision `98154abeb2a41772`
  - benchmark window: 90 quotes 2026-08-20..2026-12-23, mean 3.7595577777 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8617800 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.861780 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-02-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2027-01-25T16:00:00+00:00 (2027-01-25) · published 2027-01-25T22:00:00+00:00 · notice 7 d · version `P03_MA90.V1` (5920835c4825d267) · decision `b736941fd1a2921f`
  - benchmark window: 90 quotes 2026-09-21..2027-01-22, mean 3.7597666666 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8625252 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.862525 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2027-03-01** `CHANGE` 18.86 → **19.05** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA90.V1` (5920835c4825d267) · decision `7e2b38cd6ac3700a`
  - benchmark window: 90 quotes 2026-10-19..2027-02-19, mean 3.8132677777 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.0534087 → 19.05 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.053409 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 19.05 BOB/L effective 2027-03-01
- **2027-04-01** `CHANGE` 19.05 → **20.71** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA90.V1` (5920835c4825d267) · decision `70897772bdab3c89`
  - benchmark window: 90 quotes 2026-11-19..2027-03-24, mean 4.0534644444 USD/gal; FX 12.4000 BOB/USD; S02 gross 20.7104242 → 20.71 (ASSUMED, claim SYNTHETIC)
  - S02 gross 20.710424 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 19.05 -> 20.71 BOB/L effective 2027-04-01
- **2027-05-01** `CHANGE` 20.71 → **21.16** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA90.V1` (5920835c4825d267) · decision `b10b5f32e3d51267`
  - benchmark window: 90 quotes 2026-12-18..2027-04-22, mean 4.1729611111 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.1603543 → 21.16 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.160354 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 20.71 -> 21.16 BOB/L effective 2027-05-01
- **2027-06-01** `CHANGE` 21.16 → **21.50** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA90.V1` (5920835c4825d267) · decision `384dceee5bb3bce5`
  - benchmark window: 90 quotes 2027-01-19..2027-05-24, mean 4.2634066666 USD/gal; FX 12.4000 BOB/USD; S02 gross 21.5009009 → 21.50 (ASSUMED, claim SYNTHETIC)
  - S02 gross 21.500901 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 21.16 -> 21.50 BOB/L effective 2027-06-01

## `E28_LEAP_CALENDAR` — Leap February 2028, Christmas and Carnaval cutoffs

Status **PASS** · 2027-12-01 to 2028-04-30 · calendar BO_NATIONAL_2026_2028 (America/La_Paz, holidays ASSUMPTION) · initial price 18.86 BOB/L

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| INFORMATION_BEFORE_CUTOFF | PASS | every used quote released by the cutoff and dated on or before it |
| WINDOW_AS_DECLARED | PASS | declared quote count, inside the lookback, newest quotes within the age limit |
| STATISTIC_RECOMPUTES | PASS | benchmark and FX statistics equal the mean of the recorded quotes |
| CALENDAR_RULE | PASS | business-day cutoff rolled as declared, real day counts, short notice blocked |
| VERSION_IN_FORCE | PASS | latest version effective and adopted by the cutoff; digests match |
| FALLBACK_BOUNDED | PASS | consecutive stale-data fallbacks within each version's limit |
| PRICE_CHAIN | PASS | each decision starts from the previous price; holds never move it |
| SCHEDULE_FROM_NOTICES | PASS | daily price equals the latest effective announced change |
| EXACT_GATED | PASS | no EXACT label without an EXACT_AVAILABLE S01 target |
| ORACLE_ISOLATED | PASS | oracle has no decisions or notices; no decision carries its label |

**Comparators** (no ranking: P00 is an infeasible bound, not a target)

| Policy | Family | Status | Label | Decisions | Changes | Last price | Mean gap vs oracle | Mean abs gap | Days below oracle |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `P03_MA7` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 4 | 4 | 18.85 | -0.010553 | 0.078081 | 81 |
| `P02_MONTHLY` | P02_MONTHLY_PASS_THROUGH | REPLAYED | COMPARATOR | 4 | 1 | 18.87 | -0.000750 | 0.077222 | 79 |
| `P03_MA7_SHORT_NOTICE` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 4 | 3 | 18.85 | 0.001158 | 0.074953 | 77 |

### `P03_MA7` — Monthly price from the mean of the last 7 benchmark quotes known at cutoff

Versions: `P03_MA7.V1` from 2027-12-01 (adopted 2027-11-15T15:00:00Z, ASSUMED, 00d867e09c21d687)

Notices (4 of 4 epochs; status counts {'CHANGE': 4}):

- **2028-01-01** `CHANGE` 18.86 → **18.85** BOB/L · cutoff 2027-12-24T16:00:00+00:00 (2027-12-24, rolled from 2027-12-25: weekend) · published 2027-12-24T22:00:00+00:00 · notice 8 d · version `P03_MA7.V1` (00d867e09c21d687) · decision `7b45483d861f3664`
  - benchmark window: 7 quotes 2027-12-15..2027-12-23, mean 3.7563714285 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8504116 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.850412 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.85 BOB/L effective 2028-01-01
- **2028-02-01** `CHANGE` 18.85 → **18.84** BOB/L · cutoff 2028-01-25T16:00:00+00:00 (2028-01-25) · published 2028-01-25T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (00d867e09c21d687) · decision `fa008c2d3f7d9975`
  - benchmark window: 7 quotes 2028-01-14..2028-01-24, mean 3.7531428571 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8388925 → 18.84 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.838893 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.85 -> 18.84 BOB/L effective 2028-02-01
- **2028-03-01** `CHANGE` 18.84 → **18.86** BOB/L · cutoff 2028-02-23T16:00:00+00:00 (2028-02-23) · published 2028-02-23T22:00:00+00:00 · notice 7 d · version `P03_MA7.V1` (00d867e09c21d687) · decision `81cdcdc1e73027fc`
  - benchmark window: 7 quotes 2028-02-14..2028-02-22, mean 3.7590428571 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8599428 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.859943 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.84 -> 18.86 BOB/L effective 2028-03-01
- **2028-04-01** `CHANGE` 18.86 → **18.85** BOB/L · cutoff 2028-03-24T16:00:00+00:00 (2028-03-24, rolled from 2028-03-25: weekend) · published 2028-03-24T22:00:00+00:00 · notice 8 d · version `P03_MA7.V1` (00d867e09c21d687) · decision `a24caf38ad72fd26`
  - benchmark window: 7 quotes 2028-03-15..2028-03-23, mean 3.7558285714 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8484747 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.848475 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.85 BOB/L effective 2028-04-01

### `P02_MONTHLY` — Monthly full pass-through of the prior calendar month

Versions: `P02_MONTHLY.V1` from 2027-12-01 (adopted 2027-11-15T15:00:00Z, ASSUMED, dfa802b874111142)

Notices (4 of 4 epochs; status counts {'CHANGE': 1, 'NO_CHANGE': 3}):

- **2028-01-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2027-12-24T16:00:00+00:00 (2027-12-24, rolled from 2027-12-25: weekend) · published 2027-12-24T22:00:00+00:00 · notice 8 d · version `P02_MONTHLY.V1` (dfa802b874111142) · decision `2f20582d926b2d73`
  - benchmark window: 22 quotes 2027-11-01..2027-11-30, mean 3.7577181818 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8552166 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.855217 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2028-02-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2028-01-25T16:00:00+00:00 (2028-01-25) · published 2028-01-25T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (dfa802b874111142) · decision `5ca1e96804e23ef9`
  - benchmark window: 23 quotes 2027-12-01..2027-12-31, mean 3.7596 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8619306 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.861931 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2028-03-01** `NO_CHANGE` 18.86 → **18.86** BOB/L · cutoff 2028-02-23T16:00:00+00:00 (2028-02-23) · published 2028-02-23T22:00:00+00:00 · notice 7 d · version `P02_MONTHLY.V1` (dfa802b874111142) · decision `0a790c85670fa902`
  - benchmark window: 21 quotes 2028-01-03..2028-01-31, mean 3.7590619047 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8600108 → 18.86 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.860011 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 BOB/L unchanged
- **2028-04-01** `CHANGE` 18.86 → **18.87** BOB/L · cutoff 2028-03-24T16:00:00+00:00 (2028-03-24, rolled from 2028-03-25: weekend) · published 2028-03-24T22:00:00+00:00 · notice 8 d · version `P02_MONTHLY.V1` (dfa802b874111142) · decision `9f63da77487c5fd8`
  - benchmark window: 21 quotes 2028-02-01..2028-02-29, mean 3.7608523809 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8663989 → 18.87 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.866399 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.87 BOB/L effective 2028-04-01

### `P03_MA7_SHORT_NOTICE` — MA7, cutoff 2 days before, rolled to the following business day (counter-example)

Versions: `P03_MA7_SHORT_NOTICE.V1` from 2027-12-01 (adopted 2027-11-15T15:00:00Z, ASSUMED, 42fceff0ac53dada)

Notices (4 of 4 epochs; status counts {'BLOCKED_NOTICE': 1, 'CHANGE': 3}):

- **2028-01-01** `CHANGE` 18.86 → **18.85** BOB/L · cutoff 2027-12-30T16:00:00+00:00 (2027-12-30) · published 2027-12-30T22:00:00+00:00 · notice 2 d · version `P03_MA7_SHORT_NOTICE.V1` (42fceff0ac53dada) · decision `cc8cd90755477d71`
  - benchmark window: 7 quotes 2027-12-21..2027-12-29, mean 3.7569285714 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8523994 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.852399 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.85 BOB/L effective 2028-01-01
- **2028-02-01** `CHANGE` 18.85 → **18.88** BOB/L · cutoff 2028-01-31T16:00:00+00:00 (2028-01-31, rolled from 2028-01-30: weekend) · published 2028-01-31T22:00:00+00:00 · notice 1 d · version `P03_MA7_SHORT_NOTICE.V1` (42fceff0ac53dada) · decision `0030505bed3e04ad`
  - benchmark window: 7 quotes 2028-01-20..2028-01-28, mean 3.7660571428 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8849687 → 18.88 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.884969 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.85 -> 18.88 BOB/L effective 2028-02-01
- **2028-03-01** `BLOCKED_NOTICE` 18.88 → **18.88** BOB/L · cutoff 2028-03-01T16:00:00+00:00 (2028-03-01, rolled from 2028-02-28: holiday (Carnaval)) · published 2028-03-01T22:00:00+00:00 · notice 0 d · version `P03_MA7_SHORT_NOTICE.V1` (42fceff0ac53dada) · decision `a1c0347de7b4dfa4`
  - actual notice 0 days is below the minimum 1; no short-notice ordinary price
- **2028-04-01** `CHANGE` 18.88 → **18.85** BOB/L · cutoff 2028-03-30T16:00:00+00:00 (2028-03-30) · published 2028-03-30T22:00:00+00:00 · notice 2 d · version `P03_MA7_SHORT_NOTICE.V1` (42fceff0ac53dada) · decision `cdd16f82801dd6d9`
  - benchmark window: 7 quotes 2028-03-21..2028-03-29, mean 3.7563714285 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8504116 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.850412 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.88 -> 18.85 BOB/L effective 2028-04-01

## `E29_STALE_DATA` — Benchmark feed missing 10 Mar to 30 Apr 2027

Status **PASS** · 2027-02-01 to 2027-06-30 · calendar BO_NATIONAL_2026_2028 (America/La_Paz, holidays ASSUMPTION) · initial price 18.86 BOB/L

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| INFORMATION_BEFORE_CUTOFF | PASS | every used quote released by the cutoff and dated on or before it |
| WINDOW_AS_DECLARED | PASS | declared quote count, inside the lookback, newest quotes within the age limit |
| STATISTIC_RECOMPUTES | PASS | benchmark and FX statistics equal the mean of the recorded quotes |
| CALENDAR_RULE | PASS | business-day cutoff rolled as declared, real day counts, short notice blocked |
| VERSION_IN_FORCE | PASS | latest version effective and adopted by the cutoff; digests match |
| FALLBACK_BOUNDED | PASS | consecutive stale-data fallbacks within each version's limit |
| PRICE_CHAIN | PASS | each decision starts from the previous price; holds never move it |
| SCHEDULE_FROM_NOTICES | PASS | daily price equals the latest effective announced change |
| EXACT_GATED | PASS | no EXACT label without an EXACT_AVAILABLE S01 target |
| ORACLE_ISOLATED | PASS | oracle has no decisions or notices; no decision carries its label |

**Comparators** (no ranking: P00 is an infeasible bound, not a target)

| Policy | Family | Status | Label | Decisions | Changes | Last price | Mean gap vs oracle | Mean abs gap | Days below oracle |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `P03_MA7_HOLD` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 4 | 2 | 18.85 | -0.005755 | 0.055025 | 53 |
| `P03_MA7_BLOCK` | P03_MOVING_AVERAGE | REPLAYED | COMPARATOR | 4 | 2 | 18.85 | -0.005755 | 0.055025 | 53 |
| `P01_ANH_PROXY` | P01_ANH | REPLAYED | ANH_PROXY | 102 | 0 | 18.86 | 0.008511 | 0.060646 | 52 |

### `P03_MA7_HOLD` — MA7, stale data: hold the price in force for at most 1 epoch

Versions: `P03_MA7_HOLD.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, bde0f3110f8222c0)

Notices (4 of 4 epochs; status counts {'BLOCKED_DATA': 1, 'CHANGE': 2, 'FALLBACK_HOLD': 1}):

- **2027-03-01** `CHANGE` 18.86 → **18.84** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA7_HOLD.V1` (bde0f3110f8222c0) · decision `e2d46df3cb685a37`
  - benchmark window: 7 quotes 2027-02-11..2027-02-19, mean 3.7531428571 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8388925 → 18.84 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.838893 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.84 BOB/L effective 2027-03-01
- **2027-04-01** `FALLBACK_HOLD` 18.84 → **18.84** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA7_HOLD.V1` (bde0f3110f8222c0) · decision `4adb34993493d14e`
  - benchmark window: 4 quotes 2027-03-04..2027-03-09
  - only 4 of 7 benchmark quotes known in the 21 days to 2027-03-25; the window is not widened
  - newest benchmark quote 2027-03-09 is 16 days old at the cutoff (limit 7)
  - stale-data fallback 1 of 1: price in force 18.84 held
- **2027-05-01** `BLOCKED_DATA` 18.84 → **18.84** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA7_HOLD.V1` (bde0f3110f8222c0) · decision `03bed2057164ca27`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-23; the window is not widened
  - newest benchmark quote 2027-03-09 is 45 days old at the cutoff (limit 7)
  - fallback limit reached; no decision, price in force 18.84 unchanged
- **2027-06-01** `CHANGE` 18.84 → **18.85** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA7_HOLD.V1` (bde0f3110f8222c0) · decision `68dea7f1dbb6f452`
  - benchmark window: 7 quotes 2027-05-14..2027-05-24, mean 3.7558285714 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8484747 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.848475 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.84 -> 18.85 BOB/L effective 2027-06-01

### `P03_MA7_BLOCK` — MA7, stale data: block (no fallback)

Versions: `P03_MA7_BLOCK.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 6522b470408cca32)

Notices (4 of 4 epochs; status counts {'BLOCKED_DATA': 2, 'CHANGE': 2}):

- **2027-03-01** `CHANGE` 18.86 → **18.84** BOB/L · cutoff 2027-02-22T16:00:00+00:00 (2027-02-22) · published 2027-02-22T22:00:00+00:00 · notice 7 d · version `P03_MA7_BLOCK.V1` (6522b470408cca32) · decision `2b57efda876c6e95`
  - benchmark window: 7 quotes 2027-02-11..2027-02-19, mean 3.7531428571 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8388925 → 18.84 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.838893 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.86 -> 18.84 BOB/L effective 2027-03-01
- **2027-04-01** `BLOCKED_DATA` 18.84 → **18.84** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 7 d · version `P03_MA7_BLOCK.V1` (6522b470408cca32) · decision `f299f1a6983f3455`
  - benchmark window: 4 quotes 2027-03-04..2027-03-09
  - only 4 of 7 benchmark quotes known in the 21 days to 2027-03-25; the window is not widened
  - newest benchmark quote 2027-03-09 is 16 days old at the cutoff (limit 7)
  - stale rule BLOCK: no fallback; no decision, price in force 18.84 unchanged
- **2027-05-01** `BLOCKED_DATA` 18.84 → **18.84** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23, rolled from 2027-04-24: weekend) · published 2027-04-23T22:00:00+00:00 · notice 8 d · version `P03_MA7_BLOCK.V1` (6522b470408cca32) · decision `9db750154063a7be`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-23; the window is not widened
  - newest benchmark quote 2027-03-09 is 45 days old at the cutoff (limit 7)
  - stale rule BLOCK: no fallback; no decision, price in force 18.84 unchanged
- **2027-06-01** `CHANGE` 18.84 → **18.85** BOB/L · cutoff 2027-05-25T16:00:00+00:00 (2027-05-25) · published 2027-05-25T22:00:00+00:00 · notice 7 d · version `P03_MA7_BLOCK.V1` (6522b470408cca32) · decision `d67b9c2aa18e5bd9`
  - benchmark window: 7 quotes 2027-05-14..2027-05-24, mean 3.7558285714 USD/gal; FX 11.7500 BOB/USD; S02 gross 18.8484747 → 18.85 (ASSUMED, claim SYNTHETIC)
  - S02 gross 18.848475 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - price 18.84 -> 18.85 BOB/L effective 2027-06-01

### `P01_ANH_PROXY` — ANH rule proxy: MA7 with ≥5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.

Versions: `P01_ANH_PROXY.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, b56b1bc832044654)

Notices (41 of 102 epochs; status counts {'BLOCKED_DATA': 38, 'FALLBACK_HOLD': 3, 'NO_CHANGE': 61}):

- **2027-03-16** `FALLBACK_HOLD` 18.86 → **18.86** BOB/L · cutoff 2027-03-15T16:00:00+00:00 (2027-03-15) · published 2027-03-15T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `a7cd55b5d52da4f3`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 6 days old at the cutoff (limit 5)
  - stale-data fallback 1 of 3: price in force 18.86 held
- **2027-03-17** `FALLBACK_HOLD` 18.86 → **18.86** BOB/L · cutoff 2027-03-16T16:00:00+00:00 (2027-03-16) · published 2027-03-16T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `8c4cdb89651d20f5`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 7 days old at the cutoff (limit 5)
  - stale-data fallback 2 of 3: price in force 18.86 held
- **2027-03-18** `FALLBACK_HOLD` 18.86 → **18.86** BOB/L · cutoff 2027-03-17T16:00:00+00:00 (2027-03-17) · published 2027-03-17T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `b8575289098b82b6`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 8 days old at the cutoff (limit 5)
  - stale-data fallback 3 of 3: price in force 18.86 held
- **2027-03-19** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-18T16:00:00+00:00 (2027-03-18) · published 2027-03-18T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `1306c814e8b86ddf`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 9 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-20** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-19T16:00:00+00:00 (2027-03-19) · published 2027-03-19T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `e3d6fd57ad8b2f73`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 10 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-23** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-22T16:00:00+00:00 (2027-03-22) · published 2027-03-22T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `ccd16d742ba1e1c5`
  - benchmark window: 7 quotes 2027-03-01..2027-03-09
  - newest benchmark quote 2027-03-09 is 13 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-24** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-23T16:00:00+00:00 (2027-03-23) · published 2027-03-23T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `e8268b8c08f3c648`
  - benchmark window: 6 quotes 2027-03-02..2027-03-09
  - only 6 of 7 benchmark quotes known in the 21 days to 2027-03-23; the window is not widened
  - newest benchmark quote 2027-03-09 is 14 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-25** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-24T16:00:00+00:00 (2027-03-24) · published 2027-03-24T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `31b259d69db16a25`
  - benchmark window: 5 quotes 2027-03-03..2027-03-09
  - only 5 of 7 benchmark quotes known in the 21 days to 2027-03-24; the window is not widened
  - newest benchmark quote 2027-03-09 is 15 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-26** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-25T16:00:00+00:00 (2027-03-25) · published 2027-03-25T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `d96b209f2095f73d`
  - benchmark window: 4 quotes 2027-03-04..2027-03-09
  - only 4 of 7 benchmark quotes known in the 21 days to 2027-03-25; the window is not widened
  - newest benchmark quote 2027-03-09 is 16 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-30** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-29T16:00:00+00:00 (2027-03-29) · published 2027-03-29T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `222829396f7addfa`
  - benchmark window: 2 quotes 2027-03-08..2027-03-09
  - only 2 of 7 benchmark quotes known in the 21 days to 2027-03-29; the window is not widened
  - newest benchmark quote 2027-03-09 is 20 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-03-31** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-30T16:00:00+00:00 (2027-03-30) · published 2027-03-30T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `ff6b646b528dd93c`
  - benchmark window: 1 quotes 2027-03-09..2027-03-09
  - only 1 of 7 benchmark quotes known in the 21 days to 2027-03-30; the window is not widened
  - newest benchmark quote 2027-03-09 is 21 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-01** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-03-31T16:00:00+00:00 (2027-03-31) · published 2027-03-31T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `8cc1603aee7d3d51`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-03-31; the window is not widened
  - newest benchmark quote 2027-03-09 is 22 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-02** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-01T16:00:00+00:00 (2027-04-01) · published 2027-04-01T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `ce0469997cb64130`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-01; the window is not widened
  - newest benchmark quote 2027-03-09 is 23 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-03** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-02T16:00:00+00:00 (2027-04-02) · published 2027-04-02T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `a5d16d3bac8e14bd`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-02; the window is not widened
  - newest benchmark quote 2027-03-09 is 24 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-06** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-05T16:00:00+00:00 (2027-04-05) · published 2027-04-05T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `2ac9f6f70d184a41`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-05; the window is not widened
  - newest benchmark quote 2027-03-09 is 27 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-07** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-06T16:00:00+00:00 (2027-04-06) · published 2027-04-06T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `e1e6c0c13d9527ce`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-06; the window is not widened
  - newest benchmark quote 2027-03-09 is 28 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-08** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-07T16:00:00+00:00 (2027-04-07) · published 2027-04-07T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `17712ed81f1abc05`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-07; the window is not widened
  - newest benchmark quote 2027-03-09 is 29 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-09** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-08T16:00:00+00:00 (2027-04-08) · published 2027-04-08T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `b52cc2f5c51be3f5`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-08; the window is not widened
  - newest benchmark quote 2027-03-09 is 30 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-10** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-09T16:00:00+00:00 (2027-04-09) · published 2027-04-09T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `049611823b2942e0`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-09; the window is not widened
  - newest benchmark quote 2027-03-09 is 31 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-13** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-12T16:00:00+00:00 (2027-04-12) · published 2027-04-12T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `c3ad26f83e0e5309`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-12; the window is not widened
  - newest benchmark quote 2027-03-09 is 34 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-14** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-13T16:00:00+00:00 (2027-04-13) · published 2027-04-13T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `09eeb455d0b0509f`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-13; the window is not widened
  - newest benchmark quote 2027-03-09 is 35 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-15** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-14T16:00:00+00:00 (2027-04-14) · published 2027-04-14T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `3d5b22712802ac6e`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-14; the window is not widened
  - newest benchmark quote 2027-03-09 is 36 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-16** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-15T16:00:00+00:00 (2027-04-15) · published 2027-04-15T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `52cec77dc132f446`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-15; the window is not widened
  - newest benchmark quote 2027-03-09 is 37 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-17** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-16T16:00:00+00:00 (2027-04-16) · published 2027-04-16T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `1e5096bed928a8be`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-16; the window is not widened
  - newest benchmark quote 2027-03-09 is 38 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-20** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-19T16:00:00+00:00 (2027-04-19) · published 2027-04-19T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `adeeb62de7584ea4`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-19; the window is not widened
  - newest benchmark quote 2027-03-09 is 41 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-21** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-20T16:00:00+00:00 (2027-04-20) · published 2027-04-20T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `6f8afb5afaf6a7ca`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-20; the window is not widened
  - newest benchmark quote 2027-03-09 is 42 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-22** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-21T16:00:00+00:00 (2027-04-21) · published 2027-04-21T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `75099beea3f5e8a5`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-21; the window is not widened
  - newest benchmark quote 2027-03-09 is 43 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-23** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-22T16:00:00+00:00 (2027-04-22) · published 2027-04-22T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `576c41ab8b9aa128`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-22; the window is not widened
  - newest benchmark quote 2027-03-09 is 44 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-24** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-23T16:00:00+00:00 (2027-04-23) · published 2027-04-23T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `e2f532b31be8e5dc`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-23; the window is not widened
  - newest benchmark quote 2027-03-09 is 45 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-27** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-26T16:00:00+00:00 (2027-04-26) · published 2027-04-26T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `385b31611dfeaa9d`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-26; the window is not widened
  - newest benchmark quote 2027-03-09 is 48 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-28** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-27T16:00:00+00:00 (2027-04-27) · published 2027-04-27T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `ffa0b563413aa8be`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-27; the window is not widened
  - newest benchmark quote 2027-03-09 is 49 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-29** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-28T16:00:00+00:00 (2027-04-28) · published 2027-04-28T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `5a39bb03c35a5e63`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-28; the window is not widened
  - newest benchmark quote 2027-03-09 is 50 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-04-30** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-29T16:00:00+00:00 (2027-04-29) · published 2027-04-29T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `a1c10c06e99dd4e6`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-29; the window is not widened
  - newest benchmark quote 2027-03-09 is 51 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-01** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-04-30T16:00:00+00:00 (2027-04-30) · published 2027-04-30T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `17add9221e57cdf9`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-04-30; the window is not widened
  - newest benchmark quote 2027-03-09 is 52 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-04** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-03T16:00:00+00:00 (2027-05-03) · published 2027-05-03T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `6ec4753d7a3c387b`
  - only 0 of 7 benchmark quotes known in the 21 days to 2027-05-03; the window is not widened
  - newest benchmark quote 2027-03-09 is 55 days old at the cutoff (limit 5)
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-05** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-04T16:00:00+00:00 (2027-05-04) · published 2027-05-04T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `57688b008b3ba13b`
  - benchmark window: 1 quotes 2027-05-03..2027-05-03
  - only 1 of 7 benchmark quotes known in the 21 days to 2027-05-04; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-06** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-05T16:00:00+00:00 (2027-05-05) · published 2027-05-05T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `5e26017f81f06930`
  - benchmark window: 2 quotes 2027-05-03..2027-05-04
  - only 2 of 7 benchmark quotes known in the 21 days to 2027-05-05; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-07** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-06T16:00:00+00:00 (2027-05-06) · published 2027-05-06T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `6509f95d15e8e2b5`
  - benchmark window: 3 quotes 2027-05-03..2027-05-05
  - only 3 of 7 benchmark quotes known in the 21 days to 2027-05-06; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-08** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-07T16:00:00+00:00 (2027-05-07) · published 2027-05-07T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `b038acc030be542d`
  - benchmark window: 4 quotes 2027-05-03..2027-05-06
  - only 4 of 7 benchmark quotes known in the 21 days to 2027-05-07; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-11** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-10T16:00:00+00:00 (2027-05-10) · published 2027-05-10T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `afa092d5ccfdb278`
  - benchmark window: 5 quotes 2027-05-03..2027-05-07
  - only 5 of 7 benchmark quotes known in the 21 days to 2027-05-10; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged
- **2027-05-12** `BLOCKED_DATA` 18.86 → **18.86** BOB/L · cutoff 2027-05-11T16:00:00+00:00 (2027-05-11) · published 2027-05-11T22:00:00+00:00 · notice 1 d · version `P01_ANH_PROXY.V1` (b56b1bc832044654) · decision `e8b8773321dee0c5`
  - benchmark window: 6 quotes 2027-05-03..2027-05-10
  - only 6 of 7 benchmark quotes known in the 21 days to 2027-05-11; the window is not widened
  - fallback limit reached; no decision, price in force 18.86 unchanged

## `E30_TRIGGER` — ±5% trigger exactly at and beyond the threshold

Status **PASS** · 2027-01-01 to 2027-03-31 · calendar BO_NATIONAL_2026_2028 (America/La_Paz, holidays ASSUMPTION) · initial price 18.86 BOB/L

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| INFORMATION_BEFORE_CUTOFF | PASS | every used quote released by the cutoff and dated on or before it |
| WINDOW_AS_DECLARED | PASS | declared quote count, inside the lookback, newest quotes within the age limit |
| STATISTIC_RECOMPUTES | PASS | benchmark and FX statistics equal the mean of the recorded quotes |
| CALENDAR_RULE | PASS | business-day cutoff rolled as declared, real day counts, short notice blocked |
| VERSION_IN_FORCE | PASS | latest version effective and adopted by the cutoff; digests match |
| FALLBACK_BOUNDED | PASS | consecutive stale-data fallbacks within each version's limit |
| PRICE_CHAIN | PASS | each decision starts from the previous price; holds never move it |
| SCHEDULE_FROM_NOTICES | PASS | daily price equals the latest effective announced change |
| EXACT_GATED | PASS | no EXACT label without an EXACT_AVAILABLE S01 target |
| ORACLE_ISOLATED | PASS | oracle has no decisions or notices; no decision carries its label |

**Comparators** (no ranking: P00 is an infeasible bound, not a target)

| Policy | Family | Status | Label | Decisions | Changes | Last price | Mean gap vs oracle | Mean abs gap | Days below oracle |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `P01_TRIGGER_INCLUSIVE` | P01_ANH | REPLAYED | ANH_PROXY | 58 | 2 | 19.68 | -0.391628 | 0.557415 | 80 |
| `P01_TRIGGER_EXCLUSIVE` | P01_ANH | REPLAYED | ANH_PROXY | 58 | 2 | 19.68 | -0.406850 | 0.574859 | 80 |
| `P01_EXACT_REQUEST` | P01_ANH | BLOCKED_LEGAL | ANH_PROXY | — | — | — | — | — | — |

### `P01_TRIGGER_INCLUSIVE` — ANH rule proxy: MA7 with ≥5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.

Versions: `P01_TRIGGER_INCLUSIVE.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, a863c7851e9eb32b)

Notices (2 of 58 epochs; status counts {'CHANGE': 2, 'NO_CHANGE': 56}):

- **2027-02-11** `CHANGE` 18.86 → **20.43** BOB/L · cutoff 2027-02-10T16:00:00+00:00 (2027-02-10) · published 2027-02-10T22:00:00+00:00 · notice 1 d · version `P01_TRIGGER_INCLUSIVE.V1` (a863c7851e9eb32b) · decision `5c4fd4efb07bb9a1`
  - benchmark window: 7 quotes 2027-02-01..2027-02-09, mean 4.2000 USD/gal; FX 11.7500 BOB/USD; S02 gross 20.4332077 → 20.43 (ASSUMED, claim SYNTHETIC)
  - S02 gross 20.433208 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved 5.0000% vs 4.0000 (fires when |change| >= 5.00%, ASSUMED)
  - price 18.86 -> 20.43 BOB/L effective 2027-02-11
- **2027-03-04** `CHANGE` 20.43 → **19.68** BOB/L · cutoff 2027-03-03T16:00:00+00:00 (2027-03-03) · published 2027-03-03T22:00:00+00:00 · notice 1 d · version `P01_TRIGGER_INCLUSIVE.V1` (a863c7851e9eb32b) · decision `700114c1d7d14de7`
  - benchmark window: 7 quotes 2027-02-22..2027-03-02, mean 3.9900 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.6839612 → 19.68 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.683961 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved -5.0000% vs 4.2000 (fires when |change| >= 5.00%, ASSUMED)
  - price 20.43 -> 19.68 BOB/L effective 2027-03-04

### `P01_TRIGGER_EXCLUSIVE` — ANH rule proxy: MA7 with >5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.

Versions: `P01_TRIGGER_EXCLUSIVE.V1` from 2026-12-01 (adopted 2026-11-20T15:00:00Z, ASSUMED, 3854b65a180b4744)

Notices (2 of 58 epochs; status counts {'CHANGE': 2, 'NO_CHANGE': 56}):

- **2027-02-12** `CHANGE` 18.86 → **20.44** BOB/L · cutoff 2027-02-11T16:00:00+00:00 (2027-02-11) · published 2027-02-11T22:00:00+00:00 · notice 1 d · version `P01_TRIGGER_EXCLUSIVE.V1` (3854b65a180b4744) · decision `fa4e88a8954a0431`
  - benchmark window: 7 quotes 2027-02-02..2027-02-10, mean 4.2006 USD/gal; FX 11.7500 BOB/USD; S02 gross 20.4353485 → 20.44 (ASSUMED, claim SYNTHETIC)
  - S02 gross 20.435349 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved 5.0150% vs 4.0000 (fires when |change| > 5.00%, ASSUMED)
  - price 18.86 -> 20.44 BOB/L effective 2027-02-12
- **2027-03-04** `CHANGE` 20.44 → **19.68** BOB/L · cutoff 2027-03-03T16:00:00+00:00 (2027-03-03) · published 2027-03-03T22:00:00+00:00 · notice 1 d · version `P01_TRIGGER_EXCLUSIVE.V1` (3854b65a180b4744) · decision `9888270be1747f80`
  - benchmark window: 7 quotes 2027-02-22..2027-03-02, mean 3.9900 USD/gal; FX 11.7500 BOB/USD; S02 gross 19.6839612 → 19.68 (ASSUMED, claim SYNTHETIC)
  - S02 gross 19.683961 BOB/L, claim SYNTHETIC
  - IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)
  - rounding ASSUMED (HALF_UP to 0.01); not the effective regulatory sequence
  - weakest input evidence (SYNTHETIC): BENCHMARK
  - tax rule TAX_IVA13_INCL_ASSUMED is ASSUMED: tax interpretation unverified
  - trigger: benchmark moved -5.0136% vs 4.2006 (fires when |change| > 5.00%, ASSUMED)
  - price 20.44 -> 19.68 BOB/L effective 2027-03-04

### `P01_EXACT_REQUEST` — ANH rule exact replay: MA7 with ≥5% trigger, daily evaluation

Legal gate `P01_ANH_REPLAY`: **BLOCKED** → label **ANH_PROXY**.
_EXACT replay requested but P01_ANH_REPLAY is BLOCKED: no decision and no price is produced_

Gaps:

- LEGAL_SET: instrument DS_5716: REFERENCED
- LEGAL_SET: instrument DS_5741: REFERENCED
- LEGAL_SET: instrument DS_5729: REPORTED_ONLY
- LEGAL_SET: instrument DS_5740: REPORTED_ONLY
- LEGAL_SET: instrument DS_5764: REPORTED_ONLY
- LEGAL_SET: instrument RM_177_2026: REFERENCED
- LEGAL_SET: instrument RAN_0048_2026: REPORTED_ONLY
- LEGAL_SET: instrument RAN_0050_2026: REPORTED_ONLY
- BENCHMARK_QUOTES: series ARGUS_ULSD_COLONIAL_62_D: source ARGUS_ULSD_COLONIAL_62 MISSING
- OFFICIAL_FX: series BCB_OFFICIAL_FX_D: source BCB_FX REFERENCED
- CALCULATION_TAPE: source ANH_CALCULATION_TAPE: MISSING

