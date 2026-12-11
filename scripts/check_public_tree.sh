#!/usr/bin/env bash
set -euo pipefail
# Run in the worktree to check. No network access or write operation.
for candidate in .beads/embeddeddolt/probe nested/.beads/metadata.json deq-output/qualification.log synthetic-remote/remote.tar.gz; do
  git check-ignore --no-index -q -- "$candidate" || { echo "Missing ignore rule: $candidate" >&2; exit 1; }
done
# NUL-delimited paths, fail closed on a git error; no pipe-to-grep SIGPIPE ambiguity.
git ls-files -z | python3 -c '
import sys
paths = sys.stdin.buffer.read().split(b"\0")
bad = [p for p in paths if any(x in (b".beads", b"deq-output", b"synthetic-remote") for x in p.split(b"/"))]
if bad:
    for p in bad:
        print("Prohibited tracked path:", repr(p), file=sys.stderr)
    sys.exit(1)
'
echo 'DEQ-12 local state tracking guard passed'
