# S04 checkpoint

Updated 2026-12-19. Owner authorized S04 on 2026-12-19 ("proceed", after S03 acceptance). The
standing OK covers the acceptance record and the Beads close after merge.
Merged to `main` (PR #11, 18:11 UTC) and accepted with residuals (ACCEPTANCE.md).

## Done
- `bdpl.ledger.supply`: contracts, engine (FIFO inventory, lots, routes, demand, domestic output,
  USD quota and freeze), 17 identity checks, reports, run record and `bdpl supply tape|run` CLI.
- 46 S04 tests (`tests/unit/test_supply.py`, `tests/qualification/test_s04_supply.py`) with an
  independent replay (`tests/qualification/s04_oracle.py`, no `bdpl` import); workflow `s04.yml`.
- Inputs in `experiments/s04/` (plan, 6 tapes). Evidence run `bad171df1bf49bb4`.
- `ProjectStatus.authorized_slices` now `S00` to `S04`.

## Open (needs a person)
- Independent reviewers: petroleum logistics and financial risk (before G2).
- Reviewer questions in README.md (geography, payment terms, FX allocation, rationing, domestic
  cost, importer cash per litre).

- Beads: S04 (bdpl-ok7) closed after acceptance (batch 5); S04 residuals not yet Beads issues.

## Known limits (accepted residuals, see ACCEPTANCE.md)
- National aggregate only: one tank farm, one capacity, synthetic routes; no regional claim.
- S04 keeps its own importer book. The S03 settlement journal still expenses purchases; joining
  the two (inventory in the S03 book, claims on actual sales) is for S05.
- Importer cash per litre, executable FX, quota, domestic output and cost are tape inputs
  (synthetic or `ASSUMPTION`); no BCB, ANH or YPFB series acquired. The S03 residual "reference FX
  11.75 `REPORTED_CLAIM`" is not resolved here.
- Sales receipts are cash on the day; no receivable lag, demurrage cost, partial rejection,
  transit loss or replacement cargo.
- Demand is exogenous (no price elasticity); rationing is a declared rule.

## Not authorized
S05 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl supply run --dry-run` → expect run ID
`bad171df1bf49bb4` while `experiments/s04/`, `src/bdpl/ledger/supply/`, `src/bdpl/pricing/contracts.py`,
`src/bdpl/pricing/engine.py` and `src/bdpl/data/contracts.py` are unchanged. Any change to those
needs a new evidence run committed under `docs/slices/S04/evidence/`.
