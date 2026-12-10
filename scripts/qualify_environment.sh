#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git rev-parse HEAD
uv --version
test -f uv.lock
uv lock --check
# Defense in depth: do not track local Beads state or synthetic outputs.
for candidate in .beads/embeddeddolt/probe nested/.beads/metadata.json deq-output/qualification.log synthetic-remote/remote.tar.gz; do
  git check-ignore -q -- "$candidate" || { echo "Missing ignore rule: $candidate" >&2; exit 1; }
done
if git ls-files | grep -E '(^|/)(\.beads|deq-output|synthetic-remote)/'; then
  echo 'Prohibited local Beads or qualification output is tracked' >&2
  exit 1
fi
echo 'DEQ-12 local state tracking guard passed'
uv run --locked python -c 'import sys; from pathlib import Path; assert ".".join(map(str,sys.version_info[:3])) == Path(".python-version").read_text().strip(); print(sys.version)'
(cd docs/design/R1 && sha256sum -c SHA256SUMS)
(cd docs/design/R2 && sha256sum -c SHA256SUMS)
uv run --locked pytest -q
uv run --locked python -m bdpl
