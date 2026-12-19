# S03 evidence

| Run | How produced | Contents |
|---|---|---|
| [`7638a68fd783537c`](evidence/7638a68fd783537c/LEDGER.md) | `uv run python -m bdpl ledger --store /tmp/empty run --out docs/slices/S03/evidence` on 2026-12-19, offline, tracked S01 fixture and S02 sheet only | 9 books: E15–E21 fixtures, reserve lifecycle, 30 Nov 2026 reported price over December |

Files: `report.json` (every journal entry, obligation, daily cash row, NAV, valuation memo and audit
record, exact decimals as strings), `LEDGER.md` (readable report), `journal.csv` (one row per
posting) and `SHA256SUMS`. The run ID is a digest of the plan, every tape and S02 sheet, the
`bdpl.ledger` and `bdpl.pricing` source, the cited legal instruments and the S01 observations used.
CI (`.github/workflows/s03.yml`) recomputes it and checks the committed `SHA256SUMS`;
`test_committed_evidence_matches` compares the committed `report.json` with a fresh run field by field.

## Identity checks (all 9 books PASS)

`JOURNAL_BALANCED`, `RUNNING_EQUALS_JOURNAL`, `CASH_IDENTITY` (every day, every entity and currency),
`NO_NEGATIVE_CASH`, `CREDIT_WITHIN_LIMIT`, `CLAIMS_RECONCILE`, `NO_SILENT_WRITEOFF`,
`COLLATERAL_NOT_SPENT`, `FX_LEGS_LINKED`, `VALUATION_NOT_CASH`, `LEVY_COUNTED_ONCE`,
`VAT_CREDIT_NOT_CASH`, `SHORTFALL_RECORDED`. They are recomputed from the journal and the obligation
register, not from the engine's running totals; unit tests tamper with a book and show each check fail.

## Headline results (research bookkeeping on synthetic or reported inputs)

| Book | What it shows | Claim |
|---|---|---|
| E15_JOURNAL | J = +1,408,200 owed to the fund (paid 7 Dec) and −1,091,800 owed by it (paid 8 Dec); VAT 4,903,600 − credits 3,900,000 = 1,003,600 paid 15 Jan. Final cash fund 2,316,400, importers 3,500,000, treasury 9,003,600, matching the independent oracle | SYNTHETIC |
| E16_LEVY | Levy 0.25 inside P: J = 215,700 (levy in VAT base) and 248,200 (outside). Levy 500,000 sits inside J; fund receipts = Σ J, no second receipt | SYNTHETIC |
| E17_LIQUIDITY | Fund owes 1,091,800 with 500,000 and no credit: pays 500,000, cash stays 0, 591,800 unpaid 23 days past due at month end; fund NAV −591,800 | SYNTHETIC |
| E18_FX | Buy 100,000 USD at 11.80 (+1,180 fee), sell 40,000 at 11.95 (−478 fee): linked FX_POSITION legs; mark 11.75 → 12.00 is a 25,000 BOB memo, cash unchanged | SYNTHETIC |
| E19_COLLATERAL | 600,000 of 1,000,000 USD posted as margin; the 700,000 invoice due 10 Dec gets 400,000, the rest only after the 15 Dec release (5 days short) | SYNTHETIC |
| E20_TAX | Nov credits exceed output VAT: 0 due, 548,200 carried; Dec 403,600 paid 20 Jan. Gross VAT 4,903,600 vs credits 4,500,000 vs treasury cash 403,600, each shown separately | SYNTHETIC |
| E21_TIMING | 91,800 unpaid 15–19 Dec, cured by a receipt on 20 Dec; December ends with fund NAV 1,316,400 and no arrears, and the report still flags 5 days in arrears | SYNTHETIC |
| LIFECYCLE | 300,000 seed + 500,000 facility pay 800,000 of 1,091,800; closure blocked while credit is drawn; after repayment (interest 1,444.44) the fund returns 614,955.56; a later sale's claim is rejected (no fund) | SYNTHETIC |
| GOV_DEC_2026 | At the posted 18.86 and reported 16.41 net cost, J = −0.0018 BOB/L (the two-decimal rounding of 18.8620…): the fund pays 88,200 a week at 7 M L/day | SCENARIO |

None of these is an official fiscal figure. Amounts are exact decimals; only facility interest is
rounded (to centavos). IEHD is excluded everywhere (S02 residual).
