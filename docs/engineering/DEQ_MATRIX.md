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
| DEQ-08 | Two-replica sync and restore | PASS synthetic local Git-backed remote; external auth pending |
| DEQ-09 | Concurrent update/conflict | Disjoint changes PASS; same-field test pending |
| DEQ-10 | CI execution and evidence retrieval | Observed runs 48363905357, 48364103576, 48600265976, 48600375524; evidence in DEQ-001–003 |
| DEQ-11 | Destroy/reconstruct from durable state | PASS same-host workspace + HOME reset; separate-runner test pending |
| DEQ-12 | Gate and privacy controls | Documented; enforcement review pending |

No real backlog may be initialized until human approval and persistence qualification. Synthetic tests are not scientific qualification.
