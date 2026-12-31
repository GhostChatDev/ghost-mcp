# ghost-game-skills

Skills for making games with an AI agent: art, motion, sprites, Blender, Python, Godot, design, sound and release.

- **Agents:** read `AGENTS.md` first. It says which skills to read for what, in which order.
- **People:** attach this repository to your chat as a reference repository, and write what you want to make.
- **All skills:** `skills/INDEX.md`

## Put them into your AI app: paste one line

You need Git, Node 22 and a GitHub sign-in that may open this private repository.

Mac and Linux, in the Terminal:

```bash
D=~/.ghost-skills/ghost-game-skills; command -v node >/dev/null || echo "MISSING: Node 22, get it from nodejs.org"; [ -f "$D/install.mjs" ] || { [ ! -e "$D" ] || mv "$D" "$D-broken-$(date +%s)"; GIT_TERMINAL_PROMPT=0 git -c credential.helper='!gh auth git-credential' clone -q --sparse --depth 1 https://github.com/GhostChatDev/ghost-game-skills "$D"; }; if [ -f "$D/install.mjs" ]; then node "$D/install.mjs"; else echo "NOT DONE. GitHub did not give out the skills. You need Git (git-scm.com) and a GitHub sign-in that may open GhostChatDev/ghost-game-skills. Easiest: install cli.github.com, type: gh auth login, then paste the line again."; fi
```

Windows, in PowerShell:

```powershell
$D="$HOME/.ghost-skills/ghost-game-skills"; if(!(Get-Command node -ErrorAction SilentlyContinue)){"MISSING: Node 22, get it from nodejs.org"}; if(!(Test-Path "$D/install.mjs")){if(Test-Path $D){Move-Item $D "$D-broken-$(Get-Random)"}; $env:GIT_TERMINAL_PROMPT="0"; git -c credential.helper='!gh auth git-credential' clone -q --sparse --depth 1 https://github.com/GhostChatDev/ghost-game-skills "$D"; Remove-Item Env:GIT_TERMINAL_PROMPT}; if(Test-Path "$D/install.mjs"){node "$D/install.mjs"}else{"NOT DONE. GitHub did not give out the skills. You need Git (git-scm.com) and a GitHub sign-in that may open GhostChatDev/ghost-game-skills. Easiest: install cli.github.com, type: gh auth login, then paste the line again."}
```

It finds Claude Code, Cursor, VS Code (Copilot), Codex, Gemini CLI, OpenCode and Windsurf by itself. Then close the app and open it again.

- **New version:** paste the same line again.
- **Take out:** `node ~/.ghost-skills/ghost-game-skills/install.mjs remove` (`status` instead of `remove` says what is where)
- **What it puts in:** one skill, `ghost-game-skills`, that opens all the others. 159 single skills would crowd the app: Claude Code
  then shortens what each one says about itself. You want them singly anyway? The same command with `--every`.
- **Only one skill, or another app:** Vercel's installer reads this repository too, with the same sign-in:
  `npx skills add GhostChatDev/ghost-game-skills --skill feel-tricks`. A few links from one skill to another do not work there.

It never asks for a key or password, and writes only its own files: your own skills stay as they are.
The tools for your Godot game (`MCP.md`) are a separate install.

| Folder | What is in it |
|---|---|
| `skills/0-start-here/` | the guide that picks a skill for any engine |
| `skills/1-art-and-sprites/` | **our own:** models, sprites, tiles, one look, asset packs, free asset search |
| `skills/2-motion-and-scenes/` | **our own:** attacks, running, cloth, sparks, and all of it in Godot |
| `skills/3-ideas-places-and-release/` | **our own:** ideas, plans, fights, real places as 3D, sound, phones, trailers |
| `skills/4-godot/` | Godot, 16 skills |
| `skills/5-design-and-feel/` | craft for any engine: feel, camera, levels, art, sound, AI |
| `skills/6-genres/` | whole kinds of games: platformer, roguelike, RPG, puzzle and more |
| `skills/7-plan-test-publish/` | plan, build in rounds, test, Steam and itch |
| `skills/8-browser-games/` | Phaser, PixiJS, three.js, and **our own 29** for web games: `OUR-BROWSER-SKILLS.md` |
| `skills/9-other-engines/` | Unity, Unreal, Roblox, Bevy, Go, and Blender's own scripts |

## Pin a version

Every version of the download files also stands in a folder that never changes, named after the sha256 of its `site/files.json`:
`https://ghostchatdev.github.io/ghost-game-skills/v/<sha256>/`, with that `site/files.json` and every file it lists at the same paths.
All of them, newest last: [v/index.json](https://ghostchatdev.github.io/ghost-game-skills/v/index.json). To install exactly one:

```bash
node install.mjs cursor --game /FULL/PATH/my-game --write --pin <sha256>
```

(`install.mjs` as in `MCP.md`.) Whoever fetches by themselves: check that the sha256 of `site/files.json` is the folder's name, then each file against that list.

**For whoever merges:** commit, `python3 scripts/pin-version.py`, commit `v/`. It also pins versions of main that were forgotten. A version is public once it is merged.
`python3 scripts/pin-version.py --check` (part of `check.py`) fails when a pinned file was changed or a folder is gone. One version takes about 14 MB and the website carries 1 GB,
so there is room for about 60; the check stops at 900 MB. Nothing is ever deleted to make room: ask the owner.

## Checks

`python3 check.py` looks whether every skill, link and list fits. `python3 check.py index` writes the list anew.
After adding a skill or a GIF, `python3 scripts/build-site.py` updates the web page (`index.html`). `node mcp/test.mjs` tests the MCP server (`MCP.md`), `node scripts/install-skills-test.mjs` the one line above.
`python3 scripts/code-in-skills-test.py` gives every printed piece of code to the real engine or library, `python3 scripts/commands-in-skills-test.py` runs the printed commands (both say at the top what they need),
`node mcp/wishes-test.mjs` asks for all skills in 652 wishes of people. A new skill needs a line in `skills/ASKS.md`: how people ask for it.

## Where they come from

Folders 1 to 3 are our own, and so are the 29 named in `skills/8-browser-games/OUR-BROWSER-SKILLS.md` (they were in ghost-skills until
26 December 2026; their sources are in `docs/`). The two in `skills/9-other-engines/blender/` are from
https://github.com/GhostChatDev/blender-skills (`LICENSE-blender-skills`). Folders 0 and 4 to 9, but for the three named below, are copied from
https://github.com/GhostChatDev/awesome-gamedev-agent-skills at commit 70affc7 (by Abhishek Barali and contributors, Apache-2.0:
`LICENSE-awesome-gamedev`, `NOTICE-awesome-gamedev`). Changed: sorted into numbered folders, links and paths fitted to that, the
`agents/openai.yaml` files, its website, tests and evaluation files left out.

`menus-with-taste` and `web-pages-with-taste` in folder 5 are our own; what they learned from is named in them.

Three more are copied, each with its `LICENSE` in its folder; its `SKILL.md` says what was left out or changed:
`skills/5-design-and-feel/world-taste/` from https://github.com/StarKnightt/world-taste (MIT),
`skills/5-design-and-feel/dream-loop/` from https://github.com/achimala/dream-loop (MIT) and
`skills/7-plan-test-publish/roblox-thumbnails/` from https://github.com/Intelfy-Co/virality-skills (MIT).
`free-game-assets` is our own and searches, without copying, https://github.com/ellisonleao/magictools (MIT) and
https://github.com/devanshutak25/3d-resources (CC0).
