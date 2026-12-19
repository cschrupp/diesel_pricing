# S04 — Physical and FX supply constraint

Status: **accepted by the owner with explicit residuals on 2026-12-19** ([record](ACCEPTANCE.md)).
Contract in [R2 SLICES.md §S04](../../design/R2/SLICES.md) and R2 §4.4; evaluations E22–E26 in the
[consolidated matrix](../../design/R2-A1/EVALUATION_MATRIX.csv); decisions D03 and D06 in the
[G0 record](../../design/G0/G0_REVIEW.md).

Story: an import planner sees whether financed cargoes arrive and actual demand is served,
including when BOB balances look healthy. No policy is compared here: S05/S06 will drive this
model with pricing rules.

## Run it

```sh
uv sync --locked
uv run pytest tests/unit/test_supply.py tests/qualification/test_s04_supply.py
uv run python -m bdpl supply run                    # experiments/s04/supply.json -> experiments/runs/s04/<run_id>/
uv run python -m bdpl supply run --dry-run          # full report on stdout, nothing written
uv run python -m bdpl supply tape experiments/s04/tapes/e23_fx_freeze.json   # one tape, summary
```

Exit codes: `0` ok, `1` an identity check failed, `2` invalid input, `3` custody error (run already
recorded).

## What it builds

| Piece | Where | Notes |
|---|---|---|
| Contracts | `src/bdpl/ledger/supply/contracts.py` | `SupplyTape` (national aggregate: one tank farm, one importer book) with storage capacity, FIFO opening layers, opening BOB/USD cash, declared routes and a rationing rule. Events: `ORDER` (lot, supplier, route, litres, USD/L, `PREPAY` or `ON_ARRIVAL`, lead time), `FX_REGIME` (executable rate, daily USD quota, freeze, fee), `DEMAND_RATE` (litres/day, eligible share, importer cash per litre), `DOMESTIC_RATE`, `ROUTE_STATUS`, `CARGO_DELAY`, `QUALITY_REJECTION`, `SUPPLIER_DEFAULT`, `SUPPLIER_REFUND`, `WRITE_OFF`, `LOSS`. Zero or negative litres, capacity and prices are rejected; a share outside 0–1, an inverted rate, an undeclared route or a reference to a lot not yet ordered is rejected. |
| Inventory | `engine.py` | `stock_close = stock_open + discharged imports + domestic output − sales − losses`, never below 0 or above capacity. Stock is FIFO layers by source, so every sold litre carries its origin. Arrivals beyond free storage wait (`STORAGE_FULL` days). Domestic output beyond storage is curtailed and reported. |
| Demand | `engine.py` `_sales` | Requested, sold and unserved litres per day, with the eligible (regulated) part separate. Rationing `PRO_RATA` or `ELIGIBLE_FIRST` is a declared input. Eligible litres take the day's oldest draws. Zero demand gives a null service ratio and null days of cover, never a division by zero. |
| USD availability | `SupplyBook.buy_usd`, `clear` | A USD payment uses USD cash, then BOB converted at the executable rate within the day's quota (rounded down to cents so cash never goes negative). A freeze or an exhausted quota blocks it even when BOB would cover it. Each unpaid due obligation is recorded every day with one cause: `FX_FROZEN`, `FX_QUOTA_EXHAUSTED` or `BOB_INSUFFICIENT`. |
| Cargo lifecycle | `Lot` | `ORDERED → IN_TRANSIT → AWAITING_DISCHARGE → DISCHARGED`, or `REJECTED` / `DEFAULTED`. A `PREPAY` cargo leaves only once fully paid. A closed route holds departures and arrivals; a delay moves one lot. Every day a lot waits beyond plan is counted by cause; each day lists the lots that were due and have not arrived. |
| Payment events | `_close_lot_claim`, `_refund` | Quality rejection or supplier default never adds stock. USD already paid moves from supplier advance to a claim on the supplier, closed only by a refund or an authorized write-off. A rejected credit cargo is never invoiced. A default after arrival is rejected. |
| Journal | `SupplyBook.post` | The importer's books balance per currency. Inventory is held at FIFO cost in the layer's currency (imports in USD, domestic in BOB). A conversion has two legs through `FX_POSITION` plus a separate fee. |
| Reports | `reports.py` | 17 identity checks recomputed from the journal, layers, lots and day records. Service, volumes by origin and eligibility, USD gaps and cash failure causes, lot register, obligations, daily supply table and balance sheet. |
| Run record | `runner.py`, `bdpl supply` | `report.json`, `SUPPLY.md`, `days.csv` and `SHA256SUMS` in a digest-named directory, never overwritten. |

