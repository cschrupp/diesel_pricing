# S03 settlement ledger `7638a68fd783537c`

S03 evidence: fund settlement and dual-currency journal on synthetic fixtures (E15-E21), a reserve lifecycle and the 30 Nov 2026 reported price

Overall status **PASS**. Research bookkeeping on synthetic or reported inputs, not an official fiscal account. Amounts are exact decimals, displayed to two places; nothing is rounded to cents in the books.

S02 prices used:

- `GOV_2026_11_30`: net 16.41 BOB/L, VAT rate 0.13, REPORTED_BREAKDOWN, claim SCENARIO

## `E15_JOURNAL` — E15: known sales, VAT, settlement lag and claims in both directions

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2027-01-20

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 13 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 316400.0000 = Σ J 316400.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-12-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| S1 | 2026-12-02 | SALE | POSTED | J00004 J00005 | claim_j=1408200.0000, vat_per_l=2.4518, compensated_cost=15.00, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S1 |
| P1 | 2026-12-02 | PURCHASE | POSTED | J00006 | obligation=TRADE-P1 |
| S2 | 2026-12-03 | SALE | POSTED | J00007 J00008 | claim_j=-1091800.0000, vat_per_l=2.4518, compensated_cost=17.50, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S2 |
| V1 | 2026-12-31 | VAT_DECLARATION | POSTED | J00012 | period_end=2026-12-31, declared_on=2026-12-31, due=2027-01-15, output_vat=4903600.0000, input_credit=3900000, credit_used=3900000, net_due=1003600.0000, credit_carried=0, obligation=VAT-V1 |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S1 | 1,000,000 | 18.86 | 2.4518 | 15.0000 | 0.00 | 1,408,200.00 | explicit (SYNTHETIC) |
| S2 | 1,000,000 | 18.86 | 2.4518 | 17.5000 | 0.00 | -1,091,800.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S1 | IMPORTER → FUND | BOB | 1,408,200.00 | 1,408,200.00 | 0.00 | 2026-12-07 | PAID | 0 | 0 (—) | 0.00 |
| TRADE-P1 | IMPORTER → SUPPLIER_SYNTH | BOB | 33,900,000.00 | 33,900,000.00 | 0.00 | 2026-12-20 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-S2 | FUND → IMPORTER | BOB | 1,091,800.00 | 1,091,800.00 | 0.00 | 2026-12-08 | PAID | 0 | 0 (—) | 0.00 |
| VAT-V1 | IMPORTER → TREASURY | BOB | 1,003,600.00 | 1,003,600.00 | 0.00 | 2027-01-15 | PAID | 0 | 0 (—) | 0.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 2,000,000.00 | 0.00 | 0.00 | 2,000,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-07 | BOB | 2,000,000.00 | 1,408,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 3,408,200.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-08 | BOB | 3,408,200.00 | 0.00 | -1,091,800.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 2,316,400.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 2,316,400.00 | 2,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | IMPORTER | 3,500,000.00 | 1,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 11,003,600.00 | 8,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | FUND | 2,316,400.00 | 2,316,400.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | IMPORTER | 3,500,000.00 | 3,500,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | TREASURY | 11,003,600.00 | 8,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |
| 2027-01-20 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 4,903,600.00 |
| − input credits accrued | 3,900,000.00 |
| = net VAT accrued (treasury) | 1,003,600.00 |
| net VAT declared | 1,003,600.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 0.00 |
| **cash collected by treasury** | **1,003,600.00** |
| tax receivable outstanding | 0.00 |
| Fund net settlement Σ J | 316,400.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 2,316,400.00, IMPORTER 3,500,000.00, TREASURY 11,003,600.00; consolidated 14,820,000.00 BOB.

