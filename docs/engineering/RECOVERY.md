# Recovery-first development protocol (DEQ candidate)

Source of truth: GitHub commits, approved design, and (after qualification) a separately approved Beads remote. No local session is authoritative. Current work branch: infra/deq-recovery until explicit merge authorization. Main remains the design baseline. After approved merge, start from main or the exact authorized successor branch, never an obsolete review branch.

## Start after reset
1. Read AGENTS.md and this directory's CHECKPOINT.md. Inspect remote branch head, open PRs, and CI results; use exact commit SHAs. Do not assume previous local paths exist.
2. With network: git clone https://github.com/cschrupp/diesel_pricing.git; cd diesel_pricing; git fetch origin; git switch --track origin/infra/deq-recovery (for a fresh clone while the draft remains open). After acceptance and merge use the authorized branch instead. Confirm git rev-parse HEAD against the current checkpoint.
3. Without network: use GitHub connector to read the recursive tree at the selected commit and fetch files by immutable blob/ref. Reconstruct only needed files, verifying their Git blob SHA (SHA1 of "blob "+byte length+NUL+bytes). For full checkout use a network-enabled runner; connector read/write is not shell authentication.
4. Run scripts/bootstrap.sh on Linux with uv. Lockfile absence is a blocker for locked qualification, not permission to silently generate a different lock on every run. The initial lock must be generated on an isolated branch and reviewed.
5. Run scripts/qualify_environment.sh; retain the exit status and logs. Run the separate synthetic Beads probe only in disposable repositories. No real Beads init before human approval.
6. Recover authorized task and evidence. After Beads qualification: read pinned skill, bd prime, verify workspace/remote, pull, inspect ready/active tasks, then claim only authorized work. A ready issue is not authorization to bypass G0.

## Durable checkpoints
Commit every coherent increment (including partial infrastructure changes), push without force, verify remote head, record status and next action. For Beads, commit and synchronize separately only after the approved remote exists; a Git commit does not persist Dolt state. Do not force a conflict resolution. Retain candidate SHA, commands, observed output, environment fingerprints and CI run URLs; CI artifacts expire, so retain sanitized essential summaries in Git. Never claim an unobserved CI result. Do not store private data in public Git or Dolt history.

## Pinned upstream
Beads candidate v1.3.4, release 2026-11-04. Linux amd64 archive SHA256 175c26904bde3ff9168d2282ff6b56f17b17f60c22fa5acb3dacc9fb3465303a. See BEADS.md for commands and source URLs. Python target from .python-version; uv candidate 0.13.13 ([release](https://github.com/astral-sh/uv/releases/tag/0.13.13)); 0.10.0 failed to find Python 3.14.10. No installation from mutable main or curl-pipe-shell. No secrets in scripts.

## Completion boundary
DEQ is separate from S00; successful infrastructure tests do not accept R2 or authorize slices. Public repo remains public; private Beads remote choice and write permission require separate review.


## Proven recovery boundary
DEQ-004 demonstrated fresh hosted runner recovery using only the synthetic bare remote and verification oracle, along with checked-in project source and locked dependencies. This is not evidence of authenticated external Dolt sync or permanent remote retention. Public CI artifacts expire and must never carry actual project state. Read the current acceptance candidate and checkpoint; do not treat infrastructure results as G0 acceptance.

The one-off lock artifact retrieval workflow has been retired after successful byte-exact recovery; its source is retained in Git history at c2ec2833448c977f33b1b0ebc7256a48b2ed7f27. The committed uv.lock is now the reconstruction input, not the expiring artifact.

DEQ-007 adds a read-only stale remote-basis preflight, not an atomic lease. Use only while holding independently established exclusive production writer ownership. Public Git repository does not host real Dolt state. Production private transport pending; see PRIVATE_BEADS_QUALIFICATION.md.
