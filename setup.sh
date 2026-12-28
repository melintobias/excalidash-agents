#!/usr/bin/env bash
# Start ExcaliDash. The first run writes .env with new secrets.
# Usage: ./setup.sh [URL]    URL is the address you open in the browser.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

secret() { od -An -N32 -tx1 /dev/urandom | tr -d ' \n'; }

docker compose version >/dev/null

if [ -e .env ]; then
  [ $# = 0 ] || {
    echo ".env already exists. Change EXCALIDASH_URL there and run ./setup.sh." >&2
    exit 1
  }
else
  port=${EXCALIDASH_PORT:-6767}
  url=${1:-http://localhost:$port}
  (
    umask 077
    cat >.env <<EOF
EXCALIDASH_TAG=0.8.0
EXCALIDASH_PORT=$port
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

docker compose up -d --wait
echo
echo "ExcaliDash is running at $(sed -n 's/^EXCALIDASH_URL=//p' .env)"
