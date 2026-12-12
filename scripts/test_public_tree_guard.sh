#!/usr/bin/env bash
set -euo pipefail
umask 077
guard="$(realpath "$(dirname "$0")/check_public_tree.sh")"
ignore="$(realpath "$(dirname "$0")/../.gitignore")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
# Isolated Git fixture only, not a modification to project history.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
export HOME="$tmp/home" XDG_CONFIG_HOME="$tmp/home/.config" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
mkdir -p "$HOME" "$tmp/repo"
cd "$tmp/repo"
git init -q
cp "$ignore" .gitignore
git add .gitignore
bash "$guard"
mkdir -p nested/.beads deq-output synthetic-remote
# A force-added file with a newline catches incorrect line-based parsing.
file=$'nested/.beads/issue\nstate.json'
printf 'synthetic only\n' > "$file"
git add -f -- "$file"
if bash "$guard" > "$tmp/negative.log" 2>&1; then
  echo 'FAIL: force-added local state escaped guard' >&2; exit 1
fi
grep -F 'Prohibited tracked path:' "$tmp/negative.log"
git rm --cached -f -- "$file" >/dev/null
printf 'synthetic only\n' > deq-output/qualification.log
git add -f deq-output/qualification.log
if bash "$guard" > "$tmp/negative.log" 2>&1; then
  echo 'FAIL: tracked qualification output escaped guard' >&2; exit 1
fi
grep -F 'Prohibited tracked path:' "$tmp/negative.log"
git rm --cached -f deq-output/qualification.log >/dev/null
printf 'synthetic only\n' > synthetic-remote/remote.tar.gz
git add -f synthetic-remote/remote.tar.gz
if bash "$guard" > "$tmp/negative.log" 2>&1; then
  echo 'FAIL: tracked synthetic archive escaped guard' >&2; exit 1
fi
grep -F 'Prohibited tracked path:' "$tmp/negative.log"
git rm --cached -f synthetic-remote/remote.tar.gz >/dev/null
sed -i '/^\.beads\/$/d' .gitignore
if bash "$guard" > "$tmp/negative.log" 2>&1; then
  echo 'FAIL: missing ignore rule escaped guard' >&2; exit 1
fi
grep -F 'Missing ignore rule:' "$tmp/negative.log"
cp "$ignore" .gitignore
bash "$guard"
echo 'DEQ-12 guard positive and four negative fixtures passed'
