# S04 evidence

| Run | How produced | Contents |
|---|---|---|
| [`bad171df1bf49bb4`](evidence/bad171df1bf49bb4/SUPPLY.md) | `uv run python -m bdpl supply run --out docs/slices/S04/evidence` on 2026-12-19, offline, tracked tapes only | 6 books: E22–E26 fixtures and a national USD-quota scenario |

Files: `report.json` (every journal entry, lot, obligation, FIFO layer, day record and audit record,
exact decimals as strings), `SUPPLY.md` (readable report), `days.csv` (one row per book-day) and
`SHA256SUMS`. The run ID is a digest of the plan, every tape and the `bdpl.ledger.supply`,
`bdpl.pricing` contracts/engine and `bdpl.data` contracts source. CI (`.github/workflows/s04.yml`)
recomputes it and checks the committed `SHA256SUMS`; `test_committed_evidence_matches` compares the
committed `report.json` with a fresh run field by field.

## Identity checks (all 6 books PASS)

`JOURNAL_BALANCED`, `RUNNING_EQUALS_JOURNAL`, `NO_NEGATIVE_CASH`, `MASS_BALANCE` (every day and in
total, and against the FIFO layers), `STOCK_WITHIN_BOUNDS`, `NO_DOUBLE_SALES`, `SERVICE_IDENTITY`,
`LOT_CONSERVATION`, `FAILED_LOTS_ADD_NO_STOCK`, `INVENTORY_VALUE_MATCHES`,
`ADVANCES_AND_CLAIMS_RECONCILE`, `PAYABLES_RECONCILE`, `PREPAID_CARGO_PAID_BEFORE_DEPARTURE`,
`SHORTFALL_EXPLAINED`, `FX_LEGS_LINKED`, `FX_QUOTA_RESPECTED`, `VOLUME_SPLIT`. Unit tests tamper with
a book and show the checks fail.

Independent oracle: `tests/qualification/s04_oracle.py` replays the physical flows and cash without
importing `bdpl` and matches every day of E22, E24, E25 and E26 (stock, sales, eligible litres,
discharges, domestic output, losses, origin split, lot states and final cash). E23 is checked
against hand values, since the replay assumes USD is always available.

## Headline results (research model on synthetic or scenario inputs)

| Book | What it shows | Claim |
|---|---|---|
| E22_MASS_BALANCE | 400,000 L open, two cargoes, 30,000 L/day domestic, 100,000 L/day sales, 5,000 L lost: 645,000 L at close. L2 meets a full tank on 6 Dec and 30,000 L wait a day. Cash BOB 25,060,000, USD 316,000, domestic payable 1,350,000 not yet due | SYNTHETIC |
| E23_FX_FREEZE | A 360,000 USD prepaid cargo cannot leave while FX is frozen (1–7 Dec) although the importer holds over BOB 50 M. A 200,000 USD/day quota at 12.50 pays it by 9 Dec, so it arrives 14 Dec, 8 days late. Stock runs out 6 Dec: 700,000 L unserved over 7 days, every one with the late cargo and its FX cause listed | SYNTHETIC |
| E24_DISRUPTION | ROUTE_A closed 4–8 Dec holds A1 three days; a 3-day port delay holds B1. 340,000 L unserved over 5 stockout days. On 4–5 Dec no cargo was due yet, so the stockout is a planning gap, not a disruption | SYNTHETIC |
| E25_VOLUME | Zero demand on 4 days (service ratio null). Eligible demand served first: 120,000 eligible litres sold (50,000 domestic, 70,000 imported). Only the 70,000 imported eligible litres carry USD benchmark exposure | SYNTHETIC |
| E26_PAYMENT | A defaulted prepayment becomes a 350,000 USD claim (200,000 refunded, 50,000 written off, 100,000 open). A rejected prepaid cargo is refunded in full. A rejected credit cargo is never invoiced. A default after arrival is rejected. No stock from any failed lot | SYNTHETIC |
| NATIONAL_USD_QUOTA | Illustration only: 7 M L/day demand, 1.5 M L/day domestic, eight prepaid 25 M L cargoes at 1.3285 USD/L, USD quota 6 M/day. Cargoes leave 5–11 days late, 44.5 M L (20.5%) unserved over 10 days, while importer BOB cash never falls below BOB 300 M | SCENARIO |

None of these is an observed Bolivian supply figure. The national book uses assumed demand,
domestic output, storage, opening stock, quota and executable rate; its only reported input is
the 30 Nov landed-cost build-up (15.61 BOB/L at 11.75, `REPORTED_CLAIM`).
