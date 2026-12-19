# S03 — Fund settlement and dual-currency journal

Status: **accepted by the owner with explicit residuals on 2026-12-19** ([record](ACCEPTANCE.md)).
Contract in [R2 SLICES.md §S03](../../design/R2/SLICES.md) and R2 §4.2; evaluations E15–E21 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); decision D03 in the
[G0 record](../../design/G0/G0_REVIEW.md).

Critical rule honoured: no policy is compared here. S03 only settles realized events; policies come
in S05/S06 and must use this settlement.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_ledger.py tests/qualification/test_s03_ledger.py
uv run python -m bdpl ledger run                       # experiments/s03/ledger.json -> experiments/runs/s03/<run_id>/
uv run python -m bdpl ledger run --dry-run             # full report on stdout, nothing written
uv run python -m bdpl ledger tape experiments/s03/tapes/e17_liquidity.json   # one tape (explicit costs), summary
```

Exit codes: `0` ok, `1` an identity check failed, `2` invalid input or a tape that cannot be settled
(unknown S02 reference or obligation), `3` custody error (run already recorded, catalogue digest).

## What it builds

| Piece | Where | Notes |
|---|---|---|
| Contracts | `src/bdpl/ledger/contracts.py` | Entities `FUND`, `IMPORTER` (aggregate regulated importers/distributors), `TREASURY`; consumers, suppliers, FX and credit providers are named counterparties outside the boundary. 25 accounts with their nature. Events: `OPENING`, `CAPITAL_INJECTION` (reserve inception), `SALE`, `PURCHASE`, `FX_TRADE`, `FX_MARK`, `COLLATERAL_CALL`/`RELEASE`, `VAT_DECLARATION`, `CREDIT_FACILITY`, `CREDIT_REPAY`, `WRITE_OFF`, `RESERVE_CLOSURE`. |
| Journal | `engine.py` `Book.post` | Each entry balances per entity and per currency; a conversion balances through the `FX_POSITION` trading account, so both legs and the fee are in one linked entry. Every cash posting carries its flow (receipt, payment, conversion in/out, external funding, encumber, release). |
| Claim lifecycle | `engine.py` `_sale`, `Obligation` | `J = q × (P − T − C)` accrues on the sale (not on delivery); + owed by importers to the fund, − owed by the fund. `T` is inclusive VAT from the S02 tax rule (or an explicit rate); `C` is an S02 sheet's net cost or an explicit cost. A levy included in `P` is inside J and split out for reporting only; its VAT treatment must be declared. States `ACCRUED → PAID / IN_ARREARS / WRITTEN_OFF`, days outstanding, shortfall history. |
| Clearing | `Book.clear` | After the day's events, due obligations queue oldest-first and are paid from unrestricted cash, then from an authorized facility's headroom, repeated until nothing more can be paid (a receipt can fund a later payment the same day). The rest stays outstanding. Partial payments on by default (`allow_partial_payment`). |
| Cash and credit | `Facility` | Unrestricted cash never goes negative. A facility has a limit, provider, rate, day count and authorization; interest accrues at month end, before each draw or repayment, and at tape end. |
| Collateral | `COLLATERAL_CALL` / `RELEASE` | Posted collateral is an asset (counts in NAV) but not unrestricted cash; payments can never draw on it. An unmet call stays outstanding. |
| FX valuation | `FX_MARK` | A valuation memo per entity (USD net position × rate change); never a journal cash entry. |
| VAT bridge | `PURCHASE.input_vat_bob`, `VAT_DECLARATION` | Gross output VAT, input credits (an offset, never cash; excess carried forward), net declared, treasury cash on payment, receivable outstanding, lag from period end. |
| Reserve closure | `RESERVE_CLOSURE` | Blocked with reasons while any fund claim, credit, interest or collateral is outstanding; otherwise returns all fund cash to the treasury against its seed capital (fund result shown). Fund events after closure are rejected. |
| Reports | `reports.py` | Identity checks, per-event audit, journal, sales and claims, obligation register, daily cash ladder, fund USD ladder (past due / 30 / 90 days against unrestricted USD and credit headroom), NAV per entity and consolidated, month-end versus intramonth table, fiscal bridge, balance sheet. |
| Run record | `runner.py`, `bdpl ledger` | `report.json`, `LEDGER.md`, `journal.csv`, `SHA256SUMS` in a digest-named directory, never overwritten. |

## Acceptance mapping

| Eval | Requirement | Result in evidence run (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E15 | Every currency journal balances; claims reconcile to payables/cash; independent ledger | **PASS**: all 9 books balanced; register = payables = receivables, inter-entity mirror; final cash equals the independent oracle (no `bdpl` import) in E15, E16, E18, E20 and the hand ledger in every book | `test_e15_*`, `test_independent_cash_oracle`, `test_every_book_passes_every_identity` |
| E16 | Levy in pump price: no second receipt; tax treatment explicit | **PASS**: levy inside J (500,000), fund receipts = Σ J; a levy without `levy_in_vat_base` is rejected | `test_e16_*`, `test_levy_needs_explicit_tax_treatment` |
| E17 | Insufficient BOB, no credit: cash ≥ 0; explicit unpaid claim and days outstanding | **PASS**: 591,800 unpaid, 23 days past due, 24 shortfall days; cash 0 | `test_e17_*`, `test_no_partial_payment_*`, `test_facility_limit_is_finite` |
| E18 | Conversion with fee and mark: linked legs; valuation not cash | **PASS**: both trades carry USD and BOB `FX_POSITION` legs at the stated rate and a separate fee; 25,000 BOB memo, cash unchanged | `test_e18_*`, `test_fx_trade_without_cash_rejected_not_negative` |
| E19 | Same USD for margin and invoice: no double spending | **PASS**: invoice paid 400,000 then 300,000 after release; collateral never debited by a payment | `test_e19_*`, `test_collateral_spend_detected` |
| E20 | Gross VAT, credits, treasury cash lag kept separate | **PASS**: 4,903,600 gross, 4,500,000 credits, 548,200 carried, 403,600 cash on 20 Jan | `test_e20_*` |
| E21 | Mid-month shortfall then receipt: shortfall kept despite positive month end | **PASS**: 5 days in arrears flagged with positive December NAV and zero month-end arrears | `test_e21_*` |

## Questions for the reviewers (independent accountant, treasury risk expert)

1. **Compensated cost basis (D02, open)**: C here is whatever the tape names (an S02 sheet's net or an explicit cost). Which basis the fund compensates is a policy input, not decided by S03.
2. **Claim trigger and lag**: claims accrue on eligible sales with a per-sale lag. Is the legal trigger the sale, the delivery or the import declaration, and what lag applies?
3. **Cent allocation**: books keep exact decimals; only facility interest is rounded to centavos. Which amounts are rounded, when, and how residual cents are allocated?
4. **Clearing order**: oldest due first, partial payments allowed. Is there a legal priority (taxes before claims, suppliers before the fund)?
5. **VAT**: importers declare net VAT on a declaration event; credits carry forward without refund. Confirm the period, due date, refund rules and IEHD (still excluded).
6. **Consolidation boundary**: fund, importers and treasury are booked; YPFB/refinery, the FX provider and lenders are outside. Is that the boundary the fiscal analysis needs?

See [ACCEPTANCE.md](ACCEPTANCE.md), [EVIDENCE.md](EVIDENCE.md) and [CHECKPOINT.md](CHECKPOINT.md).
