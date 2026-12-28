#!/usr/bin/env bash
# Do everything on this computer: start ExcaliDash, create your account, and
# connect your agent. Safe to run again.
#
#   curl -fsSL https://raw.githubusercontent.com/melintobias/excalidash-agents/main/install.sh | bash
#
# Installs in ~/excalidash-agents, or in EXCALIDASH_DIR if that is set. Asks for
# an email and a password, unless EXCALIDASH_EMAIL and EXCALIDASH_PASSWORD are set.
set -euo pipefail

# A function, so that nothing runs if the download is cut off.
main() {
  local dir=${EXCALIDASH_DIR:-$HOME/excalidash-agents}
  local repo=${EXCALIDASH_REPO:-https://github.com/melintobias/excalidash-agents.git}
  local config=$HOME/.config/excalidash
  local port=${EXCALIDASH_PORT:-6767}
  local python url key email password

  command -v git >/dev/null || { echo "Install Git first." >&2; exit 1; }
  if ! { docker compose version && docker info; } >/dev/null 2>&1; then
    echo "Install Docker with Compose v2 and start it first." >&2
    exit 1
  fi

  if [ -d "$dir/.git" ]; then
    git -C "$dir" pull --ff-only
  else
    git clone --depth 1 "$repo" "$dir"
  fi
  cd "$dir"
  python=$(./find-python.sh)

  if [ -e .env ]; then
    port=$(sed -n 's/^EXCALIDASH_PORT=//p' .env)
  fi
  url=http://localhost:$port
  if [ -e "$config/url" ] && [ "$(cat "$config/url")" != "$url" ]; then
    echo "Your agent already uses the server at $(cat "$config/url")." >&2
    echo "To use a new one on this computer instead, delete $config first." >&2
    exit 1
  fi

  ./setup.sh </dev/null

  if "$python" create-account.py "$url" --needed; then
    if [ -n "${EXCALIDASH_EMAIL:-}" ] && [ -n "${EXCALIDASH_PASSWORD:-}" ]; then
      key=$("$python" create-account.py "$url")
    else
      echo
      echo "Create your ExcaliDash account. The password needs at least 12 characters,"
      echo "with upper and lower case letters, a number, and a symbol."
      while true; do
        read -rp "Email: " email </dev/tty
        read -rsp "Password: " password </dev/tty
        echo
        key=$(EXCALIDASH_EMAIL=$email EXCALIDASH_PASSWORD=$password \
          "$python" create-account.py "$url") && break
      done
    fi
    EXCALIDASH_KEY=$key ./install-skill.sh "$url"
  elif [ -n "${EXCALIDASH_KEY:-}" ]; then
    ./install-skill.sh "$url"
  elif [ -e "$config/key" ]; then
    EXCALIDASH_KEY=$(cat "$config/key") ./install-skill.sh "$url"
  else
    echo "Your account already exists. Create an API key under Settings at $url."
    ./install-skill.sh "$url" </dev/tty
  fi

  echo
  echo "Done. Open $url, start a new agent session, and ask it to draw something."
}

main "$@"
