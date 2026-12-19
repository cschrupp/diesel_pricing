# S04 supply and FX constraint `bad171df1bf49bb4`

S04 evidence: physical and FX supply constraint on synthetic fixtures (E22-E26) and a national USD-quota scenario

Overall status **PASS**. National aggregate research model on synthetic or scenario inputs, not an operational supply plan. Litres and amounts are exact decimals, shown rounded.

## `E22_MASS_BALANCE` — E22: hand inventory with two arrivals, daily domestic output, a full tank and a loss

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-10 · storage 1,000,000 L · rationing PRO_RATA

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 51 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 645000 = open 400000 + discharged 950000 + domestic 300000 − sold 1000000 − losses 5000; layers 645000; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 1000000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 2 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['356400', '1350000'] vs layers ['356400', '1350000']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 0 USD for cargo not arrived; open claims on suppliers 0 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 1350000 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 0 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'IMPORTED': '850000', 'DOMESTIC': '150000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 1,000,000 |
| Sold | 1,000,000 |
| **Unserved** | **0** |
| Service ratio | 1.0000 |
| Eligible requested / sold / unserved | 800,000 / 800,000 / 0 |
| Stockout days (first, longest run) | 0 (—, 0) |
| Zero-demand days | 0 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 400,000 |
| Imports ordered | 950,000 |
| accepted on arrival | 950,000 |
| discharged into storage | 950,000 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 0 / 0 / 0 |
| Domestic output (curtailed) | 300,000 (0) |
| Losses | 5,000 |
| Closing stock | 645,000 |
| Sold imported / domestic | 850,000 / 150,000 |
| Eligible sold imported / domestic | 670,000 / 130,000 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 0 |
| USD bought | 0.00 |
| Days with a USD gap (max gap) | 0 (0.00) |
| Gap days when BOB on hand would have bought the gap | 0 |
| Largest BOB balance on a gap day | 0.00 |
| Lot wait days: STORAGE_FULL | 1 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|
| L1 | ROUTE_A | ON_ARRIVAL | 500,000 | 360,000.00 | 2026-12-05 | 2026-12-05 | 0 | DISCHARGED | 360,000.00 | 0.00 | — |
| L2 | ROUTE_A | ON_ARRIVAL | 450,000 | 324,000.00 | 2026-12-06 | 2026-12-06 | 0 | DISCHARGED | 324,000.00 | 0.00 | STORAGE_FULL 1 |

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 400,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 330,000 | 3.30 | 0.00 | 11,641,000.00 | — |
| 2026-12-02 | 330,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 260,000 | 2.60 | 0.00 | 13,282,000.00 | — |
| 2026-12-03 | 260,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 190,000 | 1.90 | 0.00 | 14,923,000.00 | — |
| 2026-12-04 | 190,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 120,000 | 1.20 | 0.00 | 16,564,000.00 | — |
| 2026-12-05 | 120,000 | 500,000 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 550,000 | 5.50 | 0.00 | 18,205,000.00 | — |
| 2026-12-06 | 550,000 | 420,000 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 900,000 | 9.00 | 0.00 | 19,576,000.00 | L2 (STORAGE_FULL) |
| 2026-12-07 | 900,000 | 30,000 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 860,000 | 8.60 | 0.00 | 20,947,000.00 | — |
| 2026-12-08 | 860,000 | 0 | 30,000 | 5,000 | 100,000 | 100,000 | 0 | 0 | 785,000 | 7.85 | 0.00 | 22,318,000.00 | — |
| 2026-12-09 | 785,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 715,000 | 7.15 | 0.00 | 23,689,000.00 | — |
| 2026-12-10 | 715,000 | 0 | 30,000 | 0 | 100,000 | 100,000 | 0 | 0 | 645,000 | 6.45 | 0.00 | 25,060,000.00 | — |

End cash: 25,060,000.00 BOB, 316,000.00 USD; open supplier claims 0.00 USD; import invoices outstanding 0.00 USD; domestic payable 1,350,000.00 BOB; unpaid prepayments 0.00 USD.

