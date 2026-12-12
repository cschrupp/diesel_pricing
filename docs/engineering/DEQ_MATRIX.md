# Infrastructure qualification matrix

Status is evidence-based; no check is accepted by documentation alone.

| ID | Challenge | Current state |
|---|---|---|
| DEQ-01 | Clean checkout pinned commit | Hosted checkout passed; chat shell DNS blocked |
| DEQ-02 | Exact Python target | PASS on hosted Linux with uv 0.13.13 |
| DEQ-03 | Reviewed lock and locked sync | PASS: exact reviewed lock committed and fresh locked replay |
| DEQ-04 | Bootstrap tests on target | PASS: 4/4 on fresh locked CPython 3.14.10 |
| DEQ-05 | Exact upstream skill | Read v1.3.4; custom skill not supplied |
| DEQ-06 | Pinned verified CLI | PASS on hosted Linux; checksum and version verified |
| DEQ-07 | Synthetic issue dependency and claim | PASS on hosted Linux; dependency, claim, close, ready and commit |
| DEQ-08 | Two-replica sync and restore | PASS synthetic local and actual authenticated private Git-backed remote; real production workflow pending |
| DEQ-09 | Concurrent update/conflict | PARTIAL: disjoint updates pass; same-title halt and last-write-wins both observed; overlapping writers NOT qualified; serialized synthetic writer and stale-basis rejection PASS; production serialization pending; synthetic private transport separately passed |
| DEQ-10 | CI execution and evidence retrieval | Observed results and failures preserved in DEQ-001–007 |
| DEQ-11 | Destroy/reconstruct from durable state | PASS: separate hosted runner restored synthetic Git refs, Dolt commit, issues, dependencies and ready queue; and separate synthetic authenticated private Git remote recovery verified |
| DEQ-12 | Gate and privacy controls | PARTIAL: guard positive and four negative fixtures passed; synthetic private transport and read-only rejection passed; production authorization, exclusive writer and independent review pending |

No real backlog may be initialized until human approval and persistence qualification. Synthetic tests are not scientific qualification.

### Private successor boundary

Atomic Dolt/journal publication, seeded replay and stale-candidate rejection, simulated pre/post-publish interruption recovery and scoped forbidden-operation rejection passed. DEQ-09 and DEQ-12 remain partial until production writer enforcement, durable intake, cancellation recovery, credential revocation, backup and authorization are qualified. No overlapping writer safety claim.

### Private committed-intake successor boundary

Bounded externally committed synthetic batch, exact content binding, seven receipts, replay and altered-payload rejection, scoped policy denial and same-repository backup restoration passed. DEQ-09/12 remain partial: production ownership, genuine human/role attestation, cancellation and revocation, backup retention and independent review unresolved. No actual issue initialization or production acceptance.
