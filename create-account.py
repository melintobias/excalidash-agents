# SPDX-License-Identifier: LGPL-3.0-only
"""Create the first ExcaliDash account and print an API key for it.

Usage: python3 create-account.py URL [--needed]
Reads EXCALIDASH_EMAIL and EXCALIDASH_PASSWORD. Run it on the server, since the
setup code is in the container's log. With --needed it only checks: exit code 0
means that there is no account yet.
"""

import http.cookiejar
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

URL = sys.argv[1].rstrip("/")
browser = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)


def get(path):
    with browser.open(f"{URL}/api{path}", timeout=30) as response:
        return json.load(response)


def post(path, body):
    request = urllib.request.Request(
        f"{URL}/api{path}",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "X-CSRF-Token": get("/csrf-token")["token"],
        },
    )
    try:
        with browser.open(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(json.load(error).get("message", str(error)))


def setup_code():
    logs = subprocess.run(
        ["docker", "compose", "logs", "backend"],
        cwd=Path(__file__).resolve().parent,
        capture_output=True,
        encoding="utf-8",
        check=True,
    ).stdout
    return re.findall(r"admin setup code .*?: (\S+) \(expires", logs)[-1]


status = get("/auth/status")
needed = status["authOnboardingRequired"] or status["bootstrapRequired"]
if "--needed" in sys.argv:
    sys.exit(not needed)
if not needed:
    sys.exit("There is already an account.")

if status["authOnboardingRequired"]:
    post("/auth/onboarding-choice", {"enableAuth": True})
post(
    "/auth/register",
    {
        "name": "Admin",
        "email": os.environ["EXCALIDASH_EMAIL"],
        "password": os.environ["EXCALIDASH_PASSWORD"],
        "setupCode": setup_code(),
    },
)
print(post("/auth/api-keys", {"name": "agent"})["token"])
