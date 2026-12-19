# S03 checkpoint

Updated 2026-12-19. Owner authorized S03 on 2026-12-19 ("yes, proceed", after S02 acceptance), with a
standing OK for the acceptance record and the Beads close after merge.
Merged to `main` (PR #9, 17:39 UTC) and accepted with residuals (ACCEPTANCE.md).

## Done
- `bdpl.ledger`: contracts, settlement engine, identity checks and reports, run record and
  `bdpl ledger tape|run` CLI; 35 S03 tests (`tests/unit/test_ledger.py`,
  `tests/qualification/test_s03_ledger.py`) with an independent oracle
  (`tests/qualification/s03_oracle.py`, no `bdpl` import); workflow `s03.yml`.
- Inputs in `experiments/s03/` (plan, 9 tapes). Evidence run `7638a68fd783537c`.
- `ProjectStatus.authorized_slices` now `S00, S01, S02, S03`.

## Open (needs a person)
- Independent reviewers: accountant and treasury risk expert (before G1).
- Reviewer questions in README.md (claim trigger and lag, cent allocation, clearing priority, VAT
  period and refunds, consolidation boundary). D02 compensated cost basis still open.
- S02 residuals that S03 inherits: IEHD excluded, reference FX 11.75 `REPORTED_CLAIM`, tax rule
  `ASSUMED` (every priced figure `SCENARIO` at best).
- No inventory (S04): purchases are expensed; no real NAV (no price index acquired).

- Beads: S03 (bdpl-9vg) closed after acceptance; S03 residuals not yet Beads issues.

## Not authorized
S05 and later slices. S04 was authorized on 2026-12-19; see `docs/slices/S04/CHECKPOINT.md`.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl ledger --store /tmp/empty run --dry-run`
→ expect run ID `7638a68fd783537c` while `experiments/s03/`, the S02 sheet `gov_2026_11_30.json`, the S01
catalogue/fixture, `src/bdpl/ledger/` and `src/bdpl/pricing/` are unchanged. Any change to those needs
a new evidence run committed under `docs/slices/S03/evidence/`.
