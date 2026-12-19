# S00 checkpoint

Updated 2026-12-19. S00 merged to `main` and accepted; G0 authorized S00 only.

## Done
- S00 merged (PR #3) and accepted by the owner with residuals (ACCEPTANCE.md).
- v0.1 archive in custody under `legacy/v0.1/` with member manifest.
- `bdpl reproduce` CLI and `bdpl.baseline` (custody, registry, reproduce); 44 tests pass; hosted workflow `s00.yml`.
- Author evidence run `d9d891300b6a7eb8`: PASS, bit-identical outputs. See EVIDENCE.md.
- Migration strategy decided by owner: rewrite behind typed contracts, v0.1 frozen as comparator (MIGRATION.md).

## Open (needs a person)
- Owner's go-ahead for S01. Independent reviewer still needed before G1.
- Whether to track `diesel_monthly.csv` as a labelled proxy fixture under `data/fixtures/` ("sanitized fixture data" in the S00 build list); `data/fixtures/README.md` requires review before tracking, so it stays inside the archive for now.

## Not authorized
S01 and later slices; real Beads backlog; publication beyond this public repo.

## Resume
`git fetch origin && git switch main`,
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl reproduce --out /tmp/runs`.
Expect run ID `d9d891300b6a7eb8` while the runner, spec and archive are unchanged.
