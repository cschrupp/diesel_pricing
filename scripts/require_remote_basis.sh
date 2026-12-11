#!/usr/bin/env bash
set -euo pipefail
# Read-only preflight; caller MUST already hold exclusive writer ownership.
# Not a CAS/lease. Never embed credentials in the remote URL.
remote="${1:?remote required}"
expected="${2:?expected Git ref required}"
[[ "$remote" != -* && "$expected" =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid remote or expected ref' >&2; exit 2; }
actual="$(git ls-remote --exit-code "$remote" refs/dolt/data)" || { echo 'Remote basis unavailable; stop' >&2; exit 3; }
[[ "$actual" == "$expected"$'\t'refs/dolt/data ]] || { echo 'Stale or unexpected remote basis; stop before mutation' >&2; exit 4; }
echo 'Remote basis matches; exclusive writer prerequisite still applies'
