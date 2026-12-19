# S02 checkpoint

Updated 2026-12-19. Owner authorized S02 on 2026-12-19 ("proceed", after S01 acceptance).
Merged to `main` (PR #7) and accepted by the owner with residuals (ACCEPTANCE.md).

## Done
- `bdpl.pricing` contracts, engine, legal gate, worksheet and `bdpl price` CLI; 53 S02 tests
  (`tests/unit/test_pricing_*.py`, `tests/qualification/test_s02_price.py`); workflow `s02.yml`.
- Inputs in `experiments/s02/` (plan, 6 sheets, 1 book). Evidence run `b1564d6649806ecc`.
- `ProjectStatus.authorized_slices` now `S00, S01, S02`.

## Open (needs a person)
- Independent reviewers: petroleum procurement specialist and tax/accounting reviewer (before G1).
- D02 questions listed in README.md (compensated cost basis, IEHD, rounding sequence, import-cost
  coverage, reference FX, segment and domestic allocation).
- Legal texts (S01 residual): until DS 5716 is archived with an effective date, no rounding can be
  `AUTHORITATIVE` and no price `EXACT`.
- Beads: S02 (bdpl-d2p) closed after acceptance; S02 residuals not yet added as Beads issues.

## Not authorized
S03 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl price --store /tmp/empty worksheet --dry-run`
→ expect run ID `b1564d6649806ecc` while `experiments/s02/`, the S01 catalogue/fixture and
`src/bdpl/pricing/` are unchanged. Any change to those needs a new evidence run committed under
`docs/slices/S02/evidence/`.
