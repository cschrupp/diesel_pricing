# S10 checkpoint

Updated 2026-12-23. Owner authorized S10 on 2026-12-22 ("yes, proceed with the next step"), together with S09. The standing OK covers
the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.measures` and `bdpl.social`, `bdpl measures run|bridge|tax|support`, plan `experiments/s10/measures.json`.
- 37 tests with an independent oracle; workflow `s10.yml`. Evidence run `22264dee98530b26`.
- `ProjectStatus.authorized_slices` now includes `S09` and `S10`. No S01 to S08-GEO engine file changed, so earlier run IDs hold.

## Open (needs a person)
- Reviewers named in SLICES.md: tax economist, procurement specialist, social protection specialist. Questions in README.md.
- Decision D11 stays open: which tax and support measures to pursue, after an expert tax review. S10 supplies the comparison, with
  separate fiscal accounting and equal budgets, and picks nothing.

## Known limits
- No contract, tender, capacity, tank or survey data is held. Offers, groups and delivery rates are invented.
- Demand does not respond to a tax cut, except in one 10% overrun case. No smuggling, no wider economic effects.
- Money and dollars to buy extra stock come from outside the model.
- The voucher ledger is not joined to the price fund: no measure here is paid from the stabilization fund.
- Hedging is S09. Combining measures and choosing between them is S11.

## After merge
- Acceptance record, index lines in `README.md` and `docs/README.md` (left out here to avoid conflicts with S09), then the Beads close.
- S09 and S10 share `src/bdpl/status.py`, `src/bdpl/__main__.py` and `tests/unit/test_bootstrap.py`. `__main__.py` is not part of the run ID.

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl measures run --out /tmp/s10` → expect run ID `22264dee98530b26`
while the plan, its inputs and the code are unchanged. A change to S02 to S08-GEO code moves this ID too.
