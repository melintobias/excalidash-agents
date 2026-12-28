# SPDX-License-Identifier: LGPL-3.0-only
"""List, read, create, and edit drawings in ExcaliDash. See SKILL.md."""

import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path.home() / ".config/excalidash"
LINE_HEIGHT = 1.25
MOVES_LABEL = {"label", "text", "fontSize", "x", "y", "width", "height", "from"}

# Open tabs don't render elements that lack these fields.
DEFAULTS = {
    "angle": 0,
    "strokeColor": "#1e1e1e",
    "backgroundColor": "transparent",
    "fillStyle": "solid",
    "strokeWidth": 2,
    "strokeStyle": "solid",
    "roughness": 1,
    "opacity": 100,
    "groupIds": [],
    "frameId": None,
    "roundness": None,
    "boundElements": None,
    "link": None,
    "locked": False,
    "isDeleted": False,
}
TYPE_DEFAULTS = {
    "rectangle": {"roundness": {"type": 3}},
    "arrow": {
        "startArrowhead": None,
        "endArrowhead": "arrow",
        "startBinding": None,
        "endBinding": None,
        "lastCommittedPoint": None,
        "elbowed": False,
    },
    "text": {
        "text": "",
        "fontSize": 20,
        "fontFamily": 5,
        "textAlign": "left",
        "verticalAlign": "top",
        "containerId": None,
        "lineHeight": LINE_HEIGHT,
        "autoResize": True,
    },
}


def setting(name):
    value = os.environ.get(f"EXCALIDASH_{name.upper()}")
    if not value:
        try:
            value = (CONFIG / name).read_text(encoding="utf-8")
        except FileNotFoundError:
            sys.exit(f"{CONFIG / name} is missing. Run install-skill.sh.")
    return value.strip().rstrip("/")


