# DEQ infrastructure acceptance candidate (HA-DEQ proposal, not an accepted gate)

Date: 2026-12-10. Design baseline remains R2 + R2-A1; G0 pending. No scientific source or backlog authorization. Review the immutable evidence files DEQ-001 through DEQ-007 and the current matrix. This document requests human disposition, not automatic acceptance.

## Proposed acceptance boundary
Accept only the reproducible public-code / synthetic-test environment: hosted Linux checkout, Python 3.14.10, uv 0.13.13, exact tracked uv.lock, Beads 1.3.4 archive with SHA256, local synthetic issue lifecycle, Git-backed synthetic Dolt recovery, disjoint synthetic concurrency observation, single serialized synthetic writer with stale-basis rejection, and two-hosted-job reconstruction; overlapping writers excluded. Prior executable candidate 28715836dad8618b3016dc2f7054d31252685651 passed DEQ-005; later strict conflict failure DEQ-006 narrows the boundary. Current executable candidate 898743b635d94ef26ec9f42ef07f4a80982fb263 passed locked push/PR CI and the serialized synthetic probe (DEQ-007). Tests do not establish a permanent network-authenticated remote or full OS/build reproducibility. Do not confuse this with G0 or S00.

## Author-side review findings and dispositions

| Finding | Severity | Disposition / closure requirement |
|---|---|---|
| F01: Real Dolt remote not authenticated or authorized | Blocking production | Owner approves separate private remote; run private synthetic authenticated push/pull/reset and least-privilege audit |
| F02: A title conflict halted in some runs and auto-merged in another | High / production blocker | Strict assumption contradicted; exclusive serialized writer and stale-basis synthetic probe passed; private enforcement pending |
| F03: Local probe HOME was reused when changing cwd; permission warnings | Medium | Explicit per-replica HOME and private umask/permissions; successor probes passed |
| F04: Public repo lacks defense in depth against accidental local state tracking | High | Ignore .beads and output dirs; ignore and tracked-file guard passed; no real public logs/artifacts/refs; actual confidentiality requires private remote and credentials |
| F05: Lockfile fixed; README still advised unlocked sync | Medium | README uses uv --locked; clean rerun passed |
| F06: Hosted OS, uv distribution trust, Python download and build-system setuptools range not fully immutable | Medium | Document boundary; before scientific qualification pin/review build environment and numerical stack as required; no bit-identical claim |
| F07: Custom engineering skill and independent reviewer unavailable | Blocking formal acceptance | Acquire/approve project-specific workflow, separate reviewer inspects candidate, evidence and residual risks |
| F08: No direct shell GitHub access in chat; connector not a Dolt transport | Blocking production | Private runner or approved network-enabled workstation executes actual bd; confirm durable audit/handoff, no arbitrary shell execution interface exposed |
| F09: Synthetic artifact expires | Medium | Durable evidence in Git; reproduce probe from tracked code. Do not treat public artifact as production backup. |

## Production design candidate (not provisioned)
Keep source and sanitized scientific evidence in public BDPL repo. Use an owner-approved private Git repository for Dolt state, with no public mirror or unreviewed export. Private execution environment uses narrowly scoped credentials via secret manager, verifies target remote before any mutation, uses single writer/serialized task ownership, and records audit evidence privately. Public workflows remain read-only and synthetic. Do not pass secrets or issue data through public logs or artifacts. Verify remote identity and second-replica state, test auth rejection, revocation and recovery, and confirm retention and backup policy before initializing real BDPL issues. Do not create or push a private remote without explicit approval.

## Required human dispositions
1. Independent review of exact executable candidate and CI evidence; decide each finding, residual risk, and conditional acceptance.
2. Accept or reject the synthetic infrastructure boundary. No scientific implementation or real Beads initialization implied.
3. Choose private storage and execution path; qualify it separately (DEQ-08/12 production extension).
4. Independently review R2 + R2-A1 and explicitly accept G0 before staging actual task graph.
5. Authorize actual Beads workspace initialization, mapping of design IDs to issued IDs, then S00.

Status: PROPOSED_NOT_ACCEPTED. Author review and scoped successor tests complete, with DEQ-09 and DEQ-12 partial; [draft PR #1](https://github.com/cschrupp/diesel_pricing/pull/1) open. Independent reviewer, human acceptance and production remote unresolved.

## Second-pass review

See DEQ_SECOND_PASS_REVIEW.md for additional pre-merge corrections. The review was performed by the implementing assistant, not an independent reviewer. Successor tests and human/independent dispositions remain required.

## Material qualification exception — DEQ-09

Repetition at a5e36a429250b9f99a0fdf430d53b77160daca83 contradicted the strict same-title halt expectation. Beads logged auto-merge/last-write-wins, exit 0, pushed=true. The strict run failed (retained). Overlapping writers are NOT qualified. Proposed synthetic scope accepts observation of either documented outcome, not their safety; production scope requires one exclusive writer across all mutations and synchronization, stale remote-basis rejection before any write, and private enforcement evidence. A read-only ref check is not an atomic lease and cannot replace serialization. Do not downgrade failure to a pass. See EVIDENCE_DEQ_006.md and the second-pass review.

DEQ-007 serialized probe passed; this does not close production serialization. See PRIVATE_BEADS_QUALIFICATION.md for proposed private transport/owner decision and remaining tests. No formal independent review occurred.

Owner-created private remote has passed synthetic authenticated publication and separate-runner recovery plus anonymous/read-only denial and cleanup. See PRIVATE_BEADS_QUALIFICATION.md; detailed evidence stays private. Production exclusive writer, request/receipt, crash/replay, revocation/identity negative controls, independent review and authorization remain open. This does not accept HA-DEQ or G0.

Synthetic atomic journal successor passed all six hosted jobs; private evidence retained. Atomic publication and fixed replay/crash cases support a narrower transaction mechanism, not production exclusive ownership or authorization. Do not infer G0 or HA-DEQ acceptance. Real initialization remains prohibited pending remaining controls and review.

Private committed-intake successor passed five hosted jobs; private evidence retained. Bounded intake and backup restoration are feasible, but synthetic approval is not a human attestation and same-repository backup does not establish independent disaster recovery. Request explicit owner disposition of a minimal human-controlled pilot or manual path and separate review; do not silently waive remaining production requirements or G0.
