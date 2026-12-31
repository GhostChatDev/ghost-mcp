// Reads the settings and keys of an app once, at the start, and stops with clear words if one is missing or in the wrong place.
//   node env.mjs demo OUT_FOLDER       tries good and bad settings, writes .env.example; 1 if a check fails
//   In an app (server only):  import { loadEnv } from "./env.mjs";  export const env = loadEnv(RULES);
// It never prints a value, only names.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

// Your list. shape: what it must look like. live: what it must look like in production. secret: true for keys. optional: may be missing.
export const RULES = {
  APP_URL:               { shape: /^https?:\/\/[^/]+$/, live: /^https:/, about: "Address of the app, no / at the end" },
  DATABASE_URL:          { shape: /^postgres(?:ql)?:\/\//, live: /^(?!.*@(?:localhost|127\.0\.0\.1|\[::1\])[:/])/, secret: true, about: "From your database service, page Connect" },
  SESSION_SECRET:        { shape: /^.{32,}$/, secret: true, about: "Make one: openssl rand -base64 32" },
  STRIPE_SECRET_KEY:     { shape: /^[sr]k_(?:test|live)_/, live: /^[sr]k_live_/, secret: true, about: "Stripe, Developers, API keys. A restricted key is best" },
  STRIPE_WEBHOOK_SECRET: { shape: /^whsec_/, secret: true, about: "Stripe, Webhooks, your endpoint" },
  MAIL_FROM:             { shape: /@/, optional: true, about: "Sender of the mails" },
};
const OPEN = /^(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC|NUXT_PUBLIC|PUBLIC)_/;

export function loadEnv(rules = RULES, from = process.env, live = from.NODE_ENV === "production") {
  const bad = [], out = {};
  for (const [name, r] of Object.entries(rules)) {
    const v = from[name]?.trim();
    if (r.secret && OPEN.test(name)) bad.push(`${name}: a secret must not have a name that is sent to the browser`);
    if (!v) { if (!r.optional) bad.push(`${name}: is missing. ${r.about}`); continue; }
    if (!r.shape.test(v)) bad.push(`${name}: does not look right. ${r.about}`);
    else if (live && r.live && !r.live.test(v)) bad.push(`${name}: is one for trying out, but this is production`);
    else if (!live && r.secret && /_live_/.test(v)) bad.push(`${name}: is the LIVE one, but this is not production. Use the test one here`);
    out[name] = v;
  }
  // The same secret under an open name is out in the page already
  const secrets = new Set(Object.entries(rules).filter(([, r]) => r.secret).map(([n]) => out[n]).filter(Boolean));
  for (const [name, v] of Object.entries(from)) if (OPEN.test(name) && secrets.has(v?.trim())) bad.push(`${name}: holds a secret and is sent to the browser. Remove it and change that key`);
  if (bad.length) throw new Error(`Settings are not right:\n- ${bad.join("\n- ")}`);
  // console.log(env) or JSON.stringify(env) shows names only
  const show = () => Object.fromEntries(Object.keys(out).map((n) => [n, rules[n].secret ? "(hidden)" : out[n]]));
  Object.defineProperties(out, { toJSON: { value: show }, [Symbol.for("nodejs.util.inspect.custom")]: { value: show } });
  return Object.freeze(out);
}
export const example = (rules = RULES) => Object.entries(rules).map(([n, r]) => `# ${r.about}${r.optional ? " (may stay empty)" : ""}\n${n}=\n`).join("");

if (process.argv[1]?.endsWith("env.mjs")) {
  const [what, dir] = process.argv.slice(2); if (what !== "demo" || !dir) { console.error("node env.mjs demo OUT_FOLDER"); process.exit(1); }
  const { inspect } = await import("node:util"), wrong = []; mkdirSync(dir, { recursive: true });
  const good = { APP_URL: "http://localhost:3000", DATABASE_URL: "postgres://app@localhost/app", SESSION_SECRET: "k".repeat(40), STRIPE_SECRET_KEY: "sk_" + "test_abc123", STRIPE_WEBHOOK_SECRET: "whsec_" + "abc" };
  const words = (env) => { try { loadEnv(RULES, env); return ""; } catch (e) { return e.message; } };
  const check = (name, ok) => { console.log(`${ok ? "ok " : "BAD"} ${name}`); if (!ok) wrong.push(name); };
  check("good settings pass", words(good) === "");
  check("all that is missing is named at once", ["APP_URL", "DATABASE_URL", "SESSION_SECRET"].every((n) => words({}).includes(n)));
  check("a test key is refused in production", words({ ...good, NODE_ENV: "production" }).includes("STRIPE_SECRET_KEY"));
  check("a live key is refused on your own machine", words({ ...good, STRIPE_SECRET_KEY: "sk_" + "live_abc" }).includes("LIVE"));
  check("a secret under an open name is seen", words({ ...good, NEXT_PUBLIC_KEY: good.STRIPE_SECRET_KEY }).includes("NEXT_PUBLIC_KEY"));
  const env = loadEnv(RULES, good), printed = JSON.stringify(env) + inspect(env) + inspect({ env }) + words({ ...good, SESSION_SECRET: "tooshort1" });
  check("no value in print, JSON or error", ![good.SESSION_SECRET, good.STRIPE_SECRET_KEY, good.DATABASE_URL, "tooshort1"].some((v) => printed.includes(v)) && env.SESSION_SECRET === good.SESSION_SECRET);
  writeFileSync(join(dir, ".env.example"), example()); check(".env.example has every name and no value", Object.keys(RULES).every((n) => example().includes(`\n${n}=\n`)));
  process.exit(wrong.length ? 1 : 0);
}
