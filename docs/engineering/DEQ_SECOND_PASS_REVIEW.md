# DEQ second-pass technical review (not independent)

Reviewed head dc659688249537c3a2361148e5d137ad2ff9b1e4; base c6fca2c211005863d8cd7419345a3b49dccb636e. Draft PR #1: https://github.com/cschrupp/diesel_pricing/pull/1. Compare: 13 commits, 24 changed files. Changes are infrastructure-only; no changes to design artifacts or scientific source. GitHub reports public visibility and no matching refs/dolt/ at review time. This is a point-in-time check, not proof of all historic confidentiality. Prior DEQ-005 logs and qualification boundary are retained.

Reviewer role: the same implementing assistant, conducting a second-pass technical assessment. Not an independent reviewer. No human acceptance, production credentials or real Beads state.

| Finding | Risk | Disposition |
|---|---|---|
| SR-01 Normal CI triggers only on the temporary branch | High: after merge, routine main/PR changes would lack ordinary regression checks | Enable main push and pull_request targeting main; retain read-only permissions, no persistent checkout credentials |
| SR-02 Synthetic recovery workflows watch only their own script/YAML | Medium: shared installer, lock and bootstrap changes could bypass recovery reruns | Include shared inputs in triggers; manual dispatch available after merge |
| SR-03 One-off lock transfer workflow depends on expiring artifact | Low: obsolete workflow may fail if re-run | Retire active workflow; preserve source in history and byte-identical tracked lock |
| SR-04 Guard uses grep pipeline with pipefail and line-based path parsing; no negative oracle | High: fail-open risk if git/grep errors or unusual paths | Standalone fail-closed NUL-safe check, isolated forced-tracking and missing-rule negative cases, positive controls; rerun hosted |
| SR-05 Recovery docs hardcode temporary branch | Medium: stale branch recovery after merge | Clarify authorized branch selection before and after acceptance |
| SR-06 Public repository remains public; no approved external Dolt endpoint or private runner | Production blocker | Obtain owner decision and qualify private authenticated transport using synthetic data only |
| SR-07 Skill is upstream, custom workflow not supplied; no separate reviewer | Acceptance blocker | Owner approves custom workflow or supplies it, independent reviewer assesses candidate and evidence |
| SR-08 Build image, backend and uv distribution not fully immutable | Scientific reproducibility limitation | Explicitly retain boundary; review/pin required dependencies before science qualification |
| SR-09 Real authorization and conflict ownership are procedural, not an enforced access control | Production blocker | Private transport, credential scope, serialized ownership, revocation/restore tests before real initialization |

Scope recommendation: conditional synthetic infrastructure acceptance only after successor tests and independent review. G0 and scientific implementation remain separate. No merge or production provisioning authorized by this record.

Proposed production architecture: separate private Git/Dolt state and private execution, source public. Alternatively, if owner prefers simplicity, make entire project private only by explicit owner decision; no visibility change attempted. Do not use public CI or public refs for real tasks.

## Material regression finding SR-10

At successor a5e36a4, strict overlapping-title probe failed due to observed last-write-wins (not a setup failure). Prior two halt observations remain valid but do not generalize. DEQ-09 partial; production requires exclusive serialized writes with stale-basis rejection and independently reviewed private enforcement. Characterization may report either explicit halt or last-write-wins; neither admits overlapping production writers. Retain failed strict run as counterexample.

## Dispositions after DEQ-007
SR-01/SR-02/SR-03/SR-04/SR-05: corrections committed; push and PR regressions passed, cross-runner DEQ-006 passed, guard positive plus four negative fixtures passed. SR-10: overlapping-writer safety assumption rejected; single serialized synthetic writer and stale-basis rejection passed, production enforcement remains blocking. SR-06/SR-07/SR-08/SR-09 remain as stated. Conditional recommendation for synthetic scope only. No independent signoff or merge.
