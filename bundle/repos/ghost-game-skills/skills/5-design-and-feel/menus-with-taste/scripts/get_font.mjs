#!/usr/bin/env node
// Gets free letters with their licence, for a menu or a page:  node get_font.mjs OUT "Name" ["Another name" ...] [weights: 400,700] [--inline]
//   node get_font.mjs game/fonts "Limelight"          writes the .woff2, its licence and OUT/fonts.css (link it, then font-family: "Limelight")
//   node get_font.mjs game/fonts "Alegreya Sans" 400,700 --inline      fonts.css holds the letters itself, for a page in one file
// They come from npm, packed by Fontsource (names as on fonts.google.com). Only OFL, Apache and Ubuntu licences are taken.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const args = process.argv.slice(2).filter((a) => a !== "--inline"), inline = process.argv.includes("--inline");
const out = args.shift(), weights = args.find((a) => /^\d{3}(,\d{3})*$/.test(a)) || "400", names = args.filter((a) => a !== weights);
if (!out || !names.length || names.some((n) => !/^[\p{L}\p{N} ]+$/u.test(n))) { console.log('node get_font.mjs OUT "Name" ["Another name" ...] [400,700] [--inline]'); process.exit(2); }
let failed = 0;
for (const name of names) failed += one(name);
process.exit(failed ? 1 : 0);

function one(name) {
  const id = name.toLowerCase().trim().replace(/ +/g, "-"), tmp = fs.mkdtempSync(path.join(os.tmpdir(), "font-"));
  const done = (code, text) => { fs.rmSync(tmp, { recursive: true, force: true }); console.log(text); return code; };
  fs.writeFileSync(path.join(tmp, "package.json"), '{"private":true}');
  const got = spawnSync("npm", ["install", "--ignore-scripts", "--no-audit", "--no-fund", `@fontsource/${id}`], { cwd: tmp, encoding: "utf8", shell: process.platform === "win32" });
  if (got.error || got.status !== 0) return done(1, /E404/.test(got.stderr) ? `There is no free font "${name}". Look for the name on fonts.google.com.` : `npm could not get it: ${(got.stderr || String(got.error)).trim().split("\n").pop()}`);
  const from = path.join(tmp, "node_modules/@fontsource", id), about = JSON.parse(fs.readFileSync(path.join(from, "package.json"), "utf8"));
  const licence = fs.readdirSync(from).find((f) => /^licen[cs]e/i.test(f));
  if (!licence || !/^(OFL|Apache|UFL)/i.test(about.license || "")) return done(1, `"${name}" has the licence ${about.license || "?"}, not one I take.`);
  fs.mkdirSync(out, { recursive: true });
  let css = "";
  for (const w of weights.split(",")) {
    const file = `${id}-latin-${w}-normal.woff2`, full = path.join(from, "files", file);
    if (!fs.existsSync(full)) { const have = [...new Set(fs.readdirSync(path.join(from, "files")).map((f) => f.match(/-(\d{3})-normal/)?.[1]).filter(Boolean))]; return done(1, `"${name}" has no weight ${w}, it has ${have.join(", ")}`); }
    if (!inline) fs.copyFileSync(full, path.join(out, file));
    css += `@font-face{font-family:"${name}";font-weight:${w};font-display:swap;src:url("${inline ? `data:font/woff2;base64,${fs.readFileSync(full).toString("base64")}` : file}") format("woff2")}\n`;
  }
  fs.copyFileSync(path.join(from, licence), path.join(out, `LICENSE-${id}.txt`));
  const sheet = path.join(out, "fonts.css"), old = fs.existsSync(sheet) ? fs.readFileSync(sheet, "utf8").split("\n").filter((l) => l && !l.includes(`font-family:"${name}"`)).join("\n") : "";
  fs.writeFileSync(sheet, (old ? `${old}\n` : "") + css);
  return done(0, `${name} (${about.license}) is in ${out}: ${inline ? "inside fonts.css" : weights.split(",").map((w) => `${id}-latin-${w}-normal.woff2`).join(", ")}, LICENSE-${id}.txt\nUse it: font-family: "${name}". Latin letters with accents; other scripts are not in this file.`);
}
