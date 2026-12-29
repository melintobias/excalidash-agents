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
install_to() {
  local target="$1/skills/excalidash"
  if [ -L "$target" ]; then
    echo "skipped   $target (a symlink)"
    installed=1
    return
  fi
  mkdir -p "$target"
  cp skills/excalidash/SKILL.md skills/excalidash/draw.py "$target/"
  echo "installed $target"
  installed=1
}

for home in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "${CODEX_HOME:-$HOME/.codex}"; do
  if [ -d "$home" ]; then
    install_to "$home"
  else
    echo "not found $home"
  fi
done

if [ -d "$HOME/.gemini/antigravity" ] || [ -d "$HOME/.gemini/antigravity-cli" ] || [ -d "$HOME/.gemini/antigravity-ide" ]; then
  install_to "$HOME/.gemini/config"
else
  echo "not found $HOME/.gemini/antigravity"
fi

if [ "$installed" = 0 ]; then
  echo "Found none of Claude Code, Codex, or Antigravity. Install one and run this" >&2
  echo "again, or copy $PWD/skills/excalidash to your agent's skills folder." >&2
  exit 1
fi
