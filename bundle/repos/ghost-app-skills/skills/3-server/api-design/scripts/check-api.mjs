// Reads the description of an API (OpenAPI 3, as JSON) and names what will hurt later. Node 22, no packages.
//   node scripts/check-api.mjs openapi.json       one line for each finding, exits with 1 if there is one
//   node scripts/check-api.mjs demo OUT           writes a good and a bad description into OUT and checks that it can tell them apart
// A YAML file first becomes JSON: npx @redocly/cli bundle openapi.yaml -o openapi.json
import fs from "node:fs";
import path from "node:path";

const VERBS = /^(get|list|fetch|create|add|new|update|edit|save|delete|remove)([A-Z_-]|$)/;
const SECRET = /^(token|access_token|password|secret|api_?key|session)$/i;
const TRUST = /^(user_?id|owner_?id|is_?admin|role|price|amount_paid|created_at)$/i; // the server knows these, the client must not say them
const METHODS = ["get", "post", "put", "patch", "delete"];

function checkApi(doc) {
  const found = [], ids = new Set();
  const real = (x, deep = 0) => (x?.$ref && deep < 20 ? real(x.$ref.replace(/^#\//, "").split("/").reduce((o, k) => o?.[k.replace(/~1/g, "/").replace(/~0/g, "~")], doc), deep + 1) : x ?? {});
  const versioned = (p) => /^\/v\d+(\/|$)/.test(p) || (doc.servers ?? []).some((s) => /\/v\d+\/?$/.test(s.url ?? ""));
  if (!Object.keys(doc.paths ?? {}).length) return [{ at: "file", say: "no paths: is this an OpenAPI 3 description?" }];
  for (const [route, item] of Object.entries(doc.paths)) {
    const parts = route.split("/").filter(Boolean), last = parts.at(-1) ?? "";
    const say = (at, text) => found.push({ at, say: text });
    if (!versioned(route)) say(route, "no version: begin the address with /v1");
    for (const p of parts) {
      if (p.startsWith("{")) continue;
      if (VERBS.test(p)) say(route, `"${p}" is a verb: the method already says it, name the thing instead`);
      if (/[A-Z_]/.test(p)) say(route, `"${p}": use small letters and - in addresses`);
    }
    for (const m of METHODS) {
      const op = item[m]; if (!op) continue;
      const at = `${m.toUpperCase()} ${route}`, codes = Object.keys(op.responses ?? {}), has = (c) => codes.includes(c) || codes.includes("default") || codes.includes(`${c[0]}XX`);
      const params = [...(item.parameters ?? []), ...(op.parameters ?? [])].map((p) => real(p)), names = params.map((p) => String(p.name).toLowerCase());
      const open = (op.security ?? doc.security ?? []).length === 0;
      if (!op.operationId) say(at, "no operationId: made clients need a name"); else if (ids.has(op.operationId)) say(at, `operationId "${op.operationId}" is used twice`); else ids.add(op.operationId);
      for (const p of params) if (p.in === "query" && SECRET.test(p.name)) say(at, `"${p.name}" in the address ends up in logs and histories: use the Authorization header`);
      if (open && !op["x-public"]) say(at, "nobody has to sign in: add security, or x-public: true if that is meant");
      if (!open && !has("401")) say(at, "does not say 401 (not signed in)");
      if (route.includes("{") && !has("404")) say(at, "does not say 404 (not there, or not yours)");
      if (!has("429")) say(at, "does not say 429 (too many requests)");
      const good = codes.find((c) => /^2/.test(c)), body = real(op.responses?.[good]), schema = real(body.content?.["application/json"]?.schema);
      if (m === "get") {
        if (op.requestBody) say(at, "a GET has no body");
        const list = schema.type === "array" || Object.values(schema.properties ?? {}).some((p) => real(p).type === "array" && /^(data|items|results)$/.test(Object.entries(schema.properties).find(([, v]) => v === p)?.[0]));
        if (schema.type === "array") say(at, "answers a bare list: put it into { data, next } so that you can add to it later");
        if (list && !names.includes("limit")) say(at, "a list without limit: it grows until it is slow");
        if (list && !names.some((n) => /^(after|cursor|page_token|starting_after|page|offset)$/.test(n))) say(at, "a list without a way to the next page");
        if (names.some((n) => n === "offset" || n === "page")) say(at, "pages by number skip and repeat rows when something new comes in: use a cursor (after)");
      }
      if (m === "post" && !last.startsWith("{")) {
        if (!names.includes("idempotency-key") && !op["x-idempotent"]) say(at, "no Idempotency-Key header: a second click or a retry does it twice (x-idempotent: true if twice gives the same anyway)");
        if (good === "200" && !/\{[^}]+\}\/[^/]+$/.test(route)) say(at, "something new is answered with 201 (or 202 if it is done later), not 200");
      }
      if (["post", "put", "patch"].includes(m) && op.requestBody) {
        if (!has("400") && !has("422")) say(at, "does not say 400 or 422 (input is wrong)");
        const input = real(real(op.requestBody).content?.["application/json"]?.schema);
        if (input.type === "object" && input.additionalProperties !== false) say(at, "takes unknown fields in silence: additionalProperties: false");
        for (const [name, p] of Object.entries(input.properties ?? {})) {
          const s = real(p);
          if (TRUST.test(name)) say(at, `the client sends "${name}": the server must find that out itself`);
          if (s.type === "string" && !s.maxLength && !s.enum && !s.format && !s.pattern) say(at, `"${name}" has no maxLength`);
          if (s.type === "array" && !s.maxItems) say(at, `"${name}" has no maxItems`);
        }
      }
      for (const c of codes.filter((c) => /^[45]|default/.test(c))) {
        const kinds = Object.keys(real(op.responses[c]).content ?? {});
        if (!kinds.includes("application/problem+json")) { say(at, `${c} has another error shape: one shape everywhere, application/problem+json`); break; }
      }
    }
  }
  return found;
}

function examples() {
  const problem = { description: "problem", content: { "application/problem+json": { schema: { $ref: "#/components/schemas/Problem" } } } };
  const errors = (...codes) => Object.fromEntries(codes.map((c) => [c, { $ref: "#/components/responses/Problem" }]));
  const json = (schema, description = "ok") => ({ description, content: { "application/json": { schema } } });
  const loanIn = { type: "object", additionalProperties: false, required: ["tool_id", "days"], properties: { tool_id: { type: "string", maxLength: 60 }, days: { type: "integer", minimum: 1, maximum: 14 } } };
  const key = { name: "Idempotency-Key", in: "header", required: true, schema: { type: "string", maxLength: 200 } }, id = { name: "id", in: "path", required: true, schema: { type: "string" } };
  const good = {
    openapi: "3.1.0", info: { title: "Tool shed", version: "1.0.0" }, servers: [{ url: "https://api.example.com" }], security: [{ session: [] }],
    components: { securitySchemes: { session: { type: "http", scheme: "bearer" } }, responses: { Problem: problem }, schemas: {
      Problem: { type: "object", required: ["type", "title", "status", "code", "request_id"], properties: { type: { type: "string" }, title: { type: "string" }, status: { type: "integer" }, code: { type: "string" }, request_id: { type: "string" }, errors: { type: "array", items: { type: "object" } } } },
      Tool: { type: "object", properties: { id: { type: "string" }, name: { type: "string" } } }, Loan: { type: "object", properties: { id: { type: "string" }, status: { type: "string", enum: ["out", "back"] } } } } },
    paths: {
      "/v1/tools": { get: { operationId: "listTools", parameters: [{ name: "limit", in: "query", schema: { type: "integer", minimum: 1, maximum: 100, default: 10 } }, { name: "after", in: "query", schema: { type: "string", maxLength: 300 } }], responses: { 200: json({ type: "object", properties: { data: { type: "array", items: { $ref: "#/components/schemas/Tool" } }, next: { type: ["string", "null"] } } }), ...errors("400", "401", "429") } } },
      "/v1/loans": { post: { operationId: "createLoan", parameters: [key], requestBody: { required: true, ...json(loanIn) }, responses: { 201: json({ $ref: "#/components/schemas/Loan" }, "made"), ...errors("400", "401", "404", "409", "422", "429") } } },
      "/v1/loans/{id}": { get: { operationId: "getLoan", parameters: [id], responses: { 200: json({ $ref: "#/components/schemas/Loan" }), ...errors("401", "404", "429") } } },
      "/v1/loans/{id}/return": { post: { operationId: "returnLoan", "x-idempotent": true, parameters: [id], responses: { 200: json({ $ref: "#/components/schemas/Loan" }), ...errors("401", "404", "429") } } },
    },
  };
  const bad = {
    openapi: "3.1.0", info: { title: "Hurried", version: "1" },
    paths: {
      "/getAllTools": { get: { parameters: [{ name: "token", in: "query", schema: { type: "string" } }], responses: { 200: json({ type: "array", items: { type: "object" } }) } } },
      "/loans/create": { post: { operationId: "make", requestBody: json({ type: "object", properties: { user_id: { type: "string" }, price: { type: "number" }, note: { type: "string" } } }), responses: { 200: json({ type: "object" }), 500: json({ type: "string" }) } } },
    },
  };
  return { good, bad };
}
const [what, folder] = process.argv.slice(2);
if (what === "demo" && folder) {
  fs.mkdirSync(folder, { recursive: true });
  const files = examples(), n = {};
  for (const [name, doc] of Object.entries(files)) {
    const file = path.join(folder, `${name}.json`); fs.writeFileSync(file, JSON.stringify(doc, null, 2) + "\n");
    const found = checkApi(JSON.parse(fs.readFileSync(file, "utf8"))); n[name] = found.length;
    console.log(`${file}: ${found.length} findings`); for (const f of found) console.log(`  ${f.at}: ${f.say}`);
  }
  const said = checkApi(files.bad).map((f) => f.say).join("\n");
  const ok = n.good === 0 && ["is a verb", "no version", "bare list", "without limit", "ends up in logs", "Idempotency-Key", "201", "user_id", "price", "maxLength", "error shape", "nobody has to sign in"].every((w) => said.includes(w));
  console.log(ok ? "OK: the good one is clean, the bad one is caught" : "WRONG: the checker missed something"); process.exitCode = ok ? 0 : 1;
} else if (what) {
  let doc;
  try { doc = JSON.parse(fs.readFileSync(what, "utf8")); } catch (e) { console.error(e.code === "ENOENT" ? `There is no file ${what}` : `${what} cannot be read as JSON: ${e.message}. Is it YAML? See the third line of this script.`); process.exit(2); }
  const found = checkApi(doc ?? {}); for (const f of found) console.log(`${f.at}: ${f.say}`);
  console.log(found.length ? `${found.length} findings` : "OK: nothing found"); process.exitCode = found.length ? 1 : 0;
} else { console.error("node check-api.mjs FILE.json | demo OUT"); process.exitCode = 2; }
