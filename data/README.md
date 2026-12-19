# Data

- `catalogue/catalogue.json` — S01 evidence catalogue: sources, series, effective-dated legal
  registry, exact-replay requirements and tracked snapshots. Tracked.
- `fixtures/` — owner-approved fixtures only (see its README). Tracked file by file.
- `raw/` — local content-addressed snapshot store written by `bdpl data acquire|ingest`. Git-ignored.
- `normalized/` — reserved for local validated derivatives. Git-ignored.

Raw inputs stay local until provenance, access rights, vintage semantics and redistribution
are reviewed. Restricted or UNKNOWN-licence values never leave through `bdpl data export`.
