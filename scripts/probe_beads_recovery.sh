#!/usr/bin/env bash
set -euo pipefail
umask 077
script_dir="$(cd "$(dirname "$0")" && pwd)"
# All state is synthetic. A disposable bare Git remote represents durable storage.
# No project origin, credentials, or network remote is used.
command -v bd >/dev/null
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT
unset BEADS_DIR BEADS_DOLT_PASSWORD DOLT_REMOTE_USER DOLT_REMOTE_PASSWORD
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null BD_NON_INTERACTIVE=1
export HOME="$root/home-a"
export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
mkdir -p "$HOME"
git init --bare -b main "$root/remote.git"
git clone "file://$root/remote.git" "$root/a"
cd "$root/a"
git config user.name 'DEQ synthetic A'
git config user.email 'deq-a@example.invalid'
git commit --allow-empty -m 'synthetic seed'
git push origin main
bd init --prefix deq --non-interactive --skip-hooks --skip-agents
chmod 700 .beads
bd dolt remote list
bd create 'DEQ recovery prerequisite' -t task -p 1 --json > "$root/a1.json"
bd create 'DEQ recovery dependent' -t task -p 2 --json > "$root/a2.json"
read_id() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$1"; }
a="$(read_id "$root/a1.json")"
b="$(read_id "$root/a2.json")"
bd dep add "$b" "$a"
bd update "$a" --claim
bd close "$a" --reason 'Synthetic completed before reset'
bd dolt commit
bd dolt push
git --git-dir="$root/remote.git" show-ref refs/dolt/data
bd show "$a" --json > "$root/before-a.json"
bd show "$b" --json > "$root/before-b.json"
bd ready --json > "$root/before-ready.json"
bd vc status
cd "$root"
rm -rf "$root/a" "$root/home-a"
test ! -e "$root/a" && test ! -e "$root/home-a"
echo 'First workspace and isolated HOME destroyed'
# Recover with a new clone and HOME, only remote + synthetic oracle remain.
new_workspace() {
  local name="$1"
  export HOME="$root/home-$name"
  export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
  mkdir -p "$HOME"
  git clone "file://$root/remote.git" "$root/$name"
  cd "$root/$name"
  git config user.name "DEQ synthetic $name"
  git config user.email "deq-$name@example.invalid"
  bd bootstrap --yes
  chmod 700 .beads
  bd dolt remote list
}
new_workspace b
bd show "$a" --json > "$root/after-a.json"
bd show "$b" --json > "$root/after-b.json"
bd ready --json > "$root/after-ready.json"
bd vc status
python3 - "$root" "$a" "$b" <<'PY'
import json, pathlib, sys
p=pathlib.Path(sys.argv[1]); a,b=sys.argv[2:]
def load(name):
    return json.loads((p/name).read_text())
def issue(name):
    data=load(name)
    return data[0] if isinstance(data,list) else data
for suffix,expected in [('a',a),('b',b)]:
    before=issue('before-'+suffix+'.json')
    after=issue('after-'+suffix+'.json')
    for key in ('id','title','status','close_reason','dependencies'):
        assert before.get(key)==after.get(key),(key,before.get(key),after.get(key))
    assert after['id']==expected
assert issue('after-a.json')['status']=='closed'
assert a in {x['id'] for x in issue('after-b.json').get('dependencies',[])}
def ready(name):
    return {x['id'] for x in load(name)}
assert ready('before-ready.json')==ready('after-ready.json')
assert b in ready('after-ready.json') and a not in ready('after-ready.json')
print('DEQ-08/11 synthetic identity/status/dependency/ready recovery assertions passed')
PY
# Re-select both cwd and HOME for every operation on each replica.
activate_replica() {
  local name="$1"
  export HOME="$root/home-$name"
  export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
  cd "$root/$name"
}
# Two independent replicas make disjoint updates before either is pushed.
new_workspace c
activate_replica b
bd create 'DEQ disjoint replica B' -t task -p 2 --json > "$root/replica-b.json"
bd dolt commit
activate_replica c
bd create 'DEQ disjoint replica C' -t task -p 2 --json > "$root/replica-c.json"
bd dolt commit
activate_replica b
bd dolt push
activate_replica c
bd sync --json
activate_replica b
bd dolt pull
x="$(read_id "$root/replica-b.json")"
y="$(read_id "$root/replica-c.json")"
test "$x" != "$y"
for replica in b c; do
  activate_replica "$replica"
  bd show "$x" --json
  bd show "$y" --json