## `E16_LEVY` — E16: levy included in the pump price, inside and outside the VAT base

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 8 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 463900.0000 = Σ J 463900.0000; levy inside J 500000.00, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00002 | authorization=SYNTHETIC: reserve inception for the test fixture |
| S_IN | 2026-12-02 | SALE | POSTED | J00003 J00004 | claim_j=215700.0000, vat_per_l=2.4843, compensated_cost=16.41, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_IN |
| S_OUT | 2026-12-03 | SALE | POSTED | J00005 J00006 | claim_j=248200.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_OUT |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S_IN | 1,000,000 | 19.11 | 2.4843 | 16.4100 | 250,000.00 | 215,700.00 | explicit (SYNTHETIC) |
| S_OUT | 1,000,000 | 19.11 | 2.4518 | 16.4100 | 250,000.00 | 248,200.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S_IN | IMPORTER → FUND | BOB | 215,700.00 | 215,700.00 | 0.00 | 2026-12-07 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-S_OUT | IMPORTER → FUND | BOB | 248,200.00 | 248,200.00 | 0.00 | 2026-12-08 | PAID | 0 | 0 (—) | 0.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 500,000.00 | 0.00 | 0.00 | 500,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-07 | BOB | 500,000.00 | 215,700.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 715,700.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-08 | BOB | 715,700.00 | 248,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 963,900.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 963,900.00 | 500,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | IMPORTER | 32,820,000.00 | 0.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 5,936,100.00 | 500,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 4,936,100.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 4,936,100.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 4,936,100.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 4,936,100.00 |
| Fund net settlement Σ J | 463,900.00 |
| of which levy (inside J, not received twice) | 500,000.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 963,900.00, IMPORTER 32,820,000.00, TREASURY 5,936,100.00; consolidated 39,220,000.00 BOB.

## `E17_LIQUIDITY` — E17: fund owes more BOB than it holds and has no credit

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 6 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement -1091800.0000 = Σ J -1091800.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-12-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| S1 | 2026-12-03 | SALE | POSTED | J00004 J00005 | claim_j=-1091800.0000, vat_per_l=2.4518, compensated_cost=17.50, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S1 |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S1 | 1,000,000 | 18.86 | 2.4518 | 17.5000 | 0.00 | -1,091,800.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S1 | FUND → IMPORTER | BOB | 1,091,800.00 | 500,000.00 | 591,800.00 | 2026-12-08 | IN_ARREARS | 23 | 24 (2026-12-08) | 591,800.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 500,000.00 | 0.00 | 0.00 | 500,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-08 | BOB | 500,000.00 | 0.00 | -500,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-09 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-10 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-11 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-12 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-13 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-14 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-15 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-16 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-17 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-18 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-19 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-20 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-21 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-22 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-23 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-24 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-25 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-26 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-27 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-28 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-29 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-30 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |
| 2026-12-31 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 591,800.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | -591,800.00 | 0.00 | 0.00 | 24 (2026-12-08) | 591,800.00 | 0.00 | no |
| 2026-12 | IMPORTER | 18,500,000.00 | 1,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 3,451,800.00 | 500,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 2,451,800.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 2,451,800.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 2,451,800.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 2,451,800.00 |
| Fund net settlement Σ J | -1,091,800.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND -591,800.00, IMPORTER 18,500,000.00, TREASURY 3,451,800.00; consolidated 20,860,000.00 BOB.

## `E18_FX` — E18: USD purchase and sale with fees, then a mark change

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 4 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 2 trades; bad none |
| VALUATION_NOT_CASH | PASS | 1 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 0 = Σ J 0; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00002 | authorization=SYNTHETIC: reserve inception for the test fixture |
| FX1 | 2026-12-02 | FX_TRADE | POSTED | J00003 | bob_leg=1180000.00, usd_leg=100000, fee_bob=1180 |
| MARK1 | 2026-12-10 | FX_MARK | POSTED |  | valuation memo only; no journal cash entry |
| FX2 | 2026-12-15 | FX_TRADE | POSTED | J00004 | bob_leg=478000.00, usd_leg=40000, fee_bob=478 |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 5,000,000.00 | 0.00 | 0.00 | 5,000,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-02 | USD | 0.00 | 0.00 | 0.00 | 100,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 100,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-02 | BOB | 5,000,000.00 | 0.00 | -1,180.00 | 0.00 | -1,180,000.00 | 0.00 | 0.00 | 0.00 | 3,818,820.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-15 | USD | 100,000.00 | 0.00 | 0.00 | 0.00 | -40,000.00 | 0.00 | 0.00 | 0.00 | 60,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-15 | BOB | 3,818,820.00 | 0.00 | -478.00 | 478,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 4,296,342.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 5,016,342.00 | 3,818,820.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | IMPORTER | 0.00 | 0.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 10,000,000.00 | 5,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 60,000.00 | 0.00 | 0.00 | 0.00 | 0.00 (60,000.00) | 0.00 (60,000.00) |

