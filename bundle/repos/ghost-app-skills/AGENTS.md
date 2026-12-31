# Making apps and websites: read this page, then only the skills your step needs

Find the line that fits, read those skills in that order when you get to that step, and nothing else.

| Making | Skills, in this order |
|---|---|
| **Any new app** | `app-idea-to-plan`, `choose-the-stack`, `project-setup`, `screens-and-flows`, then the rows below as needed |
| **A website or landing page** | `landing-page-that-sells`, `frontend-design`, `motion-kit`, `mobile-native`, `search-and-sharing`, `fast-pages`, `quality-ten-of-ten` |
| **Something with accounts** | `sign-in-and-sessions`, `roles-and-teams`, `secrets-and-keys` |
| **A database** | `database-design`, `queries-and-indexes`, `database-migrations`; with Supabase: `row-rules-and-supabase` |
| **A server or an API** | `api-design`, `server-with-node`, `jobs-webhooks-and-emails`, `file-uploads-and-storage` |
| **Money** | `payments-with-stripe`, `secrets-and-keys`, `tests-that-matter` |
| Forms, tables, numbers | `forms-that-work`, `dashboards-and-tables`, `break-ui` |
| **A phone app** | `installable-app-and-offline`, `mobile-native`, `app-for-android-and-iphone` |
| AI inside an app | `ai-features-in-apps`, `secrets-and-keys` |
| Motion | `motion-kit`; with a library `motion-ui` or `animejs-motion` |
| Videos made with code | `remotion-videos` |
| **A bug** | `debug-live-apps` when real people are hit, else `diagnosing-bugs`; then `tests-that-matter` |
| **Before it goes live** | `webapp-testing`, `security-best-practices`, `quality-ten-of-ten`, `code-review`, `backups-and-restore`, `deploy-and-go-back`, `errors-and-logs` |

Games: the repository `ghost-game-skills`. Pictures, videos, music, files: the repository `ghost-skills`.

## Rules

1. The project's own rules (AGENTS.md, DESIGN.md) and what the person asked for come before anything here.
2. Look at what is there first. Keep its languages, versions and ways; change the stack only when asked.
3. Ask before anything that costs money, deletes data, sends something to people or goes live. Never ask for a key in the chat, never print one.
4. Say in one short line which skills you use, and at the end what was tried and what not.

## Changing this repository

Every skill has the header `name` (its folder) and `description` (what it does and "Use when ..."). After a change:
`python3 check.py index`, then `python3 check.py`.
