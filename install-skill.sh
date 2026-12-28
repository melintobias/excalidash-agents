#!/usr/bin/env bash
# Install the agent skill and save the server address and API key.
# Usage: ./install-skill.sh [URL]
# Asks for the key, unless EXCALIDASH_KEY is set.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

url=${1:-http://localhost:6767}
url=${url%/}
config="$HOME/.config/excalidash"

python=
for candidate in python3 python; do
  # On Windows, python3 can be a stub that only opens the Store.
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    python=$candidate
    break
  fi
done
[ -n "$python" ] || { echo "Python 3.10 or later is needed." >&2; exit 1; }

key=${EXCALIDASH_KEY:-}
if [ -z "$key" ]; then
  read -rsp "API key from ExcaliDash (Settings > API Keys): " key
  echo
fi

# Check the address and key before saving anything.
if ! error=$(EXCALIDASH_URL=$url EXCALIDASH_KEY=$key \
  "$python" skills/excalidash/draw.py list 2>&1 >/dev/null); then
  echo "Could not list drawings at $url. Check the address and the key." >&2
  echo "${error##*$'\n'}" >&2
  exit 1
fi

mkdir -p "$config"
(umask 077 && printf '%s\n' "$key" >"$config/key")
printf '%s\n' "$url" >"$config/url"

installed=0
for home in "$HOME/.claude" "$HOME/.codex"; do
  [ -d "$home" ] || continue
  target="$home/skills/excalidash"
  if [ -L "$target" ]; then
    echo "skipped   $target (a symlink)"
    continue
  fi
  mkdir -p "$target"
  cp skills/excalidash/SKILL.md skills/excalidash/draw.py "$target/"
  echo "installed $target"
  installed=1
done
[ "$installed" = 1 ] || echo "Copy skills/excalidash to your agent's skills folder."
