# Fixtures

Synthetic or explicitly approved redistributable data only; review before tracking.

| File | Status | Approval |
|---|---|---|
| `v01_diesel_monthly_proxy.csv` | `PROXY`, `RETROSPECTIVE`. v0.1 manual transcription of FRED MDFUELUSGULF (EIA Gulf Coast ULSD monthly spot, USD/US gal), June 2006 – August 2026, snapshot 2026-12-03. Not machine-reconciled; not the DS 5716 Argus benchmark. Byte-identical to `diesel_lab/diesel_monthly.csv` in the frozen v0.1 archive (SHA-256 `5a77055d…861d`, CRLF line endings preserved). | Owner, 2026-12-19, as a labelled proxy fixture (S01). |

Every tracked fixture is listed in `data/catalogue/catalogue.json` with its SHA-256; a changed byte stops `bdpl data` with a custody error.