## `E23_FX_FREEZE` — E23: prepaid cargo blocked by an FX freeze while BOB cash is ample, then a USD quota

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-16 · storage 2,000,000 L · rationing PRO_RATA

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 26 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 200000 = open 600000 + discharged 500000 + domestic 0 − sold 900000 − losses 0; layers 200000; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 2000000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 1 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['144000', '0'] vs layers ['144000', '0']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 0 USD for cargo not arrived; open claims on suppliers 0 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 0 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 8 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'IMPORTED': '900000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 1,600,000 |
| Sold | 900,000 |
| **Unserved** | **700,000** |
| Service ratio | 0.5625 |
| Eligible requested / sold / unserved | 1,280,000 / 720,000 / 560,000 |
| Stockout days (first, longest run) | 7 (2026-12-07, 7) |
| Zero-demand days | 0 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 600,000 |
| Imports ordered | 500,000 |
| accepted on arrival | 500,000 |
| discharged into storage | 500,000 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 0 / 0 / 0 |
| Domestic output (curtailed) | 0 (0) |
| Losses | 0 |
| Closing stock | 200,000 |
| Sold imported / domestic | 900,000 / 0 |
| Eligible sold imported / domestic | 720,000 / 0 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 7 |
| USD bought | 360,000.00 |
| Days with a USD gap (max gap) | 8 (360,000.00) |
| Gap days when BOB on hand would have bought the gap | 8 |
| Largest BOB balance on a gap day | 59,846,000.00 |
| Obligation-days short: FX_FROZEN | 7 |
| Obligation-days short: FX_QUOTA_EXHAUSTED | 1 |
| Lot wait days: FX_FROZEN | 7 |
| Lot wait days: FX_QUOTA_EXHAUSTED | 1 |
| Stockout days with a late lot: FX_FROZEN | 7 |
| Stockout days with a late lot: FX_QUOTA_EXHAUSTED | 6 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|
| P1 | ROUTE_A | PREPAY | 500,000 | 360,000.00 | 2026-12-06 | 2026-12-14 | 8 | DISCHARGED | 360,000.00 | 0.00 | FX_FROZEN 7, FX_QUOTA_EXHAUSTED 1 |

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 600,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 500,000 | 5.00 | 360,000.00 | 51,641,000.00 | — |
| 2026-12-02 | 500,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 400,000 | 4.00 | 360,000.00 | 53,282,000.00 | — |
| 2026-12-03 | 400,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 300,000 | 3.00 | 360,000.00 | 54,923,000.00 | — |
| 2026-12-04 | 300,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 200,000 | 2.00 | 360,000.00 | 56,564,000.00 | — |
| 2026-12-05 | 200,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 100,000 | 1.00 | 360,000.00 | 58,205,000.00 | — |
| 2026-12-06 | 100,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 0 | 0.00 | 360,000.00 | 59,846,000.00 | P1 (FX_FROZEN) |
| 2026-12-07 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 360,000.00 | 59,846,000.00 | P1 (FX_FROZEN) |
| 2026-12-08 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 160,000.00 | 57,333,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-09 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 0.00 | 55,323,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-10 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 0.00 | 55,323,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-11 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 0.00 | 55,323,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-12 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 0.00 | 55,323,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-13 | 0 | 0 | 0 | 0 | 100,000 | 0 | 100,000 | 80,000 | 0 | 0.00 | 0.00 | 55,323,500.00 | P1 (FX_FROZEN/FX_QUOTA_EXHAUSTED) |
| 2026-12-14 | 0 | 500,000 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 400,000 | 4.00 | 0.00 | 56,964,500.00 | — |
| 2026-12-15 | 400,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 300,000 | 3.00 | 0.00 | 58,605,500.00 | — |
| 2026-12-16 | 300,000 | 0 | 0 | 0 | 100,000 | 100,000 | 0 | 0 | 200,000 | 2.00 | 0.00 | 60,246,500.00 | — |

End cash: 60,246,500.00 BOB, 0.00 USD; open supplier claims 0.00 USD; import invoices outstanding 0.00 USD; domestic payable 0.00 BOB; unpaid prepayments 0.00 USD.

