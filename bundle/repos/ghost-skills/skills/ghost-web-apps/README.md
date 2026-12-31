# App and website skills

For websites, web apps and phone apps. Load only the ones that match the task.

| Group | Skill | Use it when | Status |
|---|---|---|---|
| Looks | `frontend-design/` | building a new page or giving one a look of its own | ready |
| Looks | `break-ui/` | a screen looks right with short names and few items: try long names, zero, one and thousands | ready |
| Phones | `mobile-native/` | a web app feels like a website on a phone: sticky hover, zooming inputs, wrong height | ready |
| Bugs | `diagnosing-bugs/` | something is broken, slow or fails only sometimes | ready |
| Proof | `webapp-testing/` | trying a local web app in a real browser, before saying that it works | ready |
| Proof | `code-review/` | reviewing a branch or a pull request: the project's rules, and what was asked for | ready |
| Safety | `security-best-practices/` | sign-in, payments, uploads or private data, or a security check (Python, JavaScript or TypeScript, Go) | ready |

A new app, in this order: `frontend-design`, build, `mobile-native`, `break-ui`, `webapp-testing`, `security-best-practices`, `code-review`.

The project's own rules (AGENTS.md, DESIGN.md) and what the person asked for come before anything in these skills.

## Where they come from

Copied at the owner's request. Licences are kept in this folder and in the skills' own folders.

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

The folder is called `ghost-web-apps` on purpose: Ghost Code shows an agent the first 24 skills by name, and the Godot ones must stay among them.
