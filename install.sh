#!/usr/bin/env bash
# Do everything on this computer: start ExcaliDash, create your account, and
# connect your agent. Safe to run again.
#
#   curl -fsSL https://raw.githubusercontent.com/melintobias/excalidash-agents/main/install.sh | bash
#
# Installs in ~/excalidash-agents, or in EXCALIDASH_DIR if that is set. Asks for
# an email and a password, unless EXCALIDASH_EMAIL and EXCALIDASH_PASSWORD are set.
set -euo pipefail

# Set email and password.
ask_account() {
  local again
  echo
  echo "Create your ExcaliDash account. The password needs at least 12 characters,"
  echo "with upper and lower case letters, a number, and a symbol."
  read -rp "Email: " email </dev/tty
  while true; do
    IFS= read -rsp "Password: " password </dev/tty
    echo
    IFS= read -rsp "Password again: " again </dev/tty
    echo
    [ "$password" != "$again" ] || break
    echo "The passwords don't match. Try again."
  done
}

# A function, so that nothing runs if the download is cut off.
main() {
  local dir=${EXCALIDASH_DIR:-$HOME/excalidash-agents}
  local repo=${EXCALIDASH_REPO:-https://github.com/melintobias/excalidash-agents.git}
  local config=$HOME/.config/excalidash
  local port=${EXCALIDASH_PORT:-6767}
  local python url key email password status=0

  command -v git >/dev/null || { echo "Install Git first." >&2; exit 1; }
  if ! docker compose version >/dev/null || ! docker info >/dev/null; then
    echo "Docker with Compose v2 must be installed, running, and usable without sudo." >&2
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

  "$python" create-account.py "$url" --check || status=$?
  if [ "$status" = 0 ]; then
    if [ -n "${EXCALIDASH_EMAIL:-}" ] && [ -n "${EXCALIDASH_PASSWORD:-}" ]; then
      email=$EXCALIDASH_EMAIL password=$EXCALIDASH_PASSWORD
    else
      ask_account
    fi
    # On stdin, because Git Bash rewrites variables that look like paths.
    until key=$(printf '%s\n' "$email" "$password" | "$python" create-account.py "$url"); do
      # 2 means that the email or password was not accepted.
      [ "${PIPESTATUS[0]}" = 2 ] && [ -z "${EXCALIDASH_PASSWORD:-}" ] || exit 1
      ask_account
    done
  elif [ "$status" != 3 ]; then
    echo "Could not check for an account at $url. See the error above." >&2
    exit 1
  elif [ -n "${EXCALIDASH_KEY:-}" ]; then
    key=$EXCALIDASH_KEY
  elif [ -e "$config/key" ]; then
    key=$(cat "$config/key")
  else
    echo "Your account already exists. Create an API key under Settings at $url."
    read -rsp "API key: " key </dev/tty
    echo
  fi
  EXCALIDASH_KEY=$key ./install-skill.sh "$url"

  echo
  echo "Done. Open $url, start a new agent session, and ask it to draw something."
}

main "$@"