## `E24_DISRUPTION` — E24: a route outage holds one cargo, a port delay holds another; stockout and unserved litres

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-15 · storage 2,000,000 L · rationing PRO_RATA

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 71 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 140000 = open 300000 + discharged 700000 + domestic 300000 − sold 1160000 − losses 0; layers 140000; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 2000000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 2 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['42000', '720000'] vs layers ['42000', '720000']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 0 USD for cargo not arrived; open claims on suppliers 0 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 900000 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 0 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'IMPORTED': '940000', 'DOMESTIC': '220000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 1,500,000 |
| Sold | 1,160,000 |
| **Unserved** | **340,000** |
| Service ratio | 0.7733 |
| Eligible requested / sold / unserved | 1,200,000 / 928,000 / 272,000 |
| Stockout days (first, longest run) | 5 (2026-12-04, 5) |
| Zero-demand days | 0 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 300,000 |
| Imports ordered | 700,000 |
| accepted on arrival | 700,000 |
| discharged into storage | 700,000 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 0 / 0 / 0 |
| Domestic output (curtailed) | 300,000 (0) |
| Losses | 0 |
| Closing stock | 140,000 |
| Sold imported / domestic | 940,000 / 220,000 |
| Eligible sold imported / domestic | 740,000 / 188,000 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 0 |
| USD bought | 0.00 |
| Days with a USD gap (max gap) | 0 (0.00) |
| Gap days when BOB on hand would have bought the gap | 0 |
| Largest BOB balance on a gap day | 0.00 |
| Lot wait days: CARGO_DELAY | 3 |
| Lot wait days: ROUTE_OUTAGE | 3 |
| Stockout days with a late lot: CARGO_DELAY | 1 |
| Stockout days with a late lot: ROUTE_OUTAGE | 3 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|
| A1 | ROUTE_A | ON_ARRIVAL | 400,000 | 280,000.00 | 2026-12-06 | 2026-12-09 | 3 | DISCHARGED | 280,000.00 | 0.00 | ROUTE_OUTAGE 3 |
| B1 | ROUTE_B | ON_ARRIVAL | 300,000 | 210,000.00 | 2026-12-08 | 2026-12-11 | 3 | DISCHARGED | 210,000.00 | 0.00 | CARGO_DELAY 3 |

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 300,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 220,000 | 2.20 | 0.00 | 6,641,000.00 | — |
| 2026-12-02 | 220,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 140,000 | 1.40 | 0.00 | 8,282,000.00 | — |
| 2026-12-03 | 140,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 60,000 | 0.60 | 0.00 | 9,923,000.00 | — |
| 2026-12-04 | 60,000 | 0 | 20,000 | 0 | 100,000 | 80,000 | 20,000 | 16,000 | 0 | 0.00 | 0.00 | 11,235,800.00 | — |
| 2026-12-05 | 0 | 0 | 20,000 | 0 | 100,000 | 20,000 | 80,000 | 64,000 | 0 | 0.00 | 0.00 | 11,564,000.00 | — |
| 2026-12-06 | 0 | 0 | 20,000 | 0 | 100,000 | 20,000 | 80,000 | 64,000 | 0 | 0.00 | 0.00 | 11,712,200.00 | A1 (ROUTE_OUTAGE) |
| 2026-12-07 | 0 | 0 | 20,000 | 0 | 100,000 | 20,000 | 80,000 | 64,000 | 0 | 0.00 | 0.00 | 11,860,400.00 | A1 (ROUTE_OUTAGE) |
| 2026-12-08 | 0 | 0 | 20,000 | 0 | 100,000 | 20,000 | 80,000 | 64,000 | 0 | 0.00 | 0.00 | 12,008,600.00 | A1 (ROUTE_OUTAGE), B1 (CARGO_DELAY) |
| 2026-12-09 | 0 | 400,000 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 320,000 | 3.20 | 0.00 | 13,469,600.00 | B1 (CARGO_DELAY) |
| 2026-12-10 | 320,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 240,000 | 2.40 | 0.00 | 14,930,600.00 | B1 (CARGO_DELAY) |
| 2026-12-11 | 240,000 | 300,000 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 460,000 | 4.60 | 0.00 | 16,391,600.00 | — |
| 2026-12-12 | 460,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 380,000 | 3.80 | 0.00 | 17,852,600.00 | — |
| 2026-12-13 | 380,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 300,000 | 3.00 | 0.00 | 19,313,600.00 | — |
| 2026-12-14 | 300,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 220,000 | 2.20 | 0.00 | 20,774,600.00 | — |
| 2026-12-15 | 220,000 | 0 | 20,000 | 0 | 100,000 | 100,000 | 0 | 0 | 140,000 | 1.40 | 0.00 | 22,235,600.00 | — |