done
echo 'DEQ-09 disjoint concurrent changes recovered on both replicas; conflicting updates not yet tested'

# Characterize same-field edits: both halt and automatic last-write-wins have been observed.
# This is not a qualification of overlapping writers. The earlier strict failure is retained.
# Never use force, ours/theirs or silently choose a winner in our own script.
activate_replica b
bd update "$b" --title 'DEQ conflict value B'
bd dolt commit
activate_replica c
bd update "$b" --title 'DEQ conflict value C'
bd dolt commit
activate_replica b
bd dolt push
remote_before="$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)"
activate_replica c
set +e
bd sync --json > "$root/conflict-sync.json" 2> "$root/conflict-sync.stderr"
rc=$?
set -e
cat "$root/conflict-sync.json"
cat "$root/conflict-sync.stderr"
echo "DEQ-09 same-field sync exit: $rc"
# Do not treat automatic resolution as a safe concurrent-write outcome.
if [[ "$rc" -eq 2 ]]; then
  python3 - "$root/conflict-sync.json" <<'PY'
import json,sys
result=json.load(open(sys.argv[1]))
assert result["status"]=="conflict" and "issues" in result["conflicts"] and result["pushed"] is False, result
PY
  test "$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)" = "$remote_before"
  new_workspace d
  bd show "$b" --json > "$root/remote-conflict.json"
  python3 - "$root/remote-conflict.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); issue=d[0] if isinstance(d,list) else d
assert issue["title"]=="DEQ conflict value B", issue
PY
  echo 'DEQ-09 observation: conflict halted, remote unchanged'
elif [[ "$rc" -eq 0 ]]; then
  python3 - "$root/conflict-sync.json" <<'PY'
import json,sys
result=json.load(open(sys.argv[1]))
assert result["status"]=="ok" and result["pushed"] is True, result
PY
  grep -F 'settled last-write-wins' "$root/conflict-sync.stderr"
  test "$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)" != "$remote_before"
  new_workspace d
  bd show "$b" --json > "$root/remote-conflict.json"
  python3 - "$root/remote-conflict.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); issue=d[0] if isinstance(d,list) else d
assert issue["title"] in ("DEQ conflict value B","DEQ conflict value C"), issue
print("DEQ-09 observation: automatic last-write-wins published", issue["title"])
PY
else
  echo "Unexpected sync result: $rc" >&2; exit 1
fi
echo 'DEQ-09 overlapping writers remain UNQUALIFIED regardless of observed outcome'

# A serialized-writer simulation: one authorized writer at a time, stale basis rejected.
# The ref check is NOT an atomic lease; exclusive writer ownership is a prerequisite.
remote="file://$root/remote.git"
new_workspace e
basis="$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)"
new_workspace f
activate_replica e
bash "$script_dir/require_remote_basis.sh" "$remote" "$basis"
bd update "$b" --title 'DEQ serialized first'
bd dolt commit
bd dolt push
after_first="$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)"
test "$after_first" != "$basis"
activate_replica f
if bash "$script_dir/require_remote_basis.sh" "$remote" "$basis"; then
  echo 'FAIL: stale basis admitted' >&2; exit 1
fi
test "$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)" = "$after_first"
# New clone, fresh basis, no use of stale workspace for mutation.
new_workspace g
bash "$script_dir/require_remote_basis.sh" "$remote" "$after_first"
bd show "$b" --json > "$root/serialized-first.json"
python3 - "$root/serialized-first.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); issue=d[0] if isinstance(d,list) else d
assert issue["title"]=="DEQ serialized first", issue
PY
bd update "$b" --title 'DEQ serialized second'
bd dolt commit
bd dolt push
new_workspace h
bd show "$b" --json > "$root/serialized-second.json"
python3 - "$root/serialized-second.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); issue=d[0] if isinstance(d,list) else d
assert issue["title"]=="DEQ serialized second", issue
PY
echo 'DEQ-09 serialized synthetic writer and stale-basis rejection passed (not a production lock)'
