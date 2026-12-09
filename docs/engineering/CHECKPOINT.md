# DEQ recovery checkpoint

Status: infrastructure candidate; G0 pending; scientific implementation not authorized.
Base main: c6fca2c211005863d8cd7419345a3b49dccb636e. Work branch: infra/deq-recovery. Obtain exact current head from GitHub before resuming.

Checkpoint 1: f68ef6855ab2a9e2ab7f678ed00f213c08cf7ff4 — recovery protocol and upstream provenance.
Checkpoint 2: 5b19df1fa3fa949ae6d78468649001cbb28471df — pinned bootstrap, installer, local synthetic probe and DEQ matrix.
Checkpoint 3: read remote head — read-only Actions workflow candidate, distinct Python and Beads jobs, provisional lock artifact and evidence logs.

Observed chat runtime: Python 3.13.5, uv 0.10.0, Git 2.47.3, bd absent. git ls-remote and curl to github.com failed DNS (exit 128 and 6). Connector access works. No real Beads initialization or synchronization.

Next: inspect push-triggered Actions run for this candidate and retrieve actual results. Review and commit generated uv.lock only after successful resolution and inspection. Rerun locked CI. Fix candidate probe if needed using observed CLI behavior. Qualify isolated remote synchronization and destruction/reconstruction separately. No public real Dolt history; no G0 acceptance or slice authorization. See DEQ_MATRIX.md.
