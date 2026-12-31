---
name: project-setup
description: "Starts a new app or website project that stays tidy: folders, types, one command to run it, one command to check it, a settings example without secrets, a readme, a first test and a first save. A script makes a tiny working one. Use when someone says \"start a new project\", \"set up the folder\", \"it only runs on my computer\", \"I put a key in the code\", or when a project has no tests and no readme."
---
# Project setup

At the end there is a folder that runs with one command, says with one other command whether it is healthy, and that a stranger or a
new chat can take over from the readme alone.

## Do it

1. **Look first.** Is there a project already? Then do not make a second one inside it. Read its `package.json`, readme and rules, and
   add only what is missing from the list in step 4.
2. **Node.** `node --version` must say 22.18 or newer: from there on Node runs TypeScript files as they are. For a new project take the
   newest version marked LTS on nodejs.org.
3. **Make it.** Without a framework (server, small tool, bot):

```bash
node scripts/new-project.mjs /path/to/projects my-app     # a new folder, nothing is overwritten
cd /path/to/projects/my-app
npm install && cp .env.example .env && npm run check && npm run dev
node scripts/new-project.mjs demo /tmp/setup              # in this skill: makes one, plants 3 faults, the check must find them
```

   With Next.js: `npx create-next-app@latest my-app --ts --biome --app --src-dir --tailwind --use-npm --yes`, then five things to do by hand:
   - It hides every `.env*` file, the example too. Add the line `!.env.example` at the end of `.gitignore` and write the example.
   - Copy `scripts/check.mjs` from a project made by our script, and set `"check": "node scripts/check.mjs && next build"`.
   - In `tsconfig.json` set `"allowImportingTsExtensions": true`, so that Node's own test program and Next.js read the same files.
   - A first test in `test/`. Tidy all once: `npx biome check --write .`
   - Its `AGENTS.md` sends you to the guides in `node_modules/next/dist/docs/`. Read the one for what you build, names change between versions.
4. **What must be there**, in every language:

| File | Rule |
|---|---|
| `src/` | one file, one job. Split at about 300 lines, or when you need "and" to say what it does |
| rules of the app | plain functions without server and page (`free-days.ts`), so a test needs nothing else |
| `src/config.ts` | the only place that reads settings. Stops at the start and names what is missing, never its value |
| `.env.example` | every name, harmless values, no key. The real `.env` stays on the computer |
| `.gitignore` | `node_modules`, `.env`, builds, logs. Written before the first save, not after |
| `test/` | one test that would hurt if it broke, not "1 + 1 is 2" |
| `scripts/check.mjs` | keys in files, settings in the example, types, tidiness, tests. One red makes all red |
| `README.md` | what it is in one line, how to run, how to check, where things are. Under 40 lines |
| `AGENTS.md` | five rules for an AI agent, the first: the check is green before "done" |

5. **Let the check fail once.** A check nobody saw red may be asleep. Change a `!==` to `===`, run it, see red, change it back.
6. **First save.** Look at the list before you save it. No `.env`, no `node_modules`:

```bash
git init -b main && git add . && git status --short
git commit -m "Start: runs, checks itself, shows free days"
```

   A key that was saved once is known, also after you delete it. Make a new key at the service and switch the old one off.
7. **The same check on every push.** For GitHub, `.github/workflows/check.yml`. Both actions were at version 7 in December 2026, look up the newest first:

```yaml
name: check
on: [push, pull_request]
permissions: { contents: read }
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npm run check
```

### The heart of it, `src/config.ts`

```ts
export type Config = { port: number; shopName: string };

export function readConfig(env: NodeJS.ProcessEnv): Config {
  const missing = ["PORT", "SHOP_NAME"].filter((name) => !env[name]);
  if (missing.length) throw new Error("Missing in .env: " + missing.join(", ") + ". See .env.example");
  return { port: Number(env.PORT), shopName: String(env.SHOP_NAME) };
}
```

Everything else takes `Config` as a value. So a test gives its own, and no file deep inside asks for a key nobody knows about.
In Next.js, a name that begins with `NEXT_PUBLIC_` is built into the page and everybody can read it. Never a key.

### What the check says

```
ok   no keys in the files
ok   every setting is in .env.example
RED  types
src/free-days.ts(11,21): error TS2322: Type 'number' is not assignable to type 'string[]'.
ok   tidy
ok   tests
1 red
```

`node scripts/check.mjs --without-packages` runs without installed packages. It leaves out types and tidiness and says so, that is not "all green".

## Good and bad

| What people notice | Why | How to mend it |
|---|---|---|
| "It runs on my computer" | a setting or a step only you know | fresh copy, only the readme, write down every stumble |
| One strange request ends the server | `new URL(req.url, ...)` throws on the address `//`, outside of any `try` | split at `?`, or put it into the `try` that answers errors |
| It starts, and breaks an hour later | a missing setting is found when it is needed | read all settings at the start |
| A strange bill from a service | a key was in the code or in the page | new key, old one off, the key search in the check |
| Every save changes 40 files | everybody's editor formats differently | one tool formats for all, `npm run tidy` |
| Checks are skipped | they take too long or shout for nothing | under a minute, a warning is an error or it is gone |
| Installing fails with `ERESOLVE` | versions that do not fit | never `--force`. On 26 December 2026 `typescript-eslint` 8.77 refused TypeScript 7.1, Biome had no such trouble |
| Folders `utils`, `helpers`, `misc` | nobody knew where to put it | name files after what they do |

## Look

1. Copy the project without `node_modules` and `.env` into an empty folder. Follow the readme word by word. The page is there after four commands.
2. `npm run check` green. Plant four faults, one after the other: a wrong rule, a wrong type, a made-up key, a setting missing in the example.
   Four times red, and the line says where.
3. Start it without `.env`: it stops and names the missing settings.
4. Open the page at 390 and at 1280 pixels. A first page may be plain, but must be readable, with the `viewport` line, so that a phone does not shrink it.

Score out of 10, two points each: runs from the readme alone; one check for all; the check was seen red; no key anywhere; a stranger finds a
file by its name. A 10: a new chat makes a correct small change without asking where things are. Mend the weakest first, then look again.

## Works well with

`choose-the-stack` before it, `secrets-and-keys` for real keys, `server-with-node` to grow the server, `tests-that-matter` for the next tests,
`errors-and-logs`, `deploy-and-go-back` for the first time online, `code-review` before a merge.

Tried here with Node 22.24: the script; its project with TypeScript 7.1.2 and Biome 2.6.12, all green, and red for planted type, tidiness, test,
key and setting faults; the five Next.js additions on Next.js 16.5.3 with a build after them; the page at 390 and 1280 pixels.
Not tried: the git commands, the GitHub workflow on GitHub itself, Windows.
