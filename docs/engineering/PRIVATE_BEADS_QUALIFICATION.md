# Private Beads production extension — proposal, not authorized

Recommend retaining public scientific source cschrupp/diesel_pricing and creating a separate private owner repository cschrupp/diesel_pricing_beads for actual Dolt state and private runner workflows. Owner must create/approve it and enable appropriate access; the available GitHub connector does not expose repository creation. Do not create real tasks until HA-DEQ disposition, private extension and G0 are accepted. Never mirror the database to the public origin.

## Architecture
Private workflow is the sole writer and synchronizer; no direct concurrent mutation from ChatGPT, local workstation or other agents. Public source can be read at exact SHA; private workflow accepts reviewed typed requests (not arbitrary shell commands), validates author/gate/issue/revision, checks fresh remote ref while holding exclusive writer ownership, applies allowed mutation, commits, verifies publication, records durable private audit receipt. Read-only replicas are permitted. Do not confuse GitHub Actions concurrency grouping (which may cancel pending jobs) with a durable queue: preserve requests and receipts and ensure no dropped or duplicate mutation. Use approved least-privilege credentials in private secret store only; never include credentials in URLs or logs. If private token cannot access Dolt refs, stop and review alternatives. No actual configuration or secrets in this public proposal.

## Required extension tests (synthetic only)
| ID | Test | Acceptance |
|---|---|---|
| P-DEQ-01 | Identity and visibility | Confirm owner-approved private destination; reject public/wrong remote before any write |
| P-DEQ-02 | Authenticated ref transport | Push, pull, and new-runner bootstrap through actual private remote; compare exact refs and issue/dependency state |
| P-DEQ-03 | Credential negative controls | Read-only or revoked credential cannot publish; no secret exposure; no fallback to public remote |
| P-DEQ-04 | Exclusive writer | Multiple submitted requests cannot overlap mutation; no out-of-band writer; queue retains pending operations despite runner cancellation |
| P-DEQ-05 | Stale and replay | Reject stale basis and duplicated request, preserve remote; re-read and explicit new authorization when needed |
| P-DEQ-06 | Crash before/after publish | Recover request and receipt, detect already-published mutation, no duplicate or lost task update |
| P-DEQ-07 | Recovery and backup | Independent fresh runner recovers authoritative state; backup retention and restore demonstrated |
| P-DEQ-08 | Public/private isolation | No real state, task descriptions, credentials, or database refs in public repo, logs or artifacts |
| P-DEQ-09 | Gate policy | Unauthorized scientific task, merge, close or acceptance request rejected; verify independent/human decision records |

Owner choice and independent review remain required. Recommend private repository creation by owner, then explicitly approve synthetic P-DEQ work. No real issue or secret requested in chat.

## Observed private transport increment — 2026-12-11

Owner-created private remote verified. All three jobs of the initial authenticated synthetic transport test passed: write-scoped seed, separate read-only restore and rejection of a synthetic write, exact synthetic cleanup. P-DEQ-01 intended identity/visibility pass (wrong destination negative control pending); P-DEQ-02 synthetic private transport pass; P-DEQ-03 anonymous and read-only denial pass (revocation pending). P-DEQ-04–09 remain pending. Private evidence retained in its own repository, no actual tasks or credentials in public Git. The one-off mutation workflow is retired to protect future state; any successor must use fail-closed remote listing and a newly approved scope. No production authorization or independent acceptance implied.

## Observed atomic journal increment — 2026-12-11

Actual private GitHub atomic two-ref publication succeeded; six hosted jobs passed, including simulated process interruption before/after publish, replay suppression, stale atomic contender rejected with both refs unchanged, stale request and unauthorized-operation rejection, independent read-only verification, exact synthetic cleanup. P-DEQ-04 atomic publication component passed (exclusive writer enforcement and scheduling remain pending); P-DEQ-05 fixed replay/stale fixtures passed; P-DEQ-06 simulated before/after interruption and independent recovery passed (mid-flight failures/cancellation pending); P-DEQ-09 scoped forbidden-operation fixture passed (full gate authentication pending). Three synthetic identity predicate negative cases passed. Revocation, durable intake, backup retention, isolation and full authorization remain open. Private evidence retained; active one-off mutator retired. No actual project tasks or production authorization.

## Observed committed-intake and backup increment

All five private hosted jobs passed. Seven separately submitted synthetic requests bound by an exact-content synthetic approval: one applied, one replay suppressed, five rejected (altered logical-ID payload, stale basis, forbidden operation, no approval, invalid title). Separate read-only receipt verification, archival of exact synthetic Dolt revision and fresh-runner restoration from private retained backup passed. P-DEQ-04/05 bounded intake/replay/collision/stale cases demonstrated; P-DEQ-07 same-repository backup restoration demonstrated, retention and independent failure domain pending; P-DEQ-09 scoped policy checks demonstrated, real human approval/role enforcement pending. Synthetic manifest is not human authorization. Production writer, cancellation, revocation, comprehensive isolation, independent review and formal acceptance remain pending. Private evidence retained; no actual tasks. Proposed next decision: narrow owner-controlled pilot rather than a general orchestration platform, or explicitly amend the workflow to a human-operated path.
