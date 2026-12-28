"""Run install.sh from this checkout in an empty home folder, then draw.

Usage: python3 tests/smoke.py    (tests the committed files)
Clean up with: docker compose -p excalidash down -v
"""

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASH = shutil.which("bash")
temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
home = Path(temporary.name)
(home / ".claude").mkdir()
env = {**os.environ, "HOME": home.as_posix(), "USERPROFILE": str(home)}


def install(**extra):
    """Run install.sh the way curl | bash does."""
    return subprocess.run(
        [BASH],
        input=(ROOT / "install.sh").read_bytes(),
        env={**env, "EXCALIDASH_REPO": ROOT.as_uri(), **extra},
        check=False,
    ).returncode


def draw(*args, edit=None):
    return subprocess.run(
        [sys.executable, home / ".claude/skills/excalidash/draw.py", *args],
        check=False,
        env=env,
        input=json.dumps(edit) if edit else None,
        capture_output=True,
        encoding="utf-8",
    )


account = {"EXCALIDASH_EMAIL": "admin@example.com"}
assert install(**account, EXCALIDASH_PASSWORD="weak") != 0
assert not (home / ".config").exists()
password = f"Aa1!{secrets.token_urlsafe(16)}"
assert install(**account, EXCALIDASH_PASSWORD=password) == 0

# A second run finds the account and uses the saved key.
key = (home / ".config/excalidash/key").read_text().strip()
assert install(EXCALIDASH_KEY="exd_wrong") != 0
assert install() == 0
assert (home / ".config/excalidash/key").read_text().strip() == key

# It must not disconnect an agent that uses another server.
(home / ".config/excalidash/url").write_text("http://other:6767\n")
assert install() != 0
assert (home / ".config/excalidash/url").read_text() == "http://other:6767\n"
(home / ".config/excalidash/url").write_text("http://localhost:6767\n")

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
