# excalidash-agents

Draw together with your coding agent on a self-hosted
[Excalidraw](https://excalidraw.com) canvas. The agent's changes appear live in
your open tab.

This repo has two parts:

- a Docker Compose setup for [ExcaliDash](https://github.com/ZimengXiong/ExcaliDash),
  pinned to version 0.8.0
- a skill that lets agents such as Claude Code and Codex read and edit your
  drawings

This is an unofficial project, not affiliated with ExcaliDash or Excalidraw.

## 1. Start the server

You need Docker with Compose v2.

```bash
git clone https://github.com/melintobias/excalidash-agents.git
cd excalidash-agents
./setup.sh
```

This starts ExcaliDash at `http://localhost:6767`. If you'll open it at another
address, pass that instead: `./setup.sh http://my-server:6767`.

Then create your account:

1. Open the address and choose **Enable Authentication**.
2. Get the one-time setup code, which is valid for 15 minutes:

   ```bash
   docker compose logs backend | grep "setup code"
   ```

3. Register with that code. You are now the administrator.

## 2. Connect your agent

You need Bash (Git Bash on Windows) and Python 3.10 or later.

1. In ExcaliDash, open **Settings** and create an API key that can read and write
   drawings.
2. Clone this repo on the computer where your agent runs, then run this with your
   server's address:

   ```bash
   ./install-skill.sh http://my-server:6767
   ```

The script asks for the key, checks that it works and saves it in
`~/.config/excalidash/`. It installs the skill for Claude Code and Codex if it
finds them. For other agents, copy `skills/excalidash` to their skills folder.

Start a new agent session and ask for something like:

> Draw our login flow in ExcaliDash.

## Good to know

- **Editing together:** if you change an element after the agent last read the
  drawing, the agent's edit to that element is not saved. It has to read the
  drawing again. A change your browser hasn't saved yet can still be overwritten.
- **Arrows:** when the agent moves a shape, it reconnects the arrows as straight
  lines.
- **The API key** gives access to all your drawings. Revoke it under **Settings**
  if it leaks.

## Reverse proxy

Set these in `.env`, then run `./setup.sh` again:

```bash
EXCALIDASH_URL=https://draw.example.com
TRUST_PROXY=1
```

The proxy must allow WebSockets, or changes won't appear live. Use HTTPS if the
server can be reached from the internet.

## Update and back up

- **Update:** `git pull`, set `EXCALIDASH_TAG` in `.env`, then run `./setup.sh`.
  The skill is tested with 0.8.0 only.
- **Back up:** the drawings are in the Docker volume `excalidash_data`. Keep a
  copy of `.env` too.
- **Stop:** `docker compose down`. Adding `-v` also deletes all drawings.

## License

Copyright (C) 2026 melintobias. Licensed under
[LGPL-3.0-only](LICENSE), which builds on the [GPL-3.0](COPYING). ExcaliDash is a
separate project with its own license. Its images are downloaded from Docker Hub.
