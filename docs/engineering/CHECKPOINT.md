# DEQ recovery checkpoint

Status: infrastructure candidate; G0 pending; scientific implementation not authorized.
Base main: c6fca2c211005863d8cd7419345a3b49dccb636e. Work branch: infra/deq-recovery. Obtain exact current head from GitHub before resuming.

Observed in chat container: Python 3.13.5, uv 0.10.0, Git 2.47.3, bd missing. git ls-remote and curl to github.com failed DNS (exit 128 and 6). GitHub connector read upstream release and skill and project main successfully. No real Beads initialization or remote writes.

Next: add pinned bootstrap and CI/probe scripts, validate static syntax and inspect actual runner results. Lockfile, Python 3.14 target, Beads execution, remote persistence and independent review pending.
