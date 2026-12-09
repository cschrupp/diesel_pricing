# Infrastructure qualification matrix

Status is evidence-based; no check is accepted by documentation alone.

| ID | Challenge | Current state |
|---|---|---|
| DEQ-01 | Clean checkout pinned commit | Hosted checkout passed; chat shell DNS blocked |
| DEQ-02 | Exact Python target | FAIL on uv 0.10.0; retry candidate 0.13.13 |
| DEQ-03 | Reviewed lock and locked sync | Pending |
| DEQ-04 | Bootstrap tests on target | Pending |
| DEQ-05 | Exact upstream skill | Read v1.3.4; custom skill not supplied |
| DEQ-06 | Pinned verified CLI | PASS on hosted Linux; checksum and version verified |
| DEQ-07 | Synthetic issue dependency and claim | PASS on hosted Linux; dependency, claim, close, ready and commit |
| DEQ-08 | Two-replica sync and restore | Pending approved isolated remote |
| DEQ-09 | Concurrent update/conflict | Pending |
| DEQ-10 | CI execution and evidence retrieval | Run 48363905357 retrieved; mixed result |
| DEQ-11 | Destroy/reconstruct from durable state | Pending |
| DEQ-12 | Gate and privacy controls | Documented; enforcement review pending |

No real backlog may be initialized until human approval and persistence qualification. Synthetic tests are not scientific qualification.
