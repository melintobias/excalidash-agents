#!/usr/bin/env bash
# Start ExcaliDash. The first run writes .env with new secrets.
# Usage: ./setup.sh [URL]    URL is the address you open in the browser.
# Without a URL, only this computer can reach the server.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

secret() { od -An -N32 -tx1 /dev/urandom | tr -d ' \n'; }

docker compose version >/dev/null
new=0

if [ -e .env ]; then
  [ $# = 0 ] || {
    echo ".env already exists. Change EXCALIDASH_URL there and run ./setup.sh." >&2
    exit 1
  }
  port=$(sed -n 's/^EXCALIDASH_PORT=//p' .env)
  [ "${EXCALIDASH_PORT:-$port}" = "$port" ] || {
    echo "To change the port, edit EXCALIDASH_PORT and EXCALIDASH_URL in $PWD/.env." >&2
    exit 1
  }
else
  # New secrets would break the API keys of a server that is already installed.
  project=${COMPOSE_PROJECT_NAME:-excalidash}
  if docker volume inspect "${project}_data" >/dev/null 2>&1; then
    echo "ExcaliDash is already installed from another folder. Use that one, or copy" >&2
    echo "its .env file to $PWD." >&2
    echo "To delete it and all its drawings instead, run:" >&2
    echo "  (cd / && docker compose -p $project down -v)" >&2
    exit 1
  fi
  new=1
  port=${EXCALIDASH_PORT:-6767}
  url=${1:-http://localhost:$port}
  bind=127.0.0.1
  [ $# = 0 ] || bind=0.0.0.0
  (
    umask 077
    cat >.env <<EOF
EXCALIDASH_TAG=0.8.0
EXCALIDASH_PORT=$port
# 127.0.0.1 accepts connections from this computer only, 0.0.0.0 from others too.
EXCALIDASH_BIND=$bind
# The address in the browser. Separate several with commas.
EXCALIDASH_URL=${url%/}
# Behind one reverse proxy, set this to 1.
TRUST_PROXY=false
# Keep these. Changing API_KEY_HASH_PEPPER invalidates every API key.
JWT_SECRET=$(secret)
CSRF_SECRET=$(secret)
API_KEY_HASH_PEPPER=$(secret)
EOF
  )
fi

if ! docker compose up -d --wait; then
  docker compose logs --no-color >setup.log 2>&1 || true
  if [ "$new" = 1 ]; then
    # There is nothing to keep yet, so leave a clean start for the next try.
    docker compose --progress quiet down -v
    rm .env
  fi
  echo "ExcaliDash did not start. See the error above, and the log in $PWD/setup.log." >&2
  exit 1
fi
echo
echo "ExcaliDash is running at $(sed -n 's/^EXCALIDASH_URL=//p' .env)"
