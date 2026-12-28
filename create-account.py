# SPDX-License-Identifier: LGPL-3.0-only
"""Create the first ExcaliDash account and print an API key for it.

Usage: python3 create-account.py URL [--check]
Reads the email and the password from stdin, one per line. Run it on the server,
since the setup code is in the container's log. With --check it creates nothing.

Exit codes: 2 if the email or password was not accepted, 3 if there already is an
account, and 1 for other errors.
"""

import http.cookiejar
import json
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
        print(json.load(error).get("message", error), file=sys.stderr)
        sys.exit(2 if error.code == 400 else 1)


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
if not (status["authOnboardingRequired"] or status["bootstrapRequired"]):
    sys.exit(3)
if "--check" in sys.argv:
    sys.exit()

email, password = sys.stdin.buffer.read().decode().splitlines()
if status["authOnboardingRequired"]:
    post("/auth/onboarding-choice", {"enableAuth": True})
post(
    "/auth/register",
    {
        "name": "Admin",
        "email": email,
        "password": password,
        "setupCode": setup_code(),
    },
)
print(post("/auth/api-keys", {"name": "agent"})["token"])
