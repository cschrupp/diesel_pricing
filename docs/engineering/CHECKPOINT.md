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

## DEQ-002 observed success
Both jobs passed on 426ae441e7a5a95d19a0507998e43cb7a74b7d34, see EVIDENCE_DEQ_002.md. Exact lock artifact locally inspected, recovery workflow transfers it through public package-only logs. Next: verify blob identity, commit uv.lock and require a clean locked run; then isolated synthetic Dolt remote recovery. No G0 authorization or actual backlog.

## Exact lock committed
Recovered from original artifact 16313202139 through [run 48600151007](https://github.com/cschrupp/diesel_pricing/actions/runs/48600151007); archive and lock SHA256 checked and connector-created blob exactly c5d20889b1519ee9412386fd1919c772aaa27e09. Lock now tracked; routine CI refuses missing lock. Fresh locked run pending. Synthetic remote recovery candidate e65c174d590963719e4c0fd3a898a61902be643f; inspect workflow result. Recovery transfer workflow is historical, scoped to its own path and read-only. Do not re-run after artifact expiry. No real Beads state.

## DEQ-003 observed success
Fresh tracked-lock build and synthetic Git-backed recovery passed; see EVIDENCE_DEQ_003.md. Successor adds cross-runner synthetic remote archive transfer and same-field concurrent update observation. Check push-triggered jobs at latest head. External authenticated private remote and human acceptance remain pending. No real backlog.