End cash: 22,235,600.00 BOB, 510,000.00 USD; open supplier claims 0.00 USD; import invoices outstanding 0.00 USD; domestic payable 900,000.00 BOB; unpaid prepayments 0.00 USD.

## `E25_VOLUME` — E25: zero-demand days, eligible-first rationing, imported versus domestic and eligible litres

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-07 · storage 500,000 L · rationing ELIGIBLE_FIRST

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 8 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 0 = open 150000 + discharged 0 + domestic 0 − sold 150000 − losses 0; layers 0; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 500000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 0 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['0', '0'] vs layers ['0', '0']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 0 USD for cargo not arrived; open claims on suppliers 0 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 0 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 0 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'DOMESTIC': '50000', 'IMPORTED': '100000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 240,000 |
| Sold | 150,000 |
| **Unserved** | **90,000** |
| Service ratio | 0.6250 |
| Eligible requested / sold / unserved | 180,000 / 120,000 / 60,000 |
| Stockout days (first, longest run) | 2 (2026-12-04, 2) |
| Zero-demand days | 4 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 150,000 |
| Imports ordered | 0 |
| accepted on arrival | 0 |
| discharged into storage | 0 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 0 / 0 / 0 |
| Domestic output (curtailed) | 0 (0) |
| Losses | 0 |
| Closing stock | 0 |
| Sold imported / domestic | 100,000 / 50,000 |
| Eligible sold imported / domestic | 70,000 / 50,000 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 0 |
| USD bought | 0.00 |
| Days with a USD gap (max gap) | 0 (0.00) |
| Gap days when BOB on hand would have bought the gap | 0 |
| Largest BOB balance on a gap day | 0.00 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 150,000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 150,000 | — | 0.00 | 1,000,000.00 | — |
| 2026-12-02 | 150,000 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 150,000 | — | 0.00 | 1,000,000.00 | — |
| 2026-12-03 | 150,000 | 0 | 0 | 0 | 80,000 | 80,000 | 0 | 0 | 70,000 | 0.88 | 0.00 | 2,312,800.00 | — |
| 2026-12-04 | 70,000 | 0 | 0 | 0 | 80,000 | 70,000 | 10,000 | 0 | 0 | 0.00 | 0.00 | 3,461,500.00 | — |
| 2026-12-05 | 0 | 0 | 0 | 0 | 80,000 | 0 | 80,000 | 60,000 | 0 | 0.00 | 0.00 | 3,461,500.00 | — |
| 2026-12-06 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — | 0.00 | 3,461,500.00 | — |
| 2026-12-07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — | 0.00 | 3,461,500.00 | — |

End cash: 3,461,500.00 BOB, 0.00 USD; open supplier claims 0.00 USD; import invoices outstanding 0.00 USD; domestic payable 0.00 BOB; unpaid prepayments 0.00 USD.

