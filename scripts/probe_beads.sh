#!/usr/bin/env bash
set -euo pipefail
umask 077
# Explicitly synthetic, no network remote, no production workspace.
command -v bd >/dev/null
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT
export HOME="$root/home"
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_DATA_HOME="$HOME/.local/share"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null BD_NON_INTERACTIVE=1
unset BEADS_DIR BEADS_DOLT_PASSWORD DOLT_REMOTE_USER DOLT_REMOTE_PASSWORD
mkdir -p "$HOME" "$root/work"
cd "$root/work"
git init -q
git config user.name 'DEQ synthetic'
git config user.email 'deq@example.invalid'
git commit --allow-empty -qm 'synthetic baseline'
bd --version
bd init --prefix deq --non-interactive --skip-hooks --skip-agents
chmod 700 .beads
bd prime
bd create 'DEQ synthetic blocker' -t task -p 1 --json > "$root/a.json"
bd create 'DEQ synthetic dependent' -t task -p 2 --json > "$root/b.json"
read_id() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["id"])' "$1"; }
a="$(read_id "$root/a.json")"
b="$(read_id "$root/b.json")"
bd dep add "$b" "$a"
bd ready --json > "$root/ready.json"
check_ready() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); ids={x["id"] for x in d}; assert sys.argv[2] in ids and sys.argv[3] not in ids, ids' "$root/ready.json" "$1" "$2"; }
check_ready "$a" "$b"
bd update "$a" --claim
bd close "$a" --reason 'Synthetic probe only'
bd ready --json > "$root/ready.json"
check_ready "$b" "$a"
bd dolt commit
bd show "$b" --json
echo 'Synthetic dependency and local commit probe passed; remote recovery not tested.'
