# DEQ-004 observed evidence — 2026-12-10

## 1. Overlapping edits

Candidate 726618cf8586a32bb5acb5fbd5e96e805d702a3a; [run 48600693634](https://github.com/cschrupp/diesel_pricing/actions/runs/48600693634), recovery job 149345811556 SUCCESS. Verified actual logs:
- Seed Dolt commit ogko30s3 restored after workspace/HOME deletion.
- Disjoint edits recovered on both replicas.
- Conflicting edits to the same issue title: bd sync --json returned exit 2, status "conflict", conflicts ["issues"], pushed false, attempts 1 and rows_corrected 0. No scripted resolution or force.
- Probe accepted either explicit convergence or halt; logs establish the halt for this case only. Stronger assertions and remote-ref preservation check proposed for successor. Warning: .beads directory permissions 0750, recommended 0700.

## 2. Fresh hosted runner recovery

Candidate 7ba7275f1764c2d54d4310073b293cc9ca6652de; [run 48600777375](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777375), seed job 149346163066 and restore job 149346351054 SUCCESS. Checkout fetched candidate SHA. Seed workspace and isolated HOME deleted; only synthetic bare remote archive and oracle transferred. Eight artifact checksum entries checked, Git main and Dolt refs verified, Dolt commit q7gg02qb matched. Issue identity, title, status, close reason, dependencies and ready set matched. Target Python installed, 20 R1/R2 checksums and 4 tests passed. Separate hosted jobs, not an authenticated shared external remote.

## 3. Regression and retained failure

[Run 48600777472](https://github.com/cschrupp/diesel_pricing/actions/runs/48600777472), same candidate, environment job 149346163252 and beads job 149346163557 SUCCESS. CPython 3.14.10, 20 checksums, 4 tests (0.19s), Beads release checksum and synthetic probe.
[Run 48600694968](https://github.com/cschrupp/diesel_pricing/actions/runs/48600694968), earlier candidate, seed passed, restore job 149346199947 FAILED with "Install uv 0.13.13 first" (exit 1). Corrected successor explicitly installs uv and passed. Failure remains part of the record.

## 4. Limitations

No actual BDPL issue state, private remote, credentials or real synchronization exercised. No universal guarantee that every conflict halts. No independent reviewer or human gate acceptance. Short printed Dolt commit identity corroborated by exact Git ref checksum; not a full Dolt history audit. Build backend and hosted image not immutable. This is observed synthetic infrastructure evidence, not a scientific qualification or G0 acceptance.
