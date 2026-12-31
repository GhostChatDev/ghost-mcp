# Errors and logs in Next.js

Tried with Next.js 16.5.3 as a production build. The maker's own pages for your version lie in `node_modules/next/dist/docs`: look there first when a name is refused.
Put `scripts/logger.mjs` without its demo part into `lib/logger.mjs`.

What was seen when trying:
- `onRequestError` hears errors of pages, server actions and route handlers. `digest` is the only thing the person sees in production.
  It is made from the mistake, so the same mistake gives the same number to everybody. It finds the kind of mistake, not the one request.
- A route handler that throws answers 500 with an empty body and no digest. So catch inside route handlers and answer with words and a number of your own.
- Next.js also prints the error itself, unchanged, with everything in its message. So never put an email or a name into the message of an error.
- Without the line with `NEXT_RUNTIME` the build complains, because the file is also built for the edge.

`instrumentation.ts`, beside `app/`:
```ts
import type { Instrumentation } from "next";

export const onRequestError: Instrumentation.onRequestError = async (error, request, context) => {
  if (process.env.NEXT_RUNTIME !== "nodejs") return;
  const { createLogger, cleanPath } = await import("./lib/logger.mjs");
  createLogger({ base: { version: process.env.APP_VERSION ?? "local" } }).error("crash", {
    error, requestId: (error as { digest?: string }).digest,          // the number that error.tsx shows
    method: request.method, path: cleanPath(request.path), route: context.routePath,
  });
};
```

`app/error.tsx` (before 16.3 the second value is called `reset`):
```tsx
"use client";
export default function ErrorPage({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  return (
    <main>
      <h1>That did not work</h1>
      <p>This is our mistake, not yours. Please try again in a minute.</p>
      <button onClick={() => retry()}>Try again</button>
      {error.digest && <p>If you write to us, this number helps us to find it: <b>{error.digest}</b></p>}
    </main>
  );
}
```
`app/global-error.tsx` is the same with its own `<html>` and `<body>`: it stands in when the layout itself breaks.

`instrumentation-client.ts`, for what breaks in the browser:
```ts
let left = 5;                                                          // a loop must not send thousands
const tell = (e: unknown) => {
  if (left-- <= 0) return;
  const { name, message, stack } = e instanceof Error ? e : new Error(String(e));
  navigator.sendBeacon("/api/browser-errors", JSON.stringify({ name, message, stack: stack?.slice(0, 2000), page: location.pathname }));
};
addEventListener("error", (e) => tell(e.error ?? e.message));
addEventListener("unhandledrejection", (e) => tell(e.reason));
```

`app/api/browser-errors/route.ts`. Anybody can send here, so: small, limited, and not a reason for a loud alarm. Add a limit for each address.
```ts
import { cleanPath, createLogger } from "../../../lib/logger.mjs";
const log = createLogger({ base: { version: process.env.APP_VERSION ?? "local", from: "browser" } });

export async function POST(request: Request) {
  if (!(Number(request.headers.get("content-length") ?? NaN) <= 5000)) return new Response(null, { status: 413 });   // before anything is read
  const text = await request.text();
  if (text.length > 5000) return new Response(null, { status: 413 });
  let said: Record<string, unknown>;
  try { said = JSON.parse(text); } catch { return new Response(null, { status: 400 }); }
  log.error("browser crash", { error: Object.assign(new Error(String(said?.message)), { name: String(said?.name).slice(0, 60), stack: String(said?.stack) }), path: cleanPath(String(said?.page)).slice(0, 200) });
  return new Response(null, { status: 204 });
}
```

A route handler with words and a number:
```ts
export async function POST(request: Request) {
  const requestId = crypto.randomUUID();
  try {
    const me = await whoIs(request);                       // throws ForPerson(401, ...) when nobody is signed in
    return Response.json(await borrow(me, await request.json()));   // borrow checks the values, and that the row belongs to "me"
  } catch (error) {
    if (error instanceof ForPerson) return Response.json({ error: error.message, requestId }, { status: error.status });
    log.error("crash", { error, requestId, path: "/api/borrow" });
    return Response.json({ error: "This is our mistake, not yours. Please try again in a minute.", requestId }, { status: 500 });
  }
}
```
Do not catch around `redirect()` and `notFound()`: they work by throwing.

Not tried in a build: the check of `content-length`, `cleanPath`, and the line with `whoIs` were added afterwards.
