#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  "") mode=locked ;;
  --create-lock) mode=create ;;
  *) echo "Usage: $0 [--create-lock]" >&2; exit 2 ;;
esac
command -v uv >/dev/null || { echo 'Install uv 0.13.13 first' >&2; exit 1; }
[[ "$(uv --version | awk '{print $2}')" == 0.13.13 ]] || { echo 'Expected uv 0.13.13' >&2; exit 1; }
target="$(cat .python-version)"
if [[ "$mode" == locked && ! -f uv.lock ]]; then
  echo 'uv.lock absent: explicit initial --create-lock required; review and commit before locked qualification' >&2
  exit 3
fi
if [[ "$mode" == create && -e uv.lock ]]; then
  echo 'Refusing to replace existing lockfile' >&2; exit 3
fi
uv python install "$target"
if [[ "$mode" == create ]]; then uv lock --python "$target"; fi
uv sync --locked --python "$target"
uv run --locked python -c 'import sys; from pathlib import Path; assert ".".join(map(str,sys.version_info[:3])) == Path(".python-version").read_text().strip(); print(sys.version)'
