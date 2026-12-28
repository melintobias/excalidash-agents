#!/usr/bin/env bash
# Install the agent skill and save the server address and API key.
# Usage: ./install-skill.sh [URL]
# Asks for the key, unless EXCALIDASH_KEY is set.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

url=${1:-http://localhost:6767}
url=${url%/}
config="$HOME/.config/excalidash"

python=$(./find-python.sh)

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
for home in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "${CODEX_HOME:-$HOME/.codex}"; do
  if [ ! -d "$home" ]; then
    echo "not found $home"
    continue
  fi
  target="$home/skills/excalidash"
  if [ -L "$target" ]; then
    echo "skipped   $target (a symlink)"
    installed=1
    continue
  fi
  mkdir -p "$target"
  cp skills/excalidash/SKILL.md skills/excalidash/draw.py "$target/"
  echo "installed $target"
  installed=1
done
if [ "$installed" = 0 ]; then
  echo "Found neither Claude Code nor Codex. Install one and run this again, or copy" >&2
  echo "$PWD/skills/excalidash to your agent's skills folder." >&2
  exit 1
fi
