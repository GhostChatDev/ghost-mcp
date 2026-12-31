# ghost-app-skills

Skills for making apps and websites with an AI agent: plan, database, server, accounts, payments, pages, motion, tests, launch.

- **Agents:** read `AGENTS.md` first. It says which skills to read for what, in which order.
- **People:** attach this repository to your chat as a reference repository, and write what you want to make.
- **All skills:** `skills/INDEX.md`

| Folder | What is in it |
|---|---|
| `skills/1-plan-and-start/` | from the idea to a tidy project |
| `skills/2-database/` | tables, fast queries, safe changes, who may see which row |
| `skills/3-server/` | routes, a server, uploads, jobs, webhooks, emails |
| `skills/4-users-money-safety/` | sign-in, teams, keys, payments |
| `skills/5-pages/` | landing page, forms, tables, speed |
| `skills/6-finish-and-run/` | tests, errors, going live, backups |
| `skills/7-phones-search-ai/` | installable and store apps, search, AI in apps |
| `skills/8-motion-video-quality/` | motion, videos with code, a quality bar, bugs in live apps |
| `skills/9-looks-tests-and-review/` | looks, hard cases, browser tests, reviews, safety (copied) |

## Checks

`python3 check.py` looks whether every skill, link and list fits. `python3 check.py index` writes the list anew.

## Where they come from

Folders 1 to 8 are our own. Folder 9 is copied, with small changes listed here:

| Skills | Source | Commit | Licence |
|---|---|---|---|
| `diagnosing-bugs`, `code-review` | https://github.com/GhostChatDev/Sqills (by Matt Pocock) | 688f28b | MIT (`LICENSE-engineering-skills`) |
| `break-ui`, `mobile-native` | https://github.com/GhostChatDev/sqillsfordesigners (by Emil Kowalski) | 82d613b | MIT (`LICENSE-design-skills`) |
| `webapp-testing`, `frontend-design` | https://github.com/GhostChatDev/sqillsbyantrophic (by Anthropic) | 719bc4d | Apache-2.0 (`LICENSE.txt` in each) |
| `security-best-practices` | https://github.com/GhostChatDev/skillsopenai (by OpenAI) | 49f948f | Apache-2.0 (`LICENSE.txt` in it) |

Changes: the greeting, the links to a website and the names of skills that are not here are taken out of `break-ui` and
`mobile-native`; `break-ui` goes on to the fixes when they were asked for; `code-review` reads issues with the session's own
tools and also works without sub-agents; the `agents/openai.yaml` files are left out. The others are unchanged.
They were read, not tried.

For Remotion, attach https://github.com/GhostChatDev/skillsremotion (the makers' own skills) next to this one.
