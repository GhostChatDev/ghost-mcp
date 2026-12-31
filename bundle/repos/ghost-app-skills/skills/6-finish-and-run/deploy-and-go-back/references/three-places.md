# Three places to run an app, and how to go back in each

| | Hosted service | Container | One small server |
|---|---|---|---|
| For | most apps, the first year | an app that needs its own programs, or several servers | full control, one fixed price |
| You look after | nothing below the app | the image | everything: updates, disk, backups |
| A new version | push to git | build an image, name it by the commit, run it | `release.mjs ship` |
| Going back | choose the older deployment | run the older image | `release.mjs back` |

## Hosted service (example Vercel; others have the same buttons under other names)

- Every pull request gets an address of its own. Give previews a database of their own, never the live one, and protect them with the host's sign-in.
- Settings are per surroundings: live, preview, your computer. A key for live is not in preview.
- Going back: in the project's list of deployments choose the last good one, or:
  ```bash
  vercel rollback <deployment address or id>       # and later forward again: vercel promote <deployment>
  ```
  (words read from the program's own help, version 69.10.0). It switches the code only. Database, settings and timers stay as they are.
  After going back look whether new pushes go live by themselves again: some hosts wait until you promote a version by hand.
- Functions there may live only seconds: long work belongs in a job.

## Container

```dockerfile
FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build --chown=node:node /app /app
ARG APP_VERSION=unknown
ENV APP_VERSION=$APP_VERSION
USER node
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s CMD ["node", "-e", "fetch('http://127.0.0.1:3000/health').then(r => process.exit(r.ok ? 0 : 1), () => process.exit(1))"]
CMD ["node", "server.mjs"]
```
- `.dockerignore`: `node_modules`, `.git`, `.env*`, `*.dump`. A key that was once copied into an image stays in it.
- `CMD ["node", ...]`, not `npm start`: npm does not always hand on the signal to stop.
- Name images by the commit, never only `latest`: `docker build --build-arg APP_VERSION=3f9c2a1 -t registry.example/shed:3f9c2a1 .`

`compose.yaml`, the version comes from outside:
```yaml
services:
  app:
    image: registry.example/shed:${APP_VERSION:?say which version}
    env_file: .env
    ports: ["127.0.0.1:3000:3000"]
    restart: unless-stopped
    stop_grace_period: 20s
```
New and back are the same command with another version; `--wait` ends with an error when the health check stays red:
```bash
APP_VERSION=3f9c2a1 docker compose run --rm app node migrate.mjs      # the database step first
APP_VERSION=3f9c2a1 docker compose up -d --wait
APP_VERSION=b71e0c4 docker compose up -d --wait                       # back
```

## One small server

Folders: `/srv/shed/releases/3f9c2a1`, `/srv/shed/current` (points to one of them), `/srv/shed/release.json`, `/etc/shed.env` (keys, readable by root only).

`release.json`. The database step has an address of its own, for a database role that may change tables. The app's role may not. That file belongs to the user who releases, and nobody else can read it (`chmod 600`):
```json
{ "health": "http://127.0.0.1:3000/health", "restart": ["sudo", "systemctl", "restart", "shed"],
  "migrate": ["node", "--env-file=/srv/shed/migrate.env", "migrate.mjs"], "seconds": 30, "keep": 5 }
```

`/etc/systemd/system/shed.service`:
```ini
[Unit]
Description=Borrow Shed
After=network-online.target
Wants=network-online.target

[Service]
User=shed
WorkingDirectory=/srv/shed/current
EnvironmentFile=/etc/shed.env
ExecStart=/usr/bin/node server.mjs
Restart=always
RestartSec=2
TimeoutStopSec=20
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```
`Caddyfile`: it fetches and renews the certificate by itself. The third line lets a request wait up to 10 seconds during a restart, so nobody sees an error:
```
shed.example {
	reverse_proxy 127.0.0.1:3000 {
		lb_try_duration 10s
	}
}
www.shed.example {
	redir https://shed.example{uri} permanent
}
```
- The app listens on 127.0.0.1 only. The firewall lets in 22, 80 and 443. Sign in with an SSH key, not with a password.
- Turn on the system's own safety updates. The user who releases may do one thing as root: `systemctl restart shed`.
- `release.mjs ship` copies a folder that is already built. Build in the tests' machine or on your computer, not on the small server: building can eat all its memory.

## Checks before every version

`.github/workflows/check.yml`. Turn on "require this check" for the main branch, or it is only a hint.
```yaml
name: check
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: only-for-tests
        ports: ["5432:5432"]
        options: --health-cmd "pg_isready" --health-interval 2s --health-retries 15
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: npm run lint
      - run: npx tsc --noEmit
      - run: npm test
        env:
          TEST_DATABASE_URL: postgres://postgres:only-for-tests@127.0.0.1:5432/postgres
          PGPASSWORD: only-for-tests
      - run: npm run build
```

Tried: the systemd file with `systemd-analyze verify` (255), `compose.yaml` with `docker compose config`, the health command by hand, the workflow only read as YAML,
`release.mjs` with a stand-in for systemd. Not tried: building the image, the Caddyfile, the workflow on GitHub, going back on a hosted service.
