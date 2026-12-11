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

## Session handoff — current candidate

Latest executable candidate 7ba7275f1764c2d54d4310073b293cc9ca6652de. Confirmed main still c6fca2c211005863d8cd7419345a3b49dccb636e and tracked uv.lock blob c5d20889b1519ee9412386fd1919c772aaa27e09. Observed locked build run 48600375524 and same-host recovery run 48600265976 both successful. See EVIDENCE_DEQ_003.md. The first exact lock recovery transfer succeeded; no private data involved.

At handoff, additional runs were queued, not accepted:
- [48600693634](https://github.com/cschrupp/diesel_pricing/actions/runs/48600693634): same-field conflict probe (candidate 726618cf8586a32bb5acb5fbd5e96e805d702a3a).
- [48600777375](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777375): corrected cross-runner recovery, explicitly installs uv 0.13.13 before locked environment tests (candidate 7ba7275f1764c2d54d4310073b293cc9ca6652de). Earlier cross-runner candidate 48600694968 lacks explicit uv provisioning; do not mistake its result for the corrected candidate.
- [48600777472](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777472): normal locked CI for corrected candidate.

Next action: fetch exact runs and job logs, diagnose any failure; commit observed evidence and review the infrastructure matrix. Cross-runner artifact transport tests restore a synthetic bare remote, not production network authentication. Distinguish disjoint updates from same-field behavior: if upstream automatically resolves a cell, require explicit ownership/serialization before real multi-writer use; never claim all conflicts halt. Do not use force or reset real Dolt state. Runtime/dev dependencies are locked, but build-system setuptools range and hosted OS image are not fully immutable; bit-for-bit build equivalence has not been established. Production private remote, custom project skill, independent review and G0 are still open. No scientific implementation authorized. This documentation-only checkpoint skips redundant CI; pending executable-candidate runs above remain the relevant evidence.

## DEQ-004 observed results (2026-12-10)

All pending executable-candidate experiments now observed. [Same-field run 48600693634](https://github.com/cschrupp/diesel_pricing/actions/runs/48600693634) passed: exit 2, status conflict, conflicts=[issues], pushed=false. [Corrected cross-runner 48600777375](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777375) passed: original workspace and HOME deleted, separate runner verified archived checksums, Git refs, Dolt commit q7gg02qb, issues/dependencies/ready queue, exact Python and four bootstrap tests. [Locked CI 48600777472](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777472) passed. Earlier run 48600694968 failed at missing uv on restore; retain failure. See EVIDENCE_DEQ_004.md. Next: harden probe assertions and privacy safeguards, produce conditional infrastructure acceptance candidate. No external private authentication tested, independent reviewer or human acceptance obtained, or real issues created. G0 hold remains.

## Acceptance hardening candidate

Updated ignore/tracked-file guard, isolated HOME switching and strict same-title conflict assertions (exit 2, conflicts issues, pushed=false, unchanged remote ref, fresh reader). README now uses tracked lock; explicit private remote/single-writer policy. See DEQ_ACCEPTANCE_CANDIDATE.md. Successor CI must pass before human acceptance; prior DEQ-004 remains evidence only for prior executable candidate. No production remote, independent reviewer or gate acceptance.

## DEQ-005 final successor evidence and review handoff

Executable candidate 28715836dad8618b3016dc2f7054d31252685651 passed all three hosted workflows: [locked CI 48625894833](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894833), [strict conflict 48625894957](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894957), [cross-runner 48625894769](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894769). See EVIDENCE_DEQ_005.md. All 11 synthetic-scope DEQ checks DEQ-01–11 have supporting evidence (DEQ-05 upstream skill only; DEQ-08 synthetic remote only). DEQ-12 partial: tracking guard passed, actual authorization and private transport not qualified. [Draft PR #1](https://github.com/cschrupp/diesel_pricing/pull/1) open for independent review and human disposition; no merge. Current infrastructure acceptance candidate is author-reviewed, tests passed, not independently accepted. This documentation-only successor skips redundant CI; review exact executable SHA above and this evidence commit together. Next: independent review and explicit HA-DEQ conditional acceptance, owner-approved private Beads remote and private execution qualification, then separate independent design review/G0 and actual issue graph. These may be planned in parallel but no scientific implementation until G0. Main unchanged. Never push actual Dolt state to public origin. No actual issues initialized.

## Second-pass infrastructure review candidate

Reviewed PR #1 at dc659688249537c3a2361148e5d137ad2ff9b1e4. GitHub compare reports 13 commits, 24 changed files, no changes to scientific code, design artifacts, or original manifests; public repository matching-refs/dolt/ returned an empty array. No separate reviewer or human acceptance exists. Findings in DEQ_SECOND_PASS_REVIEW.md. Successor expands routine CI to main and PRs targeting main, expands recovery triggers to shared inputs and manual dispatch, retires expired-artifact-dependent one-off workflow, and adds fail-closed NUL-safe tracking guard plus synthetic positive/negative fixtures. Run successor CI before requesting acceptance. Production remote not provisioned; no G0 or actual backlog. See latest run IDs on resume.

## DEQ-006 material finding and corrective candidate

Second-pass normal push/PR CI and cross-runner recovery passed. Strict conflict regression FAILED: same-title overlap resolved by last-write-wins, exit 0, pushed=true. Preserve the counterexample, see EVIDENCE_DEQ_006.md. DEQ-09 now partial, overlapping writers not qualified. Successor characterizes both observed outcomes, and tests single serialized synthetic writer with stale-ref preflight. This is a scope restriction, not proof of safe concurrent writes. Actual production serialization and authentication remain pending. Review exact successor runs; no independent acceptance, real issues or G0.

## DEQ-007 — current review handoff

Executable candidate 898743b635d94ef26ec9f42ef07f4a80982fb263: [recovery run 48706256810](https://github.com/cschrupp/diesel_pricing/actions/runs/48706256810) PASS: disjoint updates, observed title conflict halted this time, explicit unqualified overlapping-writer message, stale-basis rejection before mutation, fresh replica resumed and final value recovered. [Push CI 48706256775](https://github.com/cschrupp/diesel_pricing/actions/runs/48706256775) and [PR CI 48706265440](https://github.com/cschrupp/diesel_pricing/actions/runs/48706265440) passed both jobs. Cross-runner DEQ-006 passed on a5e36a4 (cross-runner/lock/install inputs unchanged by DEQ-007). See EVIDENCE_DEQ_007.md. Strict DEQ-006 failure remains a material counterexample. DEQ-09 partial and DEQ-12 partial; do not infer universal conflict safety or private transport. The proposed acceptance boundary is synthetic single-writer only; independent reviewer has not been available and no HA-DEQ/G0 acceptance or merge. Draft PR #1 remains open. Next human decision: approve the proposed separate PRIVATE repository cschrupp/diesel_pricing_beads (owner must create it or supply an existing private repo; this connector lacks repository creation), and identify independent reviewer or explicitly approve a revised review protocol. No credentials in chat/public Git. Private transport and exclusive-writer enforcement must qualify with synthetic data before real Beads initialization. See PRIVATE_BEADS_QUALIFICATION.md. Main remains unchanged. No science implementation.

## Private transport handoff — 2026-12-11

Owner created the proposed separate private Beads repository and authorized synthetic qualification. Verified private identity and read/write access; actual authenticated Git-backed publication, independent hosted runner recovery, anonymous read rejection, read-only push rejection, and exact synthetic-ref cleanup all succeeded. Connector independently verified no Dolt refs remain in either repository. Detailed run IDs, synthetic ref and evidence are retained only in the private repository's docs/EVIDENCE_PDEQ_001.md and docs/CHECKPOINT.md. The one-off mutation workflow is retired after qualification; no real state initialized. P-DEQ-01 intended identity and P-DEQ-02 synthetic transport passed, P-DEQ-03 partial (revocation not tested); wrong-remote negative case, exclusive writer enforcement, durable request/receipt, stale/replay/crash recovery, backup, public/private isolation and gate controls remain pending. An empty-ref check in the one-off script must be made fail-closed in any successor. No private credential or raw logs in public Git. Next: qualify P-DEQ-04–09 and remaining negative identity/credential cases, then independent review and human acceptance. Main unchanged; G0 pending; PR #1 remains draft. No scientific implementation.
