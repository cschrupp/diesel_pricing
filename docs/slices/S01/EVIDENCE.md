# S01 evidence (author-produced, 2026-12-19)

Candidate: branch `claude/project-thread-07tj6d`. Environment: Linux x86_64, Python 3.14.10,
uv 0.13.13, `uv sync --locked`. Tests: 110 passed (`uv run pytest`), of which 47 are S01.

## Runs

| Run ID | Inputs | How to reproduce | Committed |
|---|---|---|---|
| `a06987ede87a92bc` | Catalogue + tracked v0.1 proxy fixture only (offline) | `bdpl data --store <empty dir> report` | `evidence/a06987ede87a92bc/`; CI `s01.yml` regenerates this ID and checks it |
| `425940cecebf33dc` | Offline inputs + two FRED snapshots acquired 2026-12-19 15:2x UTC | `bdpl data acquire MDFUELUSGULF`, `bdpl data acquire DDFUELUSGULF`, `bdpl data report` | `evidence/425940cecebf33dc/` (report only; snapshots stay local) |

The run ID covers the catalogue, every snapshot digest, the `bdpl.data` source files and the
BDPL version. FRED serves only its latest vintage, so a later acquisition gives new snapshot
digests and a new run ID.

### Acquired snapshots (local raw store, not committed)

| Series | Page SHA-256 (as served) | Extracted CSV SHA-256 | Rows | FRED "Last Updated" |
|---|---|---|---|---|
| MDFUELUSGULF (monthly) | `b34d5c5b93cf229d44b87c3fd524bd94543fb2e3ea5464756db90647b02c0b9d` | `49c2053b6f516047451a79f25e7374c1d163427d39bbac44f8d0497b2278f610` | 243, 2006-06 – 2026-08 | 2026-09-02 12:17 PM CDT |
| DDFUELUSGULF (daily) | `1818c2ddfd0c98ade1c8e02cd2b11b74036f13bd835c8cf06f2ab7221f40914c` | `5fd6da691f20fb3663175eb6877ffa61049bda9f7b93ee30d78563d24ba962a3` | 5,351 (208 blank, kept MISSING), 2006-06-14 – 2026-12-15 | 2026-12-16 2:35 PM CST |

FRED's CSV endpoint refused this environment, so acquisition reads FRED's table page (the page
v0.1 was transcribed from). The page bytes are stored unmodified and the CSV extracted from
them records `derived_from` = page digest. Extraction fails closed if the series ID, units or
the page's Date Range do not match the rows read.

## Results

| Eval | Result | Evidence |
|---|---|---|
| E04 | **MATCH**: all 243 transcribed monthly values equal the machine snapshot exactly (0 differences, max |Δ| 0.000), no periods missing on either side. The v0.1 diesel input is a faithful copy of FRED MDFUELUSGULF as of its 2026-09-02 update. It remains a PROXY for the Argus benchmark. | run `425940cecebf33dc` `report.json` → `reconciliation` |
| E05 | PASS. Fixture: 243 rows, 0 missing, 0 calendar gaps. Daily FRED: 208 blank values flagged and kept MISSING, not filled. | `quality`; `test_data_normalize.py` |
| E06 | PASS on synthetic vintages (future release excluded, revision preserved, perturbing later tape leaves earlier answers unchanged). All acquired series are RETROSPECTIVE (no release times), so they refuse as-of answers unless the caller opts in. | `test_data_asof.py` |
| E07 | PASS. RESTRICTED, UNKNOWN and no-redistribution values are redacted or the export fails; the value bytes never appear. | `test_data_export.py` |
| E08 | PASS (as a blocking result): P01 exact replay **BLOCKED**, label forced to `ANH_PROXY`. Gaps: DS 5716, DS 5741, RM 177-2026 referenced not archived; DS 5729, 5740, 5764, RAN 0048, RAN 0050 reported only; Argus quotes missing; BCB FX not archived; ANH calculation tape missing. | `legal_completeness` |
| CHV-01 | **BLOCKED** as the amendment allows: quotes, selection and weights behind R40 not supplied; label forced to `CHV_PROXY`. No quote invented. | `legal_completeness` |

## Observations worth keeping

- FRED's monthly MDFUELUSGULF stops at August 2026 (last update 2 Sep), while the daily
  DDFUELUSGULF runs to 15 Dec 2026. Monthly values after August must come from the daily
  series or from EIA directly; that is an S02/S07 choice, not done here.
- Known limitation: legal instruments are registered from the R2 reference list only. No
  instrument text is archived yet, so no effective date is asserted.
