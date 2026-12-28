"""Test a fresh ./setup.sh deployment: create the admin, install the skill, draw.

Usage: python3 tests/smoke.py URL
"""

import http.cookiejar
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = sys.argv[1].rstrip("/")
browser = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)


def post(path, body):
    with browser.open(f"{URL}/api/csrf-token") as response:
        token = json.load(response)["token"]
    request = urllib.request.Request(
        f"{URL}/api{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-CSRF-Token": token},
    )
    with browser.open(request) as response:
        return json.load(response)


def draw(*args, edit=None):
    return subprocess.run(
        [sys.executable, home / ".claude/skills/excalidash/draw.py", *args],
        check=False,
        env=env,
        input=json.dumps(edit) if edit else None,
        capture_output=True,
        encoding="utf-8",
    )


post("/auth/onboarding-choice", {"enableAuth": True})
logs = subprocess.run(
    ["docker", "compose", "logs", "backend"],
    cwd=ROOT,
    capture_output=True,
    encoding="utf-8",
    check=True,
).stdout
code = re.findall(r"admin setup code .*?: (\S+) \(expires", logs)[-1]
post(
    "/auth/register",
    {
        "email": "admin@example.com",
        "name": "Admin",
        "password": f"Aa1!{secrets.token_urlsafe(16)}",
        "setupCode": code,
    },
)
key = post("/auth/api-keys", {"name": "agent"})["token"]

# Install into an empty home folder, and use only what was saved there.
temporary = tempfile.TemporaryDirectory()
home = Path(temporary.name)
(home / ".claude").mkdir()
env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
install = [shutil.which("bash"), "install-skill.sh", URL]
wrong = subprocess.run(
    install, cwd=ROOT, env={**env, "EXCALIDASH_KEY": "exd_wrong"}, check=False
)
assert wrong.returncode != 0 and not (home / ".config").exists()
subprocess.run(install, cwd=ROOT, env={**env, "EXCALIDASH_KEY": key}, check=True)

box = {"type": "rectangle", "y": 0, "width": 200, "height": 80}
result = draw(
    "new",
    "Smoke test",
    edit={
        "upsert": [
            {**box, "id": "a", "x": 0, "label": "Å"},
            {**box, "id": "b", "x": 400},
            {"id": "ab", "type": "arrow", "from": "a", "to": "b"},
        ]
    },
)
assert result.returncode == 0, result.stderr
drawing = result.stdout.strip().rsplit("/", 1)[1]

seen = home / "seen.json"
seen.write_text(draw("read", drawing).stdout, encoding="utf-8")
edit = {"upsert": [{"id": "a", "label": "Changed"}], "remove": ["b", "ab"]}
result = draw("edit", drawing, seen, edit=edit)
assert result.returncode == 0, result.stderr

# The same snapshot is now stale, so this must not save anything.
stale = draw("edit", drawing, seen, edit={"upsert": [{"id": "a", "label": "Lost"}]})
assert stale.returncode != 0 and "changed since you read it" in stale.stderr

elements = {e["id"]: e for e in json.loads(draw("read", drawing).stdout)}
assert set(elements) == {"a", "a-label"}, elements
assert elements["a-label"]["text"] == "Changed"
print("ok")
