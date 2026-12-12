# DEQ-005 — acceptance hardening regression evidence (2026-12-10)

Executable candidate: 28715836dad8618b3016dc2f7054d31252685651. All three workflows succeeded; checked job conclusions and actual logs.

| Workflow | Run | Job(s) | Result |
|---|---|---|---|
| Locked environment and local Beads | [48625894833](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894833) | 149436384821 environment; 149436384271 beads | PASS |
| Strict same-title conflict | [48625894957](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894957) | 149436384357 recovery | PASS |
| Cross-runner restoration | [48625894769](https://github.com/cschrupp/diesel_pricing/actions/runs/48625894769) | 149436384410 seed; 149436560319 restore | PASS |

Environment log: exact CPython 3.14.10, DEQ-12 local state tracking guard passed, all 20 R1/R2 checksums OK, 4 tests passed in 0.23s. Beads archive checksum and 1.3.4 version verified; local dependency probe passed.

Conflict log: first workspace and HOME destroyed; disjoint updates recovered on both replicas; same-field sync exit 2; strict assertions verified conflict status, pushed=false, unchanged refs/dolt/data, and fresh reader sees previously published title. No force or scripted conflict resolution.

Cross-runner log: seed workspace and HOME destroyed; only synthetic remote and oracle transferred. Fresh restore verified local tracking guard, four tests (0.25s), Git refs, Dolt commit, issues, dependencies, ready queue. Successor scripts select per-replica HOME and restrict permissions.

Limitations: tested one conflict class, not all conflicts; synthetic local Git remote and artifact transport, not private authenticated production network. Git ignore and tracked-file check do not prevent forced commits, public Dolt pushes, secrets in arbitrary files or public logs. Public workflows remain synthetic and read-only. Custom skill, independent review, private remote choice and actual authorization unresolved. Runtime/dev lock is not a bit-identical build or OS guarantee. No real BDPL issues or scientific implementation.

Draft review: https://github.com/cschrupp/diesel_pricing/pull/1. Author-side findings in DEQ_ACCEPTANCE_CANDIDATE.md; no independent acceptance or merge.
