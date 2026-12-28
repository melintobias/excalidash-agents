---
name: excalidash
description: Draw with the user in ExcaliDash, a self-hosted Excalidraw. Use when the user mentions Excalidraw, ExcaliDash, or a drawing there, or wants a diagram made, read, or changed on the shared canvas.
---

# ExcaliDash

Use `draw.py` beside this file. It needs only Python 3.10 or later (`python` on
Windows). Run it from Bash. Saves appear at once in the user's open tab, and you
can both draw at the same time.

```bash
python3 draw.py list
python3 draw.py read <id> > seen.json    # elements as JSON
python3 draw.py new "Name" < edit.json
python3 draw.py edit <id> seen.json < edit.json
```

A drawing's id is the last part of its link, `/editor/<id>`.

`edit.json` holds only what changes:

```json
{
  "upsert": [
    {"id": "app", "type": "rectangle", "x": 0, "y": 0, "width": 200, "height": 80, "backgroundColor": "#a5d8ff", "label": "App"},
    {"id": "db", "type": "ellipse", "x": 400, "y": 0, "width": 200, "height": 80, "label": "Database"},
    {"id": "app-db", "type": "arrow", "from": "app", "to": "db"}
  ],
  "remove": ["old-id"]
}
```

- To change an element, send its `id` and the changed fields.
- `label` centers text in a shape. `from` and `to` connect an arrow to shapes.
  Arrows don't follow when you move a shape: send them again with `from` and
  `to`. This makes a hand-routed arrow straight.
- Labels don't wrap. At the default size, allow 16 px of shape width per
  character or break lines with `\n`.
- When you remove a shape, remove its arrows too.
- Run `read` before each edit and look at the new `seen.json` before you write
  `edit.json`. The user may have changed the drawing. Leave those changes alone
  unless asked to edit them.
- `edit` saves nothing if an element it would change differs from `seen.json`.
  Read the drawing again and rework the edit around the change.
- Give the user the drawing's link when you are done.
- Don't call the API directly for edits. Elements with missing fields are saved
  but stay invisible in open tabs, and a save without `version` overwrites the
  user's changes. The script handles both.

The address and the API key are in `~/.config/excalidash/url` and `key`.
`EXCALIDASH_URL` and `EXCALIDASH_KEY` override them. If the key is missing, ask
the user to run `install-skill.sh`. Never print it.