The package sits under `bdpl/ledger/` as R2 §6 lays out (journal, claims, BOB/USD and inventory).
It is a sub-package, so the S03 run digest (`ledger/*.py`) and S03 evidence are unchanged.

## Acceptance mapping

| Eval | Requirement | Result in evidence run (see [EVIDENCE.md](EVIDENCE.md)) | Tests |
|---|---|---|---|
| E22 | Mass balance: zero unexplained residual; no negative stock or double sales | **PASS**: 645,000 L closing = 400,000 + 950,000 + 300,000 − 1,000,000 − 5,000; 30,000 L wait a day for storage; daily stock equals the independent replay | `test_e22_*`, `test_independent_replay`, tamper tests |
| E23 | BOB surplus but USD unavailable: blocked procurement and USD gap recorded | **PASS**: 360,000 USD gap for 7 frozen days and 160,000 on the quota day, with BOB 50 M+ on hand every day; cargo leaves 8 days late; 700,000 L unserved | `test_e23_*`, `test_quota_*`, `test_prepaid_cargo_*` |
| E24 | Route outage, delayed cargo: lead time, stockout and unserved litres visible | **PASS**: A1 held 3 days by the closed route, B1 3 days by the port delay; 340,000 L unserved over 5 stockout days; the first 2 stockout days have no late lot (demand outran supply) | `test_e24_*`, `test_independent_replay` |
| E25 | Zero demand; separate imported and eligible sales: no division by zero; quantities match segment | **PASS**: 4 zero-demand days with null ratios; sold 50,000 domestic + 100,000 imported; eligible 50,000 domestic + 70,000 imported; eligible served first | `test_e25_*`, `test_invalid_*` |
| E26 | Prepayment, default, quality rejection: cash, liabilities and supply reflect the event | **PASS**: defaulted prepayment becomes a 350,000 USD claim (200,000 refunded, 50,000 written off, 100,000 open); a rejected prepaid cargo is refunded; a rejected credit cargo is never invoiced; USD 1,566,000 equals the replay | `test_e26_*`, `test_rejected_events_*` |

## Questions for the reviewers (petroleum logistics, financial risk)

1. **National aggregate**: one tank farm and one capacity. Which terminals, pipelines and routes must be separate before any regional claim?
2. **Payment terms**: `PREPAY` ships only when fully paid; `ON_ARRIVAL` is invoiced on arrival. What terms do YPFB and private importers actually use (letters of credit, partial prepayment, demurrage)?
3. **FX access**: one daily quota and one executable rate for all USD payments. How are USD allocated in practice (BCB auctions, banks, priority lists), and on what lag?
4. **Rationing**: pro rata or eligible first is an input. What allocation happens at the pump during a shortage?
5. **Domestic output**: a flat rate and cost per litre. Is a refinery's cost or transfer price available, and does output vary with crude supply?
6. **Cash per litre**: the importer's cash per sold litre is an input (the S03 compensated cost). Should S05 drive it from S02/S03 directly?

See [ACCEPTANCE.md](ACCEPTANCE.md), [EVIDENCE.md](EVIDENCE.md) and [CHECKPOINT.md](CHECKPOINT.md).