## `E26_PAYMENT` — E26: prepayment then supplier default, quality rejections on prepaid and credit cargo, refunds and a write-off

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-20 · storage 2,000,000 L · rationing PRO_RATA

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 52 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 600000 = open 1200000 + discharged 400000 + domestic 0 − sold 1000000 − losses 0; layers 600000; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 2000000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 4 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['424000', '0'] vs layers ['424000', '0']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 0 USD for cargo not arrived; open claims on suppliers 100000 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 0 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 0 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'IMPORTED': '1000000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 1,000,000 |
| Sold | 1,000,000 |
| **Unserved** | **0** |
| Service ratio | 1.0000 |
| Eligible requested / sold / unserved | 800,000 / 800,000 / 0 |
| Stockout days (first, longest run) | 0 (—, 0) |
| Zero-demand days | 0 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 1,200,000 |
| Imports ordered | 1,600,000 |
| accepted on arrival | 400,000 |
| discharged into storage | 400,000 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 700,000 / 500,000 / 0 |
| Domestic output (curtailed) | 0 (0) |
| Losses | 0 |
| Closing stock | 600,000 |
| Sold imported / domestic | 1,000,000 / 0 |
| Eligible sold imported / domestic | 800,000 / 0 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 0 |
| USD bought | 0.00 |
| Days with a USD gap (max gap) | 0 (0.00) |
| Gap days when BOB on hand would have bought the gap | 0 |
| Largest BOB balance on a gap day | 0.00 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|
| PP1 | ROUTE_A | PREPAY | 500,000 | 350,000.00 | 2026-12-06 | — | — | DEFAULTED | 350,000.00 | 100,000.00 | — |
| PP2 | ROUTE_A | PREPAY | 300,000 | 216,000.00 | 2026-12-06 | 2026-12-06 | 0 | REJECTED | 216,000.00 | 0.00 | — |
| CR1 | ROUTE_A | ON_ARRIVAL | 400,000 | 284,000.00 | 2026-12-08 | 2026-12-08 | 0 | REJECTED | 0.00 | 0.00 | — |
| CR2 | ROUTE_A | ON_ARRIVAL | 400,000 | 284,000.00 | 2026-12-09 | 2026-12-09 | 0 | DISCHARGED | 284,000.00 | 0.00 | — |

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 1,200,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,150,000 | 23.00 | 0.00 | 820,500.00 | — |
| 2026-12-02 | 1,150,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,100,000 | 22.00 | 0.00 | 1,641,000.00 | — |
| 2026-12-03 | 1,100,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,050,000 | 21.00 | 0.00 | 2,461,500.00 | — |
| 2026-12-04 | 1,050,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,000,000 | 20.00 | 0.00 | 3,282,000.00 | — |
| 2026-12-05 | 1,000,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 950,000 | 19.00 | 0.00 | 4,102,500.00 | — |
| 2026-12-06 | 950,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 900,000 | 18.00 | 0.00 | 4,923,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION) |
| 2026-12-07 | 900,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 850,000 | 17.00 | 0.00 | 5,743,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION) |
| 2026-12-08 | 850,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 800,000 | 16.00 | 0.00 | 6,564,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-09 | 800,000 | 400,000 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,150,000 | 23.00 | 0.00 | 7,384,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-10 | 1,150,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,100,000 | 22.00 | 0.00 | 8,205,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-11 | 1,100,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,050,000 | 21.00 | 0.00 | 9,025,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-12 | 1,050,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 1,000,000 | 20.00 | 0.00 | 9,846,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-13 | 1,000,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 950,000 | 19.00 | 0.00 | 10,666,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-14 | 950,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 900,000 | 18.00 | 0.00 | 11,487,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-15 | 900,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 850,000 | 17.00 | 0.00 | 12,307,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-16 | 850,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 800,000 | 16.00 | 0.00 | 13,128,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-17 | 800,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 750,000 | 15.00 | 0.00 | 13,948,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-18 | 750,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 700,000 | 14.00 | 0.00 | 14,769,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-19 | 700,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 650,000 | 13.00 | 0.00 | 15,589,500.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |
| 2026-12-20 | 650,000 | 0 | 0 | 0 | 50,000 | 50,000 | 0 | 0 | 600,000 | 12.00 | 0.00 | 16,410,000.00 | PP1 (SUPPLIER_DEFAULT), PP2 (QUALITY_REJECTION), CR1 (QUALITY_REJECTION) |

End cash: 16,410,000.00 BOB, 1,566,000.00 USD; open supplier claims 100,000.00 USD; import invoices outstanding 0.00 USD; domestic payable 0.00 BOB; unpaid prepayments 0.00 USD.

