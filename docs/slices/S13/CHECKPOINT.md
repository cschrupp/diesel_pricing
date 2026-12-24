# S13 checkpoint

Updated 2026-12-24. The owner authorized S13 on 2026-12-24 03:00 UTC. S12 is skipped for now and S14 is not authorized.

## Done
- `bdpl.ui`, `bdpl ui serve|build|scenario`, tests in `tests/qualification/test_s13_dashboard.py` and `tests/ui/`, workflow `s13.yml`.
- `ProjectStatus.authorized_slices` now includes `S13`.

## Open (needs a person)
- The joint UI review with the owner that R2 asks for before the design is accepted.
- A policy user and a UI/QA reviewer who are not the author.
- Whether and where to host the read-only copy (D12).

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl ui serve`. The page's ID is in the footer; it moves with the wording in `ui/texts.py` and with any new evidence.
New evidence: change its folder in `SOURCES`, and give a Spanish name to any new rule, case or crisis (the page refuses to open without one).
