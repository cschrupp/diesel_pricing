# S13 checkpoint

Updated 2026-12-25. S13 is merged (PR #31) and [accepted with residuals](ACCEPTANCE.md). The owner authorized S13 on 2026-12-24 03:00 UTC. S12 is skipped for now and S14 is not authorized.

## Done
- `bdpl.ui`, `bdpl ui serve|build|scenario`, tests in `tests/qualification/test_s13_dashboard.py` and `tests/ui/`, workflow `s13.yml`.
- `ProjectStatus.authorized_slices` now includes `S13`.

- First owner review, 2026-12-24 04:03 UTC: the numbers are good, but the page was too cryptic for the public, with no formulas and no account of the studies.
  The page was rebuilt around a story, formulas with examples and methods.

- Second owner review, 2026-12-24 04:29 UTC: "much better now", ready for independent review.
- After it, the page was corrected with the study of today's rule (`docs/studies/todays-rule/`): missing diesel as a range, today's rule as the comparison, the price in force.
  That study is pull request 33, merged just before.

- Switched to the fund held in dollars, from the central bank's reserves (`docs/studies/dollar-fund/`), approved by the owner on 2026-12-25 05:35 UTC, before the independent review. Pull request 34.

## Open (needs a run)
- The other 12 rules and the supply test, with the fund in dollars. Today's rule beside it was done on 2026-12-25 (`docs/studies/todays-rule-dollar/`, pull request 35, to be merged before 34).

## Open (needs a person)
- A policy user and a UI/QA reviewer who are not the author.
- Whether and where to host the read-only copy (D12).

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl ui serve`. The page's ID is in the footer; it moves with the wording in `ui/texts.py` and with any new evidence.
New evidence: change its folder in `SOURCES`, and give a Spanish name to any new rule, case or crisis (the page refuses to open without one).
