#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || { echo 'Only Linux amd64 candidate supported' >&2; exit 2; }
dest="${1:-$HOME/.local/bin}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
asset=beads_1.3.4_linux_amd64.tar.gz
curl --fail --location --silent --show-error --connect-timeout 15 --max-time 180 "https://github.com/gastownhall/beads/releases/download/v1.3.4/$asset" -o "$tmp/$asset"
printf '%s  %s\n' 175c26904bde3ff9168d2282ff6b56f17b17f60c22fa5acb3dacc9fb3465303a "$tmp/$asset" | sha256sum -c -
# Extract only the expected executable; reject unexpected layouts.
entry="$(tar -tzf "$tmp/$asset" | grep -Ex '(\./)?bd')"
[[ -n "$entry" && "$entry" != *$'\n'* ]]
tar -xOzf "$tmp/$asset" "$entry" > "$tmp/bd"
chmod 755 "$tmp/bd"
"$tmp/bd" --version | grep -E '(^|[^0-9])1\.3\.4([^0-9]|$)'
mkdir -p "$dest"
if [[ -e "$dest/bd" ]]; then
  cmp -s "$dest/bd" "$tmp/bd" || { echo 'Existing bd differs; refusing overwrite' >&2; exit 3; }
else
  install -m 755 "$tmp/bd" "$dest/bd"
fi
echo "Installed verified candidate in $dest/bd"
