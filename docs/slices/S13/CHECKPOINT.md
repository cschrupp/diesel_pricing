# S13 checkpoint

Updated 2026-12-24. The owner authorized S13 on 2026-12-24 03:00 UTC. S12 is skipped for now and S14 is not authorized.

## Done
- `bdpl.ui`, `bdpl ui serve|build|scenario`, tests in `tests/qualification/test_s13_dashboard.py` and `tests/ui/`, workflow `s13.yml`.
- `ProjectStatus.authorized_slices` now includes `S13`.

- First owner review, 2026-12-24 04:03 UTC: the numbers are good, but the page was too cryptic for the public, with no formulas and no account of the studies.
  The page was rebuilt around a story, formulas with examples and methods.

## Open (needs a person)
- The owner's second review. R2 asks for a joint UI review before the design is accepted.
- A policy user and a UI/QA reviewer who are not the author.
- Whether and where to host the read-only copy (D12).

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl ui serve`. The page's ID is in the footer; it moves with the wording in `ui/texts.py` and with any new evidence.
New evidence: change its folder in `SOURCES`, and give a Spanish name to any new rule, case or crisis (the page refuses to open without one).
