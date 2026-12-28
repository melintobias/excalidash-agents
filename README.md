# excalidash-agents

```bash
curl -fsSL https://raw.githubusercontent.com/melintobias/excalidash-agents/main/install.sh | bash
```

Draw with your coding agent on a self-hosted Excalidraw canvas, live in the same
drawing.

The [installation script](install.sh) starts ExcaliDash on your computer, creates
your ExcaliDash account with an email and password you choose, and connects Claude
Code, Codex, and Antigravity to it. The server listens on `localhost` only.

Then start a new agent session and ask:

> Draw the flow I've been working on lately in ExcaliDash.

## Or step by step

**1. Start the server** (needs Docker):

```bash
git clone https://github.com/melintobias/excalidash-agents.git && cd excalidash-agents && ./setup.sh
```

**2. Create your account** at <http://localhost:6767>. Choose **Enable
Authentication**, then register with the setup code from the log. It is valid for
15 minutes:

```bash
docker compose logs backend | grep "setup code"
```

**3. Connect your agent** (needs Python 3.10+). Create an API key under
**Settings**, then run:

```bash
./install-skill.sh
```

## Server on another machine

Follow the steps, and give both scripts the address you open in the browser:

```bash
./setup.sh http://my-server:6767          # on the server
./install-skill.sh http://my-server:6767  # where your agent runs, in a clone of this repo
```

This opens the server to your network over plain HTTP. If the internet can reach it,
use HTTPS through a reverse proxy.

<details>
<summary><b>Reverse proxy</b></summary>

Set these in `.env` and run `./setup.sh` again. The proxy must allow WebSockets,
or changes won't appear live. If it runs on another machine or in a container, also
set `EXCALIDASH_BIND=0.0.0.0`.

```bash
EXCALIDASH_URL=https://draw.example.com
TRUST_PROXY=1
```

</details>

<details>
<summary><b>Update, back up, and stop</b></summary>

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
- If port 6767 is taken, choose another:

  ```bash
  curl -fsSL https://raw.githubusercontent.com/melintobias/excalidash-agents/main/install.sh | EXCALIDASH_PORT=7000 bash
  ```

- The one-line install puts its files in `~/excalidash-agents`.
- For agents other than Claude Code, Codex, and Antigravity, copy
  `skills/excalidash` to their skills folder after running `install-skill.sh`.

</details>

## License

[LGPL-3.0-only](LICENSE), © 2026 Tobias Melin. Unofficial: not affiliated with
[ExcaliDash](https://github.com/ZimengXiong/ExcaliDash) or
[Excalidraw](https://github.com/excalidraw/excalidraw).
