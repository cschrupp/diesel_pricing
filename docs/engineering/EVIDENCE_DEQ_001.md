# DEQ-001 observed evidence

Commit: 4b5e12aacb739485e2fba380a00c3613d919f990
Run: https://github.com/cschrupp/diesel_pricing/actions/runs/48363905357

| Job | ID | Result |
|---|---|---|
| beads | 148517572158 | success |
| environment | 148517572846 | failure |

Verified from retrieved job logs: archive checksum OK; bd version 1.3.4 (7ef2fd05e); dependency created, blocker claimed and closed, ready queue assertions and local Dolt commit completed; script printed "Synthetic dependency and local commit probe passed; remote recovery not tested." No project issues were created. The environment job's shell syntax and uv step passed, but the bootstrap exited 2 with "No download found for request: cpython-3.14.10-linux-x86_64-gnu". No lock or Python target qualification. This summary is not independent acceptance. Next candidate upgrades uv to 0.13.13; retain failed run. Shared persistence remains unqualified.
