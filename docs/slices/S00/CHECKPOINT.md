# S00 checkpoint

Updated 2026-12-19. Branch `claude/project-thread-kxvulz`; G0 accepted, S00 the only authorized slice.

## Done
- v0.1 archive in custody under `legacy/v0.1/` with member manifest.
- `bdpl reproduce` CLI and `bdpl.baseline` (custody, registry, reproduce); 44 tests pass; hosted workflow `s00.yml`.
- Author evidence run `d9d891300b6a7eb8`: PASS, bit-identical outputs. See EVIDENCE.md.
- Migration strategy decided by owner: rewrite behind typed contracts, v0.1 frozen as comparator (MIGRATION.md).

## Open (needs a person)
- Independent review of S00 (scientific/reproducibility reviewer) and the owner's S00 acceptance record.
- Merge of [PR #3](https://github.com/cschrupp/diesel_pricing/pull/3). No automatic merges.
- Whether to track `diesel_monthly.csv` as a labelled proxy fixture under `data/fixtures/` ("sanitized fixture data" in the S00 build list); `data/fixtures/README.md` requires review before tracking, so it stays inside the archive for now.

## Not authorized
S01 and later slices; real Beads backlog; publication beyond this public repo.

## Resume
`git fetch origin && git switch claude/project-thread-kxvulz` (or `main` after merge),
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl reproduce --out /tmp/runs`.
Expect run ID `d9d891300b6a7eb8` while the runner, spec and archive are unchanged.