**Valuation memos** (not cash)

| Day | Entity | USD position | Rate | Unrealized BOB |
|---|---|---:|---|---:|
| 2026-12-10 | FUND | 100,000.00 | 11.75 → 12.00 | 25,000.00 |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 0.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 0.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 0.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 0.00 |
| Fund net settlement Σ J | 0.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 1,658.00 |

NAV at mark 12.00: FUND 5,016,342.00, IMPORTER 0.00, TREASURY 10,000,000.00; consolidated 10,016,342.00 BOB.

## `E19_COLLATERAL` — E19: the same USD claimed by a margin call and a supplier invoice

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 7 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 0 = Σ J 0; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00002 | authorization=SYNTHETIC: reserve inception for the test fixture |
| CALL1 | 2026-12-05 | COLLATERAL_CALL | POSTED |  | memo obligation; paid into COLLATERAL_POSTED when cash allows |
| INV1 | 2026-12-06 | PURCHASE | POSTED | J00004 | obligation=TRADE-INV1 |
| REL1 | 2026-12-15 | COLLATERAL_RELEASE | POSTED | J00006 |  |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| COLLATERAL-CALL1 | FUND → CLEARING_BROKER_SYNTH | USD | 600,000.00 | 600,000.00 | 0.00 | 2026-12-05 | PAID | 0 | 0 (—) | 0.00 |
| TRADE-INV1 | FUND → SUPPLIER_SYNTH | USD | 700,000.00 | 700,000.00 | 0.00 | 2026-12-10 | PAID | 0 | 5 (2026-12-10) | 300,000.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | USD | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,000,000.00 | 0.00 | 0.00 | 1,000,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-05 | USD | 1,000,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | -600,000.00 | 0.00 | 400,000.00 | 600,000.00 | 0.00 | 0.00 |
| 2026-12-10 | USD | 400,000.00 | 0.00 | -400,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 |
| 2026-12-11 | USD | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 |
| 2026-12-12 | USD | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 |
| 2026-12-13 | USD | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 |
| 2026-12-14 | USD | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 |
| 2026-12-15 | USD | 0.00 | 0.00 | -300,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 600,000.00 | 300,000.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 3,525,000.00 | 0.00 | 0.00 | 5 (2026-12-10) | 0.00 | 300,000.00 | **yes** |
| 2026-12 | IMPORTER | 0.00 | 0.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 23,500,000.00 | 0.00 | 1,000,000.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 300,000.00 | 0.00 | 0.00 | 0.00 | 0.00 (300,000.00) | 0.00 (300,000.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 0.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 0.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 0.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 0.00 |
| Fund net settlement Σ J | 0.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 3,525,000.00, IMPORTER 0.00, TREASURY 23,500,000.00; consolidated 15,275,000.00 BOB.

## `E20_TAX` — E20: gross VAT, input credits carried forward and the treasury's cash lag

Status **PASS** · claim **SYNTHETIC** · 2026-11-01 to 2027-01-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 16 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement -3600.0000 = Σ J -3600.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-11-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-11-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-11-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| S_NOV | 2026-11-10 | SALE | POSTED | J00004 J00005 | claim_j=-1800.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_NOV |
| P_NOV | 2026-11-12 | PURCHASE | POSTED | J00006 | obligation=TRADE-P_NOV |
| V_NOV | 2026-12-05 | VAT_DECLARATION | POSTED | J00009 | period_end=2026-11-30, declared_on=2026-12-05, due=2026-12-20, output_vat=2451800.0000, input_credit=3000000, credit_used=2451800.0000, net_due=0.0000, credit_carried=548200.0000, obligation= |
| S_DEC | 2026-12-10 | SALE | POSTED | J00010 J00011 | claim_j=-1800.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_DEC |
| P_DEC | 2026-12-12 | PURCHASE | POSTED | J00012 | obligation=TRADE-P_DEC |
| V_DEC | 2027-01-05 | VAT_DECLARATION | POSTED | J00015 | period_end=2026-12-31, declared_on=2027-01-05, due=2027-01-20, output_vat=2451800.0000, input_credit=1500000, credit_used=2048200.0000, net_due=403600.0000, credit_carried=0.0000, obligation=VAT-V_DEC |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S_NOV | 1,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -1,800.00 | explicit (SYNTHETIC) |
| S_DEC | 1,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -1,800.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S_NOV | FUND → IMPORTER | BOB | 1,800.00 | 1,800.00 | 0.00 | 2026-11-15 | PAID | 0 | 0 (—) | 0.00 |
| TRADE-P_NOV | IMPORTER → SUPPLIER_SYNTH | BOB | 23,000,000.00 | 23,000,000.00 | 0.00 | 2026-11-30 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-S_DEC | FUND → IMPORTER | BOB | 1,800.00 | 1,800.00 | 0.00 | 2026-12-15 | PAID | 0 | 0 (—) | 0.00 |
| TRADE-P_DEC | IMPORTER → SUPPLIER_SYNTH | BOB | 11,500,000.00 | 11,500,000.00 | 0.00 | 2026-12-31 | PAID | 0 | 0 (—) | 0.00 |
| VAT-V_DEC | IMPORTER → TREASURY | BOB | 403,600.00 | 403,600.00 | 0.00 | 2027-01-20 | PAID | 0 | 0 (—) | 0.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 100,000.00 | 0.00 | 0.00 | 100,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-11-15 | BOB | 100,000.00 | 0.00 | -1,800.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 98,200.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-15 | BOB | 98,200.00 | 0.00 | -1,800.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 96,400.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-11 | FUND | 98,200.00 | 98,200.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-11 | IMPORTER | 36,410,000.00 | 35,861,800.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-11 | TREASURY | 451,800.00 | 900,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | FUND | 96,400.00 | 96,400.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | IMPORTER | 42,820,000.00 | 35,861,800.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 1,403,600.00 | 900,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | FUND | 96,400.00 | 96,400.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | IMPORTER | 42,820,000.00 | 42,820,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | TREASURY | 1,403,600.00 | 900,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-11-30 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |
| 2027-01-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 4,903,600.00 |
| − input credits accrued | 4,500,000.00 |
| = net VAT accrued (treasury) | 403,600.00 |
| net VAT declared | 403,600.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 0.00 |
| **cash collected by treasury** | **403,600.00** |
| tax receivable outstanding | 0.00 |
| Fund net settlement Σ J | -3,600.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 96,400.00, IMPORTER 42,820,000.00, TREASURY 1,403,600.00; consolidated 44,220,000.00 BOB.

## `E21_TIMING` — E21: mid-month shortfall cured by a later receipt

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 10 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 316400.0000 = Σ J 316400.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-12-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| S_POS | 2026-12-01 | SALE | POSTED | J00004 J00005 | claim_j=1408200.0000, vat_per_l=2.4518, compensated_cost=15.00, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_POS |
| S_NEG | 2026-12-02 | SALE | POSTED | J00006 J00007 | claim_j=-1091800.0000, vat_per_l=2.4518, compensated_cost=17.50, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_NEG |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S_POS | 1,000,000 | 18.86 | 2.4518 | 15.0000 | 0.00 | 1,408,200.00 | explicit (SYNTHETIC) |
| S_NEG | 1,000,000 | 18.86 | 2.4518 | 17.5000 | 0.00 | -1,091,800.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S_POS | IMPORTER → FUND | BOB | 1,408,200.00 | 1,408,200.00 | 0.00 | 2026-12-20 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-S_NEG | FUND → IMPORTER | BOB | 1,091,800.00 | 1,091,800.00 | 0.00 | 2026-12-15 | PAID | 0 | 5 (2026-12-15) | 91,800.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,000,000.00 | 0.00 | 0.00 | 1,000,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-15 | BOB | 1,000,000.00 | 0.00 | -1,000,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 91,800.00 | 0.00 |
| 2026-12-16 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 91,800.00 | 0.00 |
| 2026-12-17 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 91,800.00 | 0.00 |
| 2026-12-18 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 91,800.00 | 0.00 |
| 2026-12-19 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 91,800.00 | 0.00 |
| 2026-12-20 | BOB | 0.00 | 1,408,200.00 | -91,800.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,316,400.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 1,316,400.00 | 0.00 | 0.00 | 5 (2026-12-15) | 91,800.00 | 0.00 | **yes** |
| 2026-12 | IMPORTER | 33,500,000.00 | 19,860,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 9,903,600.00 | 4,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 4,903,600.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 4,903,600.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 4,903,600.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 4,903,600.00 |
| Fund net settlement Σ J | 316,400.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 1,316,400.00, IMPORTER 33,500,000.00, TREASURY 9,903,600.00; consolidated 43,720,000.00 BOB.

## `LIFECYCLE` — Reserve inception, finite credit, arrears beyond the limit, repayment and closure

Status **PASS** · claim **SYNTHETIC** · 2026-12-01 to 2026-12-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 15 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | FAC_SYNTH drawn 0 ≤ 500000 |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement 316400.0000 = Σ J 316400.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-12-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| FAC1 | 2026-12-01 | CREDIT_FACILITY | POSTED |  | facility registered; draws only on shortfall (auto_draw) and within limit |
| S_NEG | 2026-12-02 | SALE | POSTED | J00004 J00005 | claim_j=-1091800.0000, vat_per_l=2.4518, compensated_cost=17.50, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_NEG |
| S_POS | 2026-12-05 | SALE | POSTED | J00006 J00007 | claim_j=1408200.0000, vat_per_l=2.4518, compensated_cost=15.00, cost_source=explicit (SYNTHETIC), obligation=CLAIM-S_POS |
| CLOSE1 | 2026-12-22 | RESERVE_CLOSURE | BLOCKED |  | FAC_SYNTH: drawn 500000, interest 1333.33 |
| REPAY1 | 2026-12-23 | CREDIT_REPAY | POSTED | J00014 | interest=1444.44, principal=500000 |
| CLOSE2 | 2026-12-24 | RESERVE_CLOSURE | POSTED | J00015 | authorization=SYNTHETIC: wind-down test, returned_BOB=614955.5600, seed_BOB=300000, result_BOB=314955.5600 |
| S_AFTER | 2026-12-28 | SALE | REJECTED |  | fund closed by reserve closure: no counterparty for the claim |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| S_NEG | 1,000,000 | 18.86 | 2.4518 | 17.5000 | 0.00 | -1,091,800.00 | explicit (SYNTHETIC) |
| S_POS | 1,000,000 | 18.86 | 2.4518 | 15.0000 | 0.00 | 1,408,200.00 | explicit (SYNTHETIC) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-S_NEG | FUND → IMPORTER | BOB | 1,091,800.00 | 1,091,800.00 | 0.00 | 2026-12-10 | PAID | 0 | 10 (2026-12-10) | 291,800.00 |
| CLAIM-S_POS | IMPORTER → FUND | BOB | 1,408,200.00 | 1,408,200.00 | 0.00 | 2026-12-20 | PAID | 0 | 0 (—) | 0.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 300,000.00 | 0.00 | 0.00 | 300,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-10 | BOB | 300,000.00 | 0.00 | -800,000.00 | 0.00 | 0.00 | 500,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-11 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-12 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-13 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-14 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-15 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-16 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-17 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-18 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-19 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 291,800.00 | 500,000.00 |
| 2026-12-20 | BOB | 0.00 | 1,408,200.00 | -291,800.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,116,400.00 | 0.00 | 0.00 | 500,000.00 |
| 2026-12-23 | BOB | 1,116,400.00 | 0.00 | -1,444.44 | 0.00 | 0.00 | -500,000.00 | 0.00 | 0.00 | 614,955.56 | 0.00 | 0.00 | 0.00 |
| 2026-12-24 | BOB | 614,955.56 | 0.00 | 0.00 | 0.00 | 0.00 | -614,955.56 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 0.00 | 0.00 | 0.00 | 10 (2026-12-10) | 291,800.00 | 0.00 | no |
| 2026-12 | IMPORTER | 34,500,000.00 | 2,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 10,218,555.56 | 4,700,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 4,903,600.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 4,903,600.00 |
| net VAT declared | 0.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 4,903,600.00 |
| **cash collected by treasury** | **0.00** |
| tax receivable outstanding | 4,903,600.00 |
| Fund net settlement Σ J | 316,400.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 1,444.44 |
| Fund FX fees | 0.00 |

Reserve closed 2026-12-24: authorization=SYNTHETIC: wind-down test, returned_BOB=614955.5600, seed_BOB=300000, result_BOB=314955.5600

NAV at mark 11.75: FUND 0.00, IMPORTER 34,500,000.00, TREASURY 10,218,555.56; consolidated 44,718,555.56 BOB.

## `GOV_DEC_2026` — Posted Bs 18.86 against the government's reported 16.41 net cost, four weeks at 7 M L/day

Status **PASS** · claim **SCENARIO** · 2026-12-01 to 2027-01-31

**Identity checks**

| Check | Result | Detail |
|---|---|---|
| JOURNAL_BALANCED | PASS | 17 entries; unbalanced none |
| RUNNING_EQUALS_JOURNAL | PASS | running balances equal journal sums |
| CASH_IDENTITY | PASS | Cash_close = Cash_open + receipts − payments ± conversions + external funding ± collateral, every day; failures none |
| NO_NEGATIVE_CASH | PASS | unrestricted cash ≥ 0 every day (shortfalls stay unpaid); none |
| CREDIT_WITHIN_LIMIT | PASS | no facility |
| CLAIMS_RECONCILE | PASS | register = payables/receivables, inter-entity mirror, amount = paid + written off + outstanding; ok |
| NO_SILENT_WRITEOFF | PASS | every write-off has an authorized WRITE_OFF event; ok |
| COLLATERAL_NOT_SPENT | PASS | encumbered cash only leaves through a release; mismatches none, misuse none |
| FX_LEGS_LINKED | PASS | 0 trades; bad none |
| VALUATION_NOT_CASH | PASS | 0 valuation memos; no FX_MARK produced a journal entry |
| LEVY_COUNTED_ONCE | PASS | fund net settlement -352800.0000 = Σ J -352800.0000; levy inside J 0, no separate levy receipt exists |
| VAT_CREDIT_NOT_CASH | PASS | VAT declarations move no cash; ok |
| SHORTFALL_RECORDED | PASS | late payments without a shortfall record: none |

**Per-event audit**

| Event | Date | Type | Status | Entries | Reasons / detail |
|---|---|---|---|---|---|
| OPEN_T | 2026-12-01 | OPENING | POSTED | J00001 |  |
| OPEN_I | 2026-12-01 | OPENING | POSTED | J00002 |  |
| SEED | 2026-12-01 | CAPITAL_INJECTION | POSTED | J00003 | authorization=SYNTHETIC: reserve inception for the test fixture |
| WK1 | 2026-12-07 | SALE | POSTED | J00004 J00005 | claim_j=-88200.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO), obligation=CLAIM-WK1 |
| WK2 | 2026-12-14 | SALE | POSTED | J00006 J00007 | claim_j=-88200.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO), obligation=CLAIM-WK2 |
| WK3 | 2026-12-21 | SALE | POSTED | J00009 J00010 | claim_j=-88200.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO), obligation=CLAIM-WK3 |
| WK4 | 2026-12-28 | SALE | POSTED | J00012 J00013 | claim_j=-88200.0000, vat_per_l=2.4518, compensated_cost=16.41, cost_source=S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO), obligation=CLAIM-WK4 |
| V_DEC | 2026-12-31 | VAT_DECLARATION | POSTED | J00015 | period_end=2026-12-31, declared_on=2026-12-31, due=2027-01-20, output_vat=480552800.0000, input_credit=0, credit_used=0, net_due=480552800.0000, credit_carried=0, obligation=VAT-V_DEC |

