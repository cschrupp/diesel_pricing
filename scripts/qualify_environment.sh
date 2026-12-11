#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
git rev-parse HEAD
uv --version
test -f uv.lock
uv lock --check
bash scripts/check_public_tree.sh
bash scripts/test_public_tree_guard.sh
uv run --locked python -c 'import sys; from pathlib import Path; assert ".".join(map(str,sys.version_info[:3])) == Path(".python-version").read_text().strip(); print(sys.version)'
(cd docs/design/R1 && sha256sum -c SHA256SUMS)
(cd docs/design/R2 && sha256sum -c SHA256SUMS)
uv run --locked pytest -q
uv run --locked python -m bdpl
