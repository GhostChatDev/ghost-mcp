# Ghost Game Skills MCP

A small program on your own computer. Your AI app talks to it to read the game skills and to put them into your Godot game. No account, no server, nothing uploaded.

You need Node 22 or newer and Python 3. There is nothing to install.

## One command from an empty computer

Pick `claude-desktop`, `claude-code`, `cursor` or `vscode`, and put your game folder's full path after `--game`. This downloads the skills and helper from the public website into `~/.ghost-game-skills`, checks every file's SHA-256 checksum, and connects the app. You only need Node 22, Python 3 and curl (Mac and Linux include curl).

```bash
curl -fsSL https://ghostchatdev.github.io/ghost-game-skills/mcp/install.mjs -o /tmp/ggs-install.mjs && node /tmp/ggs-install.mjs cursor --game /FULL/PATH/my-game --write
```

To stay on one version for ever, add `--pin <sha256>`: the versions are in https://ghostchatdev.github.io/ghost-game-skills/v/index.json. Without it you get the newest.

To use a different install folder, pass `--dir /YOUR/FOLDER` after `install.mjs`. It must be new, empty or an earlier install. An update only replaces files the installer wrote itself: your own files stay, and if you edited an installed file it stops and names it.

## One command if you already have the files

```bash
node /FULL/PATH/ghost-game-skills/mcp/setup.mjs cursor --game /FULL/PATH/my-game --write
```

Without `--write` it only shows the change. It keeps your other servers and saves the old file as `.bak`. Restart the app after.

## Or add it by hand

Ready files to copy are in `mcp/configs/`. Use full paths. `--game` is your game folder, the only place it writes.

Claude Code:

```bash
claude mcp add ghost-game-skills -- node /FULL/PATH/ghost-game-skills/mcp/server.mjs --game /FULL/PATH/my-game
```

Claude Desktop, Cursor (in their MCP config file):

```json
{
  "mcpServers": {
    "ghost-game-skills": {
      "command": "node",
      "args": ["/FULL/PATH/ghost-game-skills/mcp/server.mjs", "--game", "/FULL/PATH/my-game"]
    }
  }
}
```

VS Code (`.vscode/mcp.json`): the same entry under `"servers"` instead of `"mcpServers"`, with `"type": "stdio"`.

On Windows, if `python3` is not found, set the environment variable `PYTHON` to `python`.

## Tools

| Tool | What it does |
|---|---|
| `list_skill_files` | Lists the files of one skill |
| `check_game` | Says what your game folder has and what is missing |
| `recommend_skills` | Say what you want in plain words, get the one skill to read now, at most two more, and why; it knows the engine of your game folder and says when nothing fits (the words are in `skills/WISHES.md` and `skills/ASKS.md`) |
| `list_tools` | Lists the skills that come with scripts |
| `add_tool` | Copies one skill's scripts (and its Godot checks) into `tools/` in your game |
| `list_skills` | Lists the skills, can filter by words |
| `get_skill` | Reads one skill, or a file it names, also one of another skill |
| `add_feel_tricks` | Copies the trick code and its test into `feel/` in your game |
| `start_project` | Adds `GAME.md` and `BOARD.md`, never overwrites them |

Making the game with Remi Studio and Nerin Director too? Make the game with Remi Studio first. The three tools that write (`start_project`, `add_tool`, `add_feel_tricks`) never make the game's Godot folder. If the folder is not there, or a `director/` folder is in it or beside it and there is no `project.godot` yet, they change nothing and say so. Pointed at the folder that holds `director/` and `godot/`, they use the game in `godot/`. When `director/GAME.md` is there, it is the only plan: `start_project` writes nothing and the Director gives the step.

## In a terminal

The same nine tools, for a coding agent that has a terminal and no MCP (Ghost Code). Run it from your game folder:

```bash
node /FULL/PATH/ghost-game-skills/studio.mjs                     # the tools, one line each
node /FULL/PATH/ghost-game-skills/studio.mjs help get_skill      # its inputs, with an example to paste
node /FULL/PATH/ghost-game-skills/studio.mjs get_skill '{"name": "feel-tricks"}'
```

The input can also come from a file: `TOOL @args.json`. The game is the one you are in (the nearest folder upward with `project.godot`, or `godot/` beside `director/`), or say `--game FOLDER`. It ends with 0 when it worked and 1 with what went wrong. A long answer is cut and the rest is in a file it names.

Test it: `node mcp/test.mjs`, `node mcp/studio-test.mjs`, `node mcp/files-test.mjs` and `node mcp/wishes-test.mjs`

It works with apps that run a program on your computer. It is not a web address, so apps that only connect to a web address can't use it.