**Sales and claims** (J = q × (P − T − C); + owed to the fund)

| Sale | Litres | P | T | C | Levy (inside J) | J | Cost source |
|---|---:|---:|---:|---:|---:|---:|---|
| WK1 | 49,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -88,200.00 | S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO) |
| WK2 | 49,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -88,200.00 | S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO) |
| WK3 | 49,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -88,200.00 | S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO) |
| WK4 | 49,000,000 | 18.86 | 2.4518 | 16.4100 | 0.00 | -88,200.00 | S02 GOV_2026_11_30 net (REPORTED_BREAKDOWN, claim SCENARIO) |

**Obligations** (state and days outstanding at tape end; shortfall history kept)

| Obligation | Debtor → creditor | Ccy | Amount | Paid | Outstanding | Due | State | Days past due | Shortfall days (first) | Max shortfall |
|---|---|---|---:|---:|---:|---|---|---:|---|---:|
| CLAIM-WK1 | FUND → IMPORTER | BOB | 88,200.00 | 88,200.00 | 0.00 | 2026-12-14 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-WK2 | FUND → IMPORTER | BOB | 88,200.00 | 88,200.00 | 0.00 | 2026-12-21 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-WK3 | FUND → IMPORTER | BOB | 88,200.00 | 88,200.00 | 0.00 | 2026-12-28 | PAID | 0 | 0 (—) | 0.00 |
| CLAIM-WK4 | FUND → IMPORTER | BOB | 88,200.00 | 88,200.00 | 0.00 | 2027-01-04 | PAID | 0 | 0 (—) | 0.00 |
| VAT-V_DEC | IMPORTER → TREASURY | BOB | 480,552,800.00 | 480,552,800.00 | 0.00 | 2027-01-20 | PAID | 0 | 0 (—) | 0.00 |