def call(method, path, body=None):
    request = urllib.request.Request(
        f"{setting('url')}/api{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {setting('key')}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def unbind(element, other_ids):
    bound = element.get("boundElements") or []
    if any(b["id"] in other_ids for b in bound):
        element["boundElements"] = [b for b in bound if b["id"] not in other_ids]


def bind(element, kind, other_id):
    bound = element.get("boundElements") or []
    if all(b["id"] != other_id for b in bound):
        element["boundElements"] = [*bound, {"id": other_id, "type": kind}]


def fit(text):
    """Size a text element. Too narrow a box cuts off letters, so guess wide."""
    lines = text["text"].split("\n")
    text["width"] = max(map(len, lines)) * text["fontSize"] * 0.8
    text["height"] = len(lines) * text["fontSize"] * LINE_HEIGHT


def place(text, shape):
    """Put a label inside its shape, following the label's alignment."""
    spare_x = shape["width"] - text["width"]
    spare_y = shape["height"] - text["height"]
    offsets = {"left": 5, "right": spare_x - 5, "top": 5, "bottom": spare_y - 5}
    text["x"] = shape["x"] + offsets.get(text["textAlign"], spare_x / 2)
    text["y"] = shape["y"] + offsets.get(text["verticalAlign"], spare_y / 2)


def edge(shape, toward):
    """The point where the line to another shape's center leaves this one."""
    x, y = shape["x"] + shape["width"] / 2, shape["y"] + shape["height"] / 2
    dx = toward["x"] + toward["width"] / 2 - x
    dy = toward["y"] + toward["height"] / 2 - y
    half_w, half_h = shape["width"] / 2 + 5, shape["height"] / 2 + 5
    if shape["type"] == "ellipse":
        reach = ((dx / half_w) ** 2 + (dy / half_h) ** 2) ** 0.5
    elif shape["type"] == "diamond":
        reach = abs(dx) / half_w + abs(dy) / half_h
    else:
        reach = max(abs(dx) / half_w, abs(dy) / half_h)
    reach = max(reach, 1)
    return x + dx / reach, y + dy / reach


def apply(elements, edit):
    """Return the elements with the edit applied."""
    scene = {e["id"]: dict(e) for e in elements}
    before = {i: json.dumps(e, sort_keys=True) for i, e in scene.items()}
    changes = [dict(change) for change in edit.get("upsert", [])]
    removed = set(edit.get("remove", []))

    for change in changes:
        old = scene.get(change["id"], {"isDeleted": True})
        if old.get("isDeleted"):
            if "type" not in change:
                sys.exit(f"{change['id']} doesn't exist or was deleted. Nothing saved.")
            kind = change["type"]
            scene[change["id"]] = {
                **DEFAULTS,
                **TYPE_DEFAULTS.get(kind, {}),
                "seed": random.randrange(1, 2**31),
                "version": old.get("version", 0),
            }
        fields = {k: v for k, v in change.items() if k not in ("label", "from", "to")}
        scene[change["id"]].update(fields)

    for change in changes:
        element = scene[change["id"]]
        if element["type"] == "text":
            if "text" in change:
                element["originalText"] = element["text"]
            if "text" in change or "fontSize" in change:
                fit(element)
                element.update(
                    {k: change[k] for k in ("width", "height") if k in change}
                )
            # Continue with the shape, to place its label again.
            element = scene.get(element.get("containerId"), element)
        if "from" in change or "to" in change:
            start, end = (scene.get(change.get(k), {}) for k in ("from", "to"))
            if any(
                e.get("isDeleted", True) or e["id"] in removed for e in (start, end)
            ):
                sys.exit(f"{element['id']} needs two existing shapes. Nothing saved.")
            for shape in scene.values():
                if shape not in (start, end):
                    unbind(shape, {element["id"]})
            x1, y1 = edge(start, end)
            x2, y2 = edge(end, start)
            element.update(x=x1, y=y1, width=abs(x2 - x1), height=abs(y2 - y1))
            element["points"] = [[0, 0], [x2 - x1, y2 - y1]]
            element["startBinding"] = {"elementId": start["id"], "focus": 0, "gap": 5}
            element["endBinding"] = {"elementId": end["id"], "focus": 0, "gap": 5}
            bind(start, "arrow", element["id"])
            bind(end, "arrow", element["id"])
        label_id = next(
            (
                b["id"]
                for b in element.get("boundElements") or []
                if b["type"] == "text" and b["id"] in scene
            ),
            None,
        )
        if "label" in change:
            label_id = label_id or f"{element['id']}-label"
            text = scene.setdefault(
                label_id,
                {
                    **DEFAULTS,
                    **TYPE_DEFAULTS["text"],
                    "id": label_id,
                    "type": "text",
                    "textAlign": "center",
                    "verticalAlign": "middle",
                    "containerId": element["id"],
                    "seed": random.randrange(1, 2**31),
                    "version": 0,
                },
            )
            if not text.get("isDeleted") and text.get("containerId") != element["id"]:
                sys.exit(f"{label_id} is already used by other text. Nothing saved.")
            text.update(text=change["label"], originalText=change["label"])
            text.update(containerId=element["id"], isDeleted=False)
            fit(text)
            bind(element, "text", label_id)
        if label_id and change.keys() & MOVES_LABEL:
            place(scene[label_id], element)

    for element in scene.values():
        if element["id"] in removed or element.get("containerId") in removed:
            element["isDeleted"] = True
        unbind(element, removed)

    for element in scene.values():
        if json.dumps(element, sort_keys=True) != before.get(element["id"]):
            # The higher version wins. Open tabs add 1 when they tidy up an
            # element, so a bigger step keeps them from undoing this change.
            element["version"] = (element.get("version") or 0) + 10
            element["versionNonce"] = random.randrange(1, 2**31)
            element["updated"] = int(time.time() * 1000)
    return list(scene.values())


def revision(element):
    if element and not element.get("isDeleted"):
        return element.get("version"), element.get("versionNonce")


def save(drawing_id, seen, edit):
    """Save the edit unless it changes an element that differs from the one seen."""
    seen = {e["id"]: e for e in seen}
    for _ in range(10):
        drawing = call("GET", f"/drawings/{drawing_id}")
        old = {e["id"]: e for e in drawing["elements"]}
        elements = apply(drawing["elements"], edit)
        for element in elements:
            current, known = old.get(element["id"]), seen.get(element["id"])
            if element != current and revision(current) != revision(known):
                sys.exit(f"{element['id']} changed since you read it. Nothing saved.")
        body = {"version": drawing["version"], "elements": elements}
        try:
            return call("PUT", f"/drawings/{drawing_id}", body)
        except urllib.error.HTTPError as error:
            if error.code != 409:
                raise
            time.sleep(0.3)  # Someone else saved first: redo it on their version.
    sys.exit("The drawing kept changing. Nothing was saved. Try again.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    match sys.argv[1:]:
        case ["list"]:
            for d in call("GET", "/drawings?limit=200")["drawings"]:
                print(d["id"], d["updatedAt"], d["name"])
        case ["read", drawing_id]:
            elements = call("GET", f"/drawings/{drawing_id}")["elements"]
            live = [e for e in elements if not e.get("isDeleted")]
            print(json.dumps(live, ensure_ascii=False, indent=1))
        case ["new", name]:
            edit = json.loads(sys.stdin.buffer.read())
            body = {"name": name, "elements": apply([], edit), "appState": {}}
            print(f"{setting('url')}/editor/{call('POST', '/drawings', body)['id']}")
        case ["edit", drawing_id, seen]:
            seen = json.loads(Path(seen).read_text(encoding="utf-8"))
            save(drawing_id, seen, json.loads(sys.stdin.buffer.read()))
            print(f"{setting('url')}/editor/{drawing_id}")
        case _:
            sys.exit(
                "Usage: draw.py list | read ID | new NAME < JSON | edit ID READ_FILE < JSON"
            )


if __name__ == "__main__":
    main()
