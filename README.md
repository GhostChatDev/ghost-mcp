# ghost-mcp

One MCP server for the Ghost repositories: 268 skills, 14 browser game starters, sound, music, pictures, video, 3D models
with Blender, and checks. For coding apps (MCP), terminals (command) and web apps (read-only address).

## Install

Needs Node 22 and Git. Once:

```bash
git clone https://github.com/GhostChatDev/ghost-mcp ~/ghost-mcp
cd ~/ghost-mcp && npm ci --omit=dev
```

Then add it to your app, with the folder of the project it may write into:

```bash
node ~/ghost-mcp/src/cli.mjs install cursor --project /full/path/my-project          # shows the change
node ~/ghost-mcp/src/cli.mjs install cursor --project /full/path/my-project --write  # makes it
```

Apps: `claude-code`, `claude-desktop`, `cursor`, `vscode`, `codex`, `gemini`, `opencode`, `windsurf`, or `all`.
`remove` takes it out again, `status` says where it is. Other entries are kept and the old file is saved as `.bak`.
Restart the app. Claude Code and Gemini CLI then ask you to trust the folder or approve the server.

Extras, only when you need them:

| For | Run once |
|---|---|
| `check_project` (plays a game in a browser) | `cd ~/ghost-mcp && npx playwright install chromium` |
| `make_3d_asset` (Python 3.13, about 1 GB) | `node ~/ghost-mcp/src/cli.mjs setup-blender` |
| `make_video` | install ffmpeg |

## Tools

| Tool | What it does |
|---|---|
| `find_skill`, `list_skills`, `get_skill`, `list_skill_files` | find and read skills |
| `list_tools`, `add_tool`, `add_feel_tricks` | copy a skill's scripts into the project |
| `start_project`, `start_spec` | a game from a starter, project briefs, a spec |
| `check_project`, `package_game` | play and check a starter game, zip it |
| `make_sound`, `make_music`, `check_loudness` | sound from code |
| `make_picture`, `make_video` | SVG pictures, short MP4s |
| `make_3d_asset`, `check_3d_asset` | a level or an imported model as `.glb`; check any `.glb` |
| `job_status` | the result of a long job |

Without MCP: `node ~/ghost-mcp/src/cli.mjs tools`, then `node ~/ghost-mcp/src/cli.mjs find_skill '{"task":"my website is slow"}' --project .`

## Web address (read-only)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/GhostChatDev/ghost-mcp)

The button uses `render.yaml`. Afterwards, copy `GHOST_TOKEN` from the service's Environment page. The address to give a web
app is the service's address plus `/mcp`, with that token.

`node src/cli.mjs web` serves the five read tools at `http://127.0.0.1:8787/mcp`. For other computers it needs a password:
`GHOST_TOKEN=<16 characters or more> node src/cli.mjs web --host 0.0.0.0`, behind HTTPS from your host. It cannot write
or run anything. Anyone with the password can read every bundled skill.

## Safety

- Writes only inside `--project`; links that lead outside are refused; no file is overwritten.
- Runs only the scripts in `bundle/`. `make_3d_asset` takes data (a level plan or a model file), never code.
- `check_project` plays the game in a headless browser, with the bot from your project's `tests/bots/`.

## Changing things

Edit skills in their own repositories, then `node scripts/sync.mjs --from <folder with the checkouts>` and `npm test`.
`node scripts/exam.mjs` says how often the right skill is found; `match/` holds how people ask.

### Automatic sync

`.github/workflows/sync.yml` runs every day (and from the Actions tab). When a source's `main` has moved, it syncs, checks
for keys, runs the tests and opens a pull request. Merging it also updates the Render server. It needs, once:

1. A fine-grained token with **read-only Contents** access to the eight repositories in `sources.lock.json`, saved as the
   Actions secret `SYNC_TOKEN`.
2. Settings, Actions, General: **Allow GitHub Actions to create and approve pull requests**.

This repository is public, so a pull request shows the new content to everyone, merged or not.

## How sure the matching is

Measured with the exam: game requests 561 of 652; requests written by someone who never saw the phrasings, 75 of 99.
When the first answer is wrong, `list_skills` with a word or an area finds it.