**Rejected events**

- `DEF_CR2` 2026-12-12 SUPPLIER_DEFAULT: lot is DISCHARGED: a default applies only before arrival

## `NATIONAL_USD_QUOTA` — Scenario: national aggregate December 2026 at 7 M L/day when USD is rationed to 6 M a day

Status **PASS** · claim **SCENARIO** · 2026-12-01 to 2026-12-31 · storage 120,000,000 L · rationing PRO_RATA

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 211 entries; unbalanced [] |
| RUNNING_EQUALS_JOURNAL | PASS | differences [] |
| NO_NEGATIVE_CASH | PASS | negative after [] |
| MASS_BALANCE | PASS | close 14000000 = open 40000000 + discharged 100000000 + domestic 46500000 − sold 172500000 − losses 0; layers 14000000; bad days [] |
| STOCK_WITHIN_BOUNDS | PASS | 0 ≤ stock ≤ 120000000 L; violations [] |
| NO_DOUBLE_SALES | PASS | Σ draws = sold, sold ≤ requested and stock; problems [] |
| SERVICE_IDENTITY | PASS | requested = served + unserved; eligible within served and requested; bad [] |
| LOT_CONSERVATION | PASS | 8 lots; problems [] |
| FAILED_LOTS_ADD_NO_STOCK | PASS | rejected or defaulted lots with stock [] |
| INVENTORY_VALUE_MATCHES | PASS | INVENTORY ['16606250', '13500000'] vs layers ['16606250', '13500000']; cargo awaiting 0 |
| ADVANCES_AND_CLAIMS_RECONCILE | PASS | advances 53150000 USD for cargo not arrived; open claims on suppliers 0 USD |
| PAYABLES_RECONCILE | PASS | import invoices 0 USD, domestic 202500000 BOB |
| PREPAID_CARGO_PAID_BEFORE_DEPARTURE | PASS | departed unpaid [] |
| SHORTFALL_EXPLAINED | PASS | 62 obligation-days short, each with a cause; USD gap mismatches [] |
| FX_LEGS_LINKED | PASS | conversions with broken legs [] |
| FX_QUOTA_RESPECTED | PASS | USD bought beyond quota or while frozen [] |
| VOLUME_SPLIT | PASS | sold by origin {'IMPORTED': '127500000', 'DOMESTIC': '45000000'} |

**Service** (national aggregate)

| Measure | Value |
|---|---:|
| Requested litres | 217,000,000 |
| Sold | 172,500,000 |
| **Unserved** | **44,500,000** |
| Service ratio | 0.7949 |
| Eligible requested / sold / unserved | 217,000,000 / 172,500,000 / 44,500,000 |
| Stockout days (first, longest run) | 10 (2026-12-08, 5) |
| Zero-demand days | 0 |

**Volumes**

| Line | Litres |
|---|---:|
| Opening stock | 40,000,000 |
| Imports ordered | 200,000,000 |
| accepted on arrival | 100,000,000 |
| discharged into storage | 100,000,000 |
| waiting for storage | 0 |
| rejected / defaulted / not arrived | 0 / 0 / 100,000,000 |
| Domestic output (curtailed) | 46,500,000 (0) |
| Losses | 0 |
| Closing stock | 14,000,000 |
| Sold imported / domestic | 127,500,000 / 45,000,000 |
| Eligible sold imported / domestic | 127,500,000 / 45,000,000 |

**USD availability and cash failure causes**

| Measure | Value |
|---|---:|
| Days FX frozen | 0 |
| USD bought | 186,000,000.00 |
| Days with a USD gap (max gap) | 31 (91,700,000.00) |
| Gap days when BOB on hand would have bought the gap | 9 |
| Largest BOB balance on a gap day | 605,400,000.00 |
| Obligation-days short: FX_QUOTA_EXHAUSTED | 62 |
| Lot wait days: FX_QUOTA_EXHAUSTED | 62 |
| Stockout days with a late lot: FX_QUOTA_EXHAUSTED | 10 |

