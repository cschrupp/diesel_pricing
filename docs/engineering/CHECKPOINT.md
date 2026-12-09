# DEQ recovery checkpoint

Status: infrastructure candidate; G0 pending; scientific implementation not authorized.
Base main: c6fca2c211005863d8cd7419345a3b49dccb636e. Work branch: infra/deq-recovery. Obtain exact current head from GitHub before resuming.

Checkpoint 1: f68ef6855ab2a9e2ab7f678ed00f213c08cf7ff4 — recovery protocol and upstream provenance.
Checkpoint 2: 5b19df1fa3fa949ae6d78468649001cbb28471df — pinned bootstrap, installer, local synthetic probe and DEQ matrix.
Checkpoint 3: read remote head — read-only Actions workflow candidate, distinct Python and Beads jobs, provisional lock artifact and evidence logs.

Observed chat runtime: Python 3.13.5, uv 0.10.0, Git 2.47.3, bd absent. git ls-remote and curl to github.com failed DNS (exit 128 and 6). Connector access works. No real Beads initialization or synchronization.

Next: inspect push-triggered Actions run for this candidate and retrieve actual results. Review and commit generated uv.lock only after successful resolution and inspection. Rerun locked CI. Fix candidate probe if needed using observed CLI behavior. Qualify isolated remote synchronization and destruction/reconstruction separately. No public real Dolt history; no G0 acceptance or slice authorization. See DEQ_MATRIX.md.

## Observed first hosted run

[Run 48363905357](https://github.com/cschrupp/diesel_pricing/actions/runs/48363905357), candidate 4b5e12aacb739485e2fba380a00c3613d919f990. Beads job 148517572158 SUCCESS: verified archive SHA256, bd version 1.3.4 (7ef2fd05e), initialized synthetic isolated workspace, dependency blocked until prerequisite claimed and closed, ready queue asserted, local Dolt commit. Environment job 148517572846 FAILURE: checkout, shell syntax, uv installation passed; uv 0.10.0 reported "No download found for request: cpython-3.14.10-linux-x86_64-gnu". Lock and target tests not run. No shared remote, race or reset test performed. Upgrade candidate uv to 0.13.13 (upstream 2026-12-04 release); retry without changing Python pin. Inspect latest branch-head CI on resume; no scientific authorization.
