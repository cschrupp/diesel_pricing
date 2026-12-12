#!/usr/bin/env bash
set -euo pipefail
umask 077
# Two jobs exchange ONLY synthetic Git remote bytes and a verification oracle.
# No live project database, credentials, or external remote is involved.
mode="${1:?seed or recover}"
out="$(realpath "${2:?artifact directory}")"
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT
unset BEADS_DIR BEADS_DOLT_PASSWORD DOLT_REMOTE_USER DOLT_REMOTE_PASSWORD
export HOME="$root/home" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null BD_NON_INTERACTIVE=1
export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
mkdir -p "$HOME"
bd --version
setup_clone() {
  local name="$1"
  git clone "file://$root/remote.git" "$root/$name"
  cd "$root/$name"
  git config user.name "DEQ synthetic $name"
  git config user.email "deq-$name@example.invalid"
}
read_id() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$1"; }
if [[ "$mode" == seed ]]; then
  git init --bare -b main "$root/remote.git"
  setup_clone seed
  git commit --allow-empty -m 'synthetic seed'
  git push origin main
  bd init --prefix deq --non-interactive --skip-hooks --skip-agents
chmod 700 .beads
  bd create 'Synthetic closed prerequisite' -t task -p 1 --json > "$root/a.json"
  bd create 'Synthetic open dependent' -t task -p 2 --json > "$root/b.json"
  a="$(read_id "$root/a.json")"
  b="$(read_id "$root/b.json")"
  bd dep add "$b" "$a"
  bd update "$a" --claim
  bd close "$a" --reason 'Synthetic completion before runner reset'
  bd dolt commit
  bd dolt push
  printf '%s\n%s\n' "$a" "$b" > "$out/ids.txt"
  bd show "$a" --json > "$out/a.json"
  bd show "$b" --json > "$out/b.json"
  bd ready --json > "$out/ready.json"
  bd vc status | tee "$out/status.txt"
  git --git-dir="$root/remote.git" rev-parse refs/dolt/data > "$out/dolt-ref.txt"
  git --git-dir="$root/remote.git" rev-parse refs/heads/main > "$out/git-ref.txt"
  # Archive only the synthetic bare remote, not the workspace or HOME.
  tar -C "$root" -czf "$out/remote.tar.gz" remote.git
  (cd "$out" && sha256sum remote.tar.gz ids.txt a.json b.json ready.json status.txt dolt-ref.txt git-ref.txt > SHA256SUMS)
  cd "$root"
  rm -rf "$root/seed" "$HOME"
  test ! -e "$root/seed" && test ! -e "$HOME"
  echo 'Seed workspace and HOME destroyed; synthetic remote artifact only'
elif [[ "$mode" == recover ]]; then
  (cd "$out" && sha256sum -c SHA256SUMS)
  tar -xzf "$out/remote.tar.gz" -C "$root"
  test "$(git --git-dir="$root/remote.git" rev-parse refs/dolt/data)" = "$(cat "$out/dolt-ref.txt")"
  setup_clone recovered
  test "$(git rev-parse HEAD)" = "$(cat "$out/git-ref.txt")"
  bd bootstrap --yes
  chmod 700 .beads
  bd dolt remote list
  mapfile -t ids < "$out/ids.txt"
  bd show "${ids[0]}" --json > "$root/a.json"
  bd show "${ids[1]}" --json > "$root/b.json"
  bd ready --json > "$root/ready.json"
  bd vc status | tee "$root/status.txt"
  python3 - "$out" "$root" <<'PY'
import json,pathlib,re,sys
before,after=map(pathlib.Path,sys.argv[1:])
def read(p,n): return json.loads((p/n).read_text())
def issue(p,n):
    x=read(p,n)
    return x[0] if isinstance(x,list) else x
for n in ("a.json","b.json"):
    a,b=issue(before,n),issue(after,n)
    for k in ("id","title","status","close_reason","dependencies"):
        assert a.get(k)==b.get(k),(n,k)
assert issue(after,"a.json")["status"]=="closed"
assert {x["id"] for x in read(before,"ready.json")}=={x["id"] for x in read(after,"ready.json")}
def commit(p):
    m=re.search(r"Commit:\s*(\S+)",(p/"status.txt").read_text())
    assert m, "missing Dolt commit identity"
    return m.group(1)
assert commit(before)==commit(after)
print("DEQ-11 cross-runner restore: Git refs, Dolt commit, issues, dependencies and ready queue verified")
PY
else
  echo 'invalid mode' >&2; exit 2
fi