**Daily cash ladder, fund** (days with movement)

| Day | Ccy | Open | Receipts | Payments | Conv in | Conv out | External | Encumber | Release | Close | Collateral | Arrears | Credit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-01 | BOB | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 5,000,000.00 | 0.00 | 0.00 | 5,000,000.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-14 | BOB | 5,000,000.00 | 0.00 | -88,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 4,911,800.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-21 | BOB | 4,911,800.00 | 0.00 | -88,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 4,823,600.00 | 0.00 | 0.00 | 0.00 |
| 2026-12-28 | BOB | 4,823,600.00 | 0.00 | -88,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 4,735,400.00 | 0.00 | 0.00 | 0.00 |
| 2027-01-04 | BOB | 4,735,400.00 | 0.00 | -88,200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 4,647,200.00 | 0.00 | 0.00 | 0.00 |

**Month-end versus intramonth** (a positive month end must not hide a day in arrears)

| Month | Entity | Month-end NAV (BOB) | Min cash BOB | Min cash USD | Days in arrears (first) | Max arrears BOB | Max arrears USD | Month end alone hides it |
|---|---|---:|---:|---:|---|---:|---:|---|
| 2026-12 | FUND | 4,647,200.00 | 4,735,400.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | IMPORTER | 3,266,360,000.00 | 50,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2026-12 | TREASURY | 490,552,800.00 | 5,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | FUND | 4,647,200.00 | 4,647,200.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | IMPORTER | 3,266,360,000.00 | 3,266,360,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |
| 2027-01 | TREASURY | 490,552,800.00 | 5,000,000.00 | 0.00 | 0 (—) | 0.00 | 0.00 | no |

**Fund USD ladder**

| As of | Unrestricted | Encumbered | Credit headroom | Past due | Due ≤30d (gap) | Due ≤90d (gap) |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |
| 2027-01-31 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 (0.00) | 0.00 (0.00) |

**Fiscal bridge**

| Line | BOB |
|---|---:|
| Gross output VAT (model) | 480,552,800.00 |
| − input credits accrued | 0.00 |
| = net VAT accrued (treasury) | 480,552,800.00 |
| net VAT declared | 480,552,800.00 |
| credit carried forward | 0.00 |
| output VAT not yet declared | 0.00 |
| **cash collected by treasury** | **480,552,800.00** |
| tax receivable outstanding | 0.00 |
| Fund net settlement Σ J | -352,800.00 |
| of which levy (inside J, not received twice) | 0.00 |
| Fund interest cost | 0.00 |
| Fund FX fees | 0.00 |

NAV at mark 11.75: FUND 4,647,200.00, IMPORTER 3,266,360,000.00, TREASURY 490,552,800.00; consolidated 3,756,560,000.00 BOB.

