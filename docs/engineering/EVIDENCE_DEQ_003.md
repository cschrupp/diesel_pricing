# DEQ-003 observed evidence

## Exact lock and fresh hosted build

Commit ce2149a9851fbb1690c512dffd3412d486278a7b, [run 48600375524](https://github.com/cschrupp/diesel_pricing/actions/runs/48600375524). Both jobs successful. Environment 149344573535 installed exact CPython 3.14.10 using uv 0.13.13 and tracked lock c5d20889b1519ee9412386fd1919c772aaa27e09, resolved 12 packages, checked all 20 archived document SHA256 entries and passed 4 tests in 0.25s. Beads 149344574891 verified installation and synthetic probe again. No lock regeneration in CI.

## Synthetic Git remote recovery

Commit e65c174d590963719e4c0fd3a898a61902be643f, [run 48600265976](https://github.com/cschrupp/diesel_pricing/actions/runs/48600265976), job 149344180480 success. Local file:// bare Git origin received refs/dolt/data af3da3f9f649916b6feb7e1fe701d6f47ab36bd2. Seed workspace and isolated HOME deleted. New clone bootstrapped from remote; Dolt commit 3r45a14p matched; exact issue identity, status, close reason, dependencies, and ready queue checked. Two replicas then created independent issues, committed, pushed/synced/pulled and both could read both issue IDs. No same-field conflict test in this run. Same host, different workspaces; not authenticated network synchronization. No actual project records, no real remote mutation.

Next: cross-job fresh runner recovery (artifact carries synthetic bare remote and oracle, not original workspace), same-field concurrent-edit test. Independent human acceptance and production privacy/remote choice pending.