_A stockout day counts under every cause of every lot that was due by then and had not arrived; causes overlap and are not an additive attribution._

**Cargo lots**

| Lot | Route | Term | Litres | USD | Planned arrival | Arrived | Delay d | State | Paid | Claim open | Wait days |
|---|---|---|---:|---:|---|---|---:|---|---:|---:|---|
| N1 | ROUTE_A | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-08 | 2026-12-13 | 5 | DISCHARGED | 33,212,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 5 |
| N2 | ROUTE_B | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-12 | 2026-12-19 | 7 | DISCHARGED | 33,212,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 7 |
| N3 | ROUTE_A | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-16 | 2026-12-24 | 8 | DISCHARGED | 33,212,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 8 |
| N4 | ROUTE_B | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-20 | 2026-12-30 | 10 | DISCHARGED | 33,212,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 10 |
| N5 | ROUTE_A | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-24 | — | — | IN_TRANSIT | 33,212,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 11 |
| N6 | ROUTE_B | PREPAY | 25,000,000 | 33,212,500.00 | 2026-12-28 | — | — | ORDERED | 19,937,500.00 | 0.00 | FX_QUOTA_EXHAUSTED 11 |
| N7 | ROUTE_A | PREPAY | 25,000,000 | 33,212,500.00 | 2027-01-01 | — | — | ORDERED | 0.00 | 0.00 | FX_QUOTA_EXHAUSTED 7 |
| N8 | ROUTE_B | PREPAY | 25,000,000 | 33,212,500.00 | 2027-01-05 | — | — | ORDERED | 0.00 | 0.00 | FX_QUOTA_EXHAUSTED 3 |

**Daily supply** (litres)

