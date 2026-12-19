# S01 checkpoint

Updated 2026-12-19. Owner authorized S01 and the labelled proxy fixture on 2026-12-19.
Merged to `main` (PR #5) and accepted by the owner with residuals (ACCEPTANCE.md).

## Done
- `bdpl.data` contracts, raw store, validation, as-of, licence gate, reconciliation, legal
  completeness, report runs and `bdpl data` CLI; 47 S01 tests; workflow `s01.yml`.
- Catalogue `data/catalogue/catalogue.json`; fixture `data/fixtures/v01_diesel_monthly_proxy.csv`.
- Evidence runs `a06987ede87a92bc` (offline) and `425940cecebf33dc` (with FRED); E04 MATCH 243/243.

## Open (needs a person)
- Independent reviewer (data engineer + regulatory
  specialist) still needed before G1.
- Legal texts: archive official copies of DS 5716, DS 5741, RM 177-2026 and obtain DS 5729,
  5740, 5764, RAN 0048, RAN 0050 with verified effective dates. Until then P01 is `ANH_PROXY`.
- Argus licence and BCB reuse terms; Chávez quote dataset (CHV-01).
- Whether to track the FRED snapshots as fixtures (public domain EIA data; not yet approved).

## Not authorized
S02 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, `uv run python -m bdpl data --store /tmp/empty report --out /tmp/s01`
→ expect run ID `a06987ede87a92bc` while catalogue, fixture and `bdpl.data` are unchanged.
Acquisition needs network access to fred.stlouisfed.org (allowed in the Default environment
on 2026-12-19).
