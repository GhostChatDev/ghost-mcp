// Finds what a project carries but does not need: packages nobody imports, two packages for one job. Plain Node 22, no packages.
//   node extras.mjs demo OUT_FOLDER     makes a small project with 3 planted extras and checks that they are found
//   node extras.mjs PROJECT_FOLDER      reads package.json and the code, changes nothing; exit 1 when it found something
import { globSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const JOBS = {
  "dates": ["moment", "dayjs", "date-fns", "luxon"],
  "checking input": ["zod", "yup", "joi", "valibot", "ajv", "arktype"],
  "state in the browser": ["redux", "@reduxjs/toolkit", "zustand", "jotai", "mobx", "recoil", "xstate"],
  "loading data in the browser": ["@tanstack/react-query", "swr", "@apollo/client"],
  "requests": ["axios", "got", "node-fetch", "ky", "superagent", "undici"],
  "database": ["prisma", "@prisma/client", "drizzle-orm", "typeorm", "sequelize", "knex", "kysely", "mongoose"],
  "forms": ["react-hook-form", "formik", "@tanstack/react-form", "final-form"],
  "server": ["express", "fastify", "hono", "koa", "@hapi/hapi"],
  "sign-in": ["next-auth", "better-auth", "passport", "lucia", "@clerk/nextjs", "@auth0/nextjs-auth0"],
  "styles": ["tailwindcss", "styled-components", "@emotion/react", "sass", "@vanilla-extract/css"],
  "tests": ["vitest", "jest", "mocha", "ava"],
  "tidiness": ["eslint", "@biomejs/biome", "oxlint"],
};
const ONE_THING = new Set(["prisma", "@prisma/client"]); // two names, one tool
const NODE_HAS = { "node-fetch": "fetch", axios: "fetch", dotenv: "node --env-file=.env", uuid: "crypto.randomUUID()", rimraf: "fs.rmSync", mkdirp: "fs.mkdirSync with recursive", "body-parser": "express.json()" };
// used by other tools without an import in your code
const QUIET = /^(@types\/|typescript$|react-dom$|react-native-|expo$|expo-|postcss$|autoprefixer$|@tailwindcss\/|@next\/|eslint-|@eslint\/|prettier)/;

export function look(dir) {
  const pkg = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
  const deps = Object.keys(pkg.dependencies ?? {}), dev = Object.keys(pkg.devDependencies ?? {});
  const skip = /(^|\/)(node_modules|\.next|dist|build|out|coverage|ios|android)$/;
  const code = globSync("**/*.{js,mjs,cjs,jsx,ts,mts,cts,tsx,css,scss,vue,svelte,astro,json}", { cwd: dir, exclude: (f) => skip.test(typeof f === "string" ? f : f.name) })
    .filter((f) => !/(^|\/)(package(-lock)?|tsconfig[^/]*)\.json$/.test(f)).map((f) => readFileSync(join(dir, f), "utf8"));
  const text = code.join("\n"), scripts = Object.values(pkg.scripts ?? {}).join(" ; ");
  const safe = (n) => n.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");
  const imported = (n) => new RegExp(`(from|import|require\\(|import\\(|@import|@plugin|@config|@use)\\s*(url\\()?["'\`]${safe(n)}(/[^"'\`]*)?["'\`]`).test(text);
  const named = (n) => new RegExp(`["'\`]${safe(n)}(/[^"'\`]*)?["'\`]`).test(text); // in a settings file
  const commanded = (n) => { // its program is in a script of package.json
    let bins = [n.split("/").pop()];
    try { const b = JSON.parse(readFileSync(join(dir, "node_modules", n, "package.json"), "utf8")).bin; if (b && typeof b === "object") bins = bins.concat(Object.keys(b)); } catch { /* not installed: only the name counts */ }
    return bins.some((b) => new RegExp(`(^|[\\s;&|/])${safe(b)}($|[\\s;&|@])`).test(scripts));
  };
  const found = [];
  for (const n of [...deps, ...dev]) if (!QUIET.test(n) && !imported(n) && !named(n) && !commanded(n)) found.push(`not used: ${n}`);
  for (const [job, names] of Object.entries(JOBS)) {
    const here = names.filter((n) => deps.includes(n) || dev.includes(n));
    if (here.length > 1 && !here.every((n) => ONE_THING.has(n))) found.push(`two for one job (${job}): ${here.join(", ")}`);
  }
  const hints = deps.filter((n) => Object.hasOwn(NODE_HAS, n)).map((n) => `${n}: try ${NODE_HAS[n]}, which is there already`);
  return { deps: deps.length, dev: dev.length, found, hints };
}

function demo(out) {
  const dir = join(out, "too-much"), put = (f, t) => { mkdirSync(dirname(join(dir, f)), { recursive: true }); writeFileSync(join(dir, f), t); };
  const pkg = { name: "too-much", private: true, type: "module", scripts: { dev: "vite", check: "tsc --noEmit" }, dependencies: { react: "19.3.1", "react-dom": "19.3.1", dayjs: "1.11.0", moment: "2.30.0", swr: "2.0.0", zustand: "5.0.0", "node-fetch": "3.3.0" }, devDependencies: { vite: "8.4.6", typescript: "7.1.2" } };
  put("src/main.tsx", 'import { useState } from "react";\nimport useSWR from "swr";\nimport dayjs from "dayjs";\nimport moment from "moment/min/moment.min.js";\nimport fetch from "node-fetch";\nexport const x = [useState, useSWR, dayjs, moment, fetch];\n// zustand is only talked about here\n');
  put("package.json", JSON.stringify(pkg, null, 2));
  const before = look(dir);
  put("src/main.tsx", 'import { useState } from "react";\nimport useSWR from "swr";\nimport dayjs from "dayjs";\nexport const x = [useState, useSWR, dayjs];\n');
  for (const n of ["moment", "zustand", "node-fetch"]) delete pkg.dependencies[n];
  put("package.json", JSON.stringify(pkg, null, 2));
  const after = look(dir);
  const ok = before.found.length === 2 && before.found.includes("not used: zustand") && before.found.includes("two for one job (dates): moment, dayjs")
    && before.hints.length === 1 && !after.found.length && !after.hints.length;
  console.log(ok ? `OK: 3 of 3 extras found, ${before.deps} packages became ${after.deps}, then nothing left to say` : `WRONG\n${JSON.stringify({ before, after }, null, 2)}`);
  return ok ? 0 : 1;
}

const [a, b] = process.argv.slice(2);
if (a === "demo" && b) process.exit(demo(b));
if (!a) { console.log("node extras.mjs demo OUT_FOLDER | node extras.mjs PROJECT_FOLDER"); process.exit(2); }
let r;
try { r = look(a); } catch (e) { console.log(e.code === "ENOENT" || e.code === "ENOTDIR" ? `There is no package.json in ${a}` : `${join(a, "package.json")} cannot be read: ${e.message}`); process.exit(2); }
for (const f of r.found) console.log(`FOUND ${f}`);
for (const h of r.hints) console.log(`MAYBE ${h}`);
console.log(`${r.deps} packages for the app, ${r.dev} for building it, ${r.found.length} found. Look at each one by hand before you take it out.`);
process.exit(r.found.length ? 1 : 0);
