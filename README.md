# excalidash-agents

Draw with your coding agent on a self-hosted Excalidraw canvas, live in the same
drawing.

## Install

**1. Start the server** (needs Docker):

```bash
git clone https://github.com/melintobias/excalidash-agents.git && cd excalidash-agents && ./setup.sh
```

**2. Create your account** at <http://localhost:6767>. Choose **Enable
Authentication**, then get the setup code:

```bash
docker compose logs backend | grep "setup code"
```

**3. Connect your agent** (needs Python 3.10+). Create an API key under
**Settings**, then run:

```bash
./install-skill.sh
```

Now start a new Claude Code or Codex session and ask:

> Draw our login flow in ExcaliDash.

## Server on another machine

Give both scripts the address you open in the browser:

```bash
./setup.sh http://my-server:6767          # on the server
./install-skill.sh http://my-server:6767  # where your agent runs, in a clone of this repo
```

<details>
<summary><b>Reverse proxy</b></summary>

Set these in `.env` and run `./setup.sh` again. The proxy must allow WebSockets,
or changes won't appear live.

```bash
EXCALIDASH_URL=https://draw.example.com
TRUST_PROXY=1
```

</details>

<details>
<summary><b>Update, back up and stop</b></summary>

- **Update:** `git pull`, set `EXCALIDASH_TAG` in `.env`, then run `./setup.sh`.
  Tested with 0.8.0 only.
- **Back up:** the Docker volume `excalidash_data` and `.env`.
- **Stop:** `docker compose down`. Adding `-v` deletes all drawings.

</details>

<details>
<summary><b>Good to know</b></summary>

- If you change an element after the agent last read the drawing, the agent's edit
  to it is not saved. A change your browser hasn't saved yet can still be
  overwritten.
- When the agent moves a shape, it reconnects the arrows as straight lines.
- The API key gives access to all your drawings. Revoke it under **Settings** if
  it leaks.
- On Windows, run the scripts in Git Bash.
- For agents other than Claude Code and Codex, copy `skills/excalidash` to their
  skills folder after running `install-skill.sh`.

</details>

## License

[LGPL-3.0-only](LICENSE), copyright (C) 2026 melintobias. Unofficial: not
affiliated with [ExcaliDash](https://github.com/ZimengXiong/ExcaliDash) or
Excalidraw.