| Day | Open | Discharged | Domestic | Lost | Requested | Sold | Unserved | Eligible unserved | Close | Cover d | USD gap | BOB cash | Late lots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2026-12-01 | 40,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 34,500,000 | 4.93 | 27,212,500.00 | 339,495,000.00 | — |
| 2026-12-02 | 34,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 29,000,000 | 4.14 | 21,212,500.00 | 378,990,000.00 | — |
| 2026-12-03 | 29,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 23,500,000 | 3.36 | 15,212,500.00 | 418,485,000.00 | — |
| 2026-12-04 | 23,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 18,000,000 | 2.57 | 9,212,500.00 | 457,980,000.00 | — |
| 2026-12-05 | 18,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 12,500,000 | 1.79 | 36,425,000.00 | 497,475,000.00 | — |
| 2026-12-06 | 12,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 7,000,000 | 1.00 | 30,425,000.00 | 536,970,000.00 | — |
| 2026-12-07 | 7,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 1,500,000 | 0.21 | 24,425,000.00 | 576,465,000.00 | — |
| 2026-12-08 | 1,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 3,000,000 | 4,000,000 | 4,000,000 | 0 | 0.00 | 18,425,000.00 | 550,320,000.00 | N1 (FX_QUOTA_EXHAUSTED) |
| 2026-12-09 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 45,637,500.00 | 499,560,000.00 | N1 (FX_QUOTA_EXHAUSTED) |
| 2026-12-10 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 39,637,500.00 | 448,800,000.00 | N1 (FX_QUOTA_EXHAUSTED) |
| 2026-12-11 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 33,637,500.00 | 398,040,000.00 | N1 (FX_QUOTA_EXHAUSTED) |
| 2026-12-12 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 27,637,500.00 | 347,280,000.00 | N1 (FX_QUOTA_EXHAUSTED), N2 (FX_QUOTA_EXHAUSTED) |
| 2026-12-13 | 0 | 25,000,000 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 19,500,000 | 2.79 | 54,850,000.00 | 386,775,000.00 | N2 (FX_QUOTA_EXHAUSTED) |
| 2026-12-14 | 19,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 14,000,000 | 2.00 | 48,850,000.00 | 426,270,000.00 | N2 (FX_QUOTA_EXHAUSTED) |
| 2026-12-15 | 14,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 8,500,000 | 1.21 | 42,850,000.00 | 465,765,000.00 | N2 (FX_QUOTA_EXHAUSTED) |
| 2026-12-16 | 8,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 3,000,000 | 0.43 | 36,850,000.00 | 491,760,000.00 | N2 (FX_QUOTA_EXHAUSTED), N3 (FX_QUOTA_EXHAUSTED) |
| 2026-12-17 | 3,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 4,500,000 | 2,500,000 | 2,500,000 | 0 | 0.00 | 64,062,500.00 | 476,730,000.00 | N2 (FX_QUOTA_EXHAUSTED), N3 (FX_QUOTA_EXHAUSTED) |
| 2026-12-18 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 58,062,500.00 | 412,470,000.00 | N2 (FX_QUOTA_EXHAUSTED), N3 (FX_QUOTA_EXHAUSTED) |
| 2026-12-19 | 0 | 25,000,000 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 19,500,000 | 2.79 | 52,062,500.00 | 438,465,000.00 | N3 (FX_QUOTA_EXHAUSTED) |
| 2026-12-20 | 19,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 14,000,000 | 2.00 | 46,062,500.00 | 464,460,000.00 | N3 (FX_QUOTA_EXHAUSTED), N4 (FX_QUOTA_EXHAUSTED) |
| 2026-12-21 | 14,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 8,500,000 | 1.21 | 73,275,000.00 | 490,455,000.00 | N3 (FX_QUOTA_EXHAUSTED), N4 (FX_QUOTA_EXHAUSTED) |
| 2026-12-22 | 8,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 3,000,000 | 0.43 | 67,275,000.00 | 516,450,000.00 | N3 (FX_QUOTA_EXHAUSTED), N4 (FX_QUOTA_EXHAUSTED) |
| 2026-12-23 | 3,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 4,500,000 | 2,500,000 | 2,500,000 | 0 | 0.00 | 61,275,000.00 | 501,420,000.00 | N3 (FX_QUOTA_EXHAUSTED), N4 (FX_QUOTA_EXHAUSTED) |
| 2026-12-24 | 0 | 25,000,000 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 19,500,000 | 2.79 | 55,275,000.00 | 527,415,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED) |
| 2026-12-25 | 19,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 14,000,000 | 2.00 | 82,487,500.00 | 553,410,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED) |
| 2026-12-26 | 14,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 8,500,000 | 1.21 | 76,487,500.00 | 579,405,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED) |
| 2026-12-27 | 8,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 3,000,000 | 0.43 | 70,487,500.00 | 605,400,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED) |
| 2026-12-28 | 3,000,000 | 0 | 1,500,000 | 0 | 7,000,000 | 4,500,000 | 2,500,000 | 2,500,000 | 0 | 0.00 | 64,487,500.00 | 590,370,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED), N6 (FX_QUOTA_EXHAUSTED) |
| 2026-12-29 | 0 | 0 | 1,500,000 | 0 | 7,000,000 | 1,500,000 | 5,500,000 | 5,500,000 | 0 | 0.00 | 91,700,000.00 | 526,110,000.00 | N4 (FX_QUOTA_EXHAUSTED), N5 (FX_QUOTA_EXHAUSTED), N6 (FX_QUOTA_EXHAUSTED) |
| 2026-12-30 | 0 | 25,000,000 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 19,500,000 | 2.79 | 85,700,000.00 | 552,105,000.00 | N5 (FX_QUOTA_EXHAUSTED), N6 (FX_QUOTA_EXHAUSTED) |
| 2026-12-31 | 19,500,000 | 0 | 1,500,000 | 0 | 7,000,000 | 7,000,000 | 0 | 0 | 14,000,000 | 2.00 | 79,700,000.00 | 578,100,000.00 | N5 (FX_QUOTA_EXHAUSTED), N6 (FX_QUOTA_EXHAUSTED) |

End cash: 578,100,000.00 BOB, 0.00 USD; open supplier claims 0.00 USD; import invoices outstanding 0.00 USD; domestic payable 202,500,000.00 BOB; unpaid prepayments 79,700,000.00 USD.

