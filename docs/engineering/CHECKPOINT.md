# DEQ recovery checkpoint

Status: infrastructure candidate; G0 pending; scientific implementation not authorized.
Base main: c6fca2c211005863d8cd7419345a3b49dccb636e. Work branch: infra/deq-recovery. Obtain exact current head from GitHub before resuming.

Checkpoint 1: f68ef6855ab2a9e2ab7f678ed00f213c08cf7ff4 — recovery protocol, upstream skill and release provenance.
Checkpoint 2: bootstrap, installer, synthetic probe and DEQ matrix. Read branch head for exact candidate.

Observed chat runtime: Python 3.13.5, uv 0.10.0, Git 2.47.3, bd missing. git ls-remote and curl to github.com failed DNS (exit 128 and 6). Connector read upstream and project successfully. Scripts are candidates; target execution not yet observed. No real Beads initialization or remote writes.

Next: configure CI with explicit provisional lock generation in isolated runner, retrieve lock for review and commit, qualify locked runs; execute synthetic Beads probe. Establish safe isolated sync remote before DEQ-08/09/11. No public real Dolt history. See DEQ_MATRIX.md.
