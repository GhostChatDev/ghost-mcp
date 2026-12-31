// Is every picture, sound, model and font written down with where it is from and its licence?   node scripts/credits.mjs GAME_FOLDER [CREDITS.md]
//   node scripts/credits.mjs         tests itself          node scripts/credits.mjs GAME_FOLDER --start     prints rows to fill in for what is missing
// CREDITS.md holds a table, one row for a file or for a whole folder (assets/music/):   | File | What | Source | Author | Licence | Credit needed |
import fs from "node:fs"; import os from "node:os"; import path from "node:path";
const ASSET = /\.(png|jpe?g|webp|gif|svg|avif|ktx2|hdr|exr|mp3|ogg|wav|m4a|opus|flac|mp4|webm|glb|gltf|fbx|obj|blend|ttf|otf|woff2?|psd|aseprite|kra)$/i, SKIP = /^(node_modules|dist|build|\.git|\.godot|Library|Temp|test-results)$/;
const UNCLEAR = /^(\?|-|–|)$|unknown|unclear|not sure|google|pinterest|found online|free$/i, NO = /\bNC\b|non.?commercial|\bND\b|no.?deriv|personal use|editorial/i;

export function look(folder, credits = path.join(folder, "CREDITS.md")) {
  const files = []; (function walk(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) { if (!SKIP.test(e.name)) walk(p); } else if (ASSET.test(e.name)) files.push(path.relative(folder, p).split(path.sep).join("/")); } })(folder);
  const text = fs.existsSync(credits) ? fs.readFileSync(credits, "utf8") : "", bad = [], notes = []; if (!text) bad.push("There is no CREDITS.md");
  const rows = text.split("\n").filter((l) => /^\s*\|/.test(l) && !/^\s*\|[\s:|-]+$/.test(l)).map((l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim().replace(/^`|`$/g, ""))).filter((r) => !/^file$/i.test(r[0]));
  const covers = (r, f) => r[0] === f || (r[0].endsWith("/") && f.startsWith(r[0])), used = new Set();
  const missing = files.filter((f) => { const r = rows.filter((x) => covers(x, f)).sort((a, b) => b[0].length - a[0].length)[0]; if (r) used.add(r); return !r; });
  for (const f of missing) bad.push(`${f}: not in CREDITS.md`);
  for (const r of rows) { const [file, , source = "", author = "", licence = "", need = ""] = r; if (!used.has(r)) { notes.push(`${file}: in CREDITS.md but not in the game (any more)`); continue; } if (UNCLEAR.test(licence)) bad.push(`${file}: the licence is "${licence}", which says nothing: ask the author or take another file`); else if (NO.test(licence)) bad.push(`${file}: ${licence} may not be sold or changed`); if (!/^https?:\/\/\S+\.\S+/i.test(source) && UNCLEAR.test(source)) bad.push(`${file}: no source`); if (/\bBY\b/i.test(licence) && !/^(my |our )?(own|self)\b/i.test(source) && (UNCLEAR.test(author) || /^no/i.test(need))) bad.push(`${file}: ${licence} wants the author named`); }
  const size = files.reduce((n, f) => n + fs.statSync(path.join(folder, f)).size, 0), big = files.map((f) => [f, fs.statSync(path.join(folder, f)).size]).filter(([, n]) => n > 2e6); for (const [f, n] of big) notes.push(`${f}: ${(n / 1e6).toFixed(1)} MB, does the game draw it that large?`);
  for (const f of files) if (/[A-Z ]/.test(path.basename(f))) notes.push(`${f}: capitals or spaces in the name break on some servers`); return { files, missing, bad, notes, size };
}

if (process.argv[1]?.endsWith("credits.mjs")) {
  const [folder, second] = process.argv.slice(2);
  if (folder) { const r = look(folder, second && second !== "--start" ? second : undefined); if (second === "--start") { console.log("| File | What | Source | Author | Licence | Credit needed |\n|---|---|---|---|---|---|\n" + r.missing.map((f) => `| ${f} |  |  |  |  |  |`).join("\n")); process.exit(0); } console.log([...r.bad, ...r.notes.map((n) => `look: ${n}`), `${r.bad.length ? `FAIL: ${r.bad.length} to mend` : "PASS: all have a source and a licence"}, ${r.files.length} files, ${(r.size / 1e6).toFixed(1)} MB`].join("\n")); process.exit(r.bad.length ? 1 : 0); }
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }, d = fs.mkdtempSync(path.join(os.tmpdir(), "credits-")), put = (f, t = "x") => { fs.mkdirSync(path.dirname(path.join(d, f)), { recursive: true }); fs.writeFileSync(path.join(d, f), t); };
  put("assets/hero.png"); put("assets/music/dawn.ogg"); put("node_modules/x/logo.png"); is(look(d).bad.length === 3, "no list: says so for both, leaves node_modules alone");
  const list = (rows) => put("CREDITS.md", `# Credits\n\n| File | What | Source | Author | Licence | Credit needed |\n|---|---|---|---|---|---|\n${rows}\n`); list("| `assets/hero.png` | hero | own drawing | me | own | no |\n| assets/music/ | songs | https://example.com/dawn | Ada Moss | CC-BY-4.0 | yes |"); is(look(d).bad.length === 0, `sound: ${look(d).bad}`);
  list("| assets/ | all | https://fonts.google.com/specimen/Inter | Rasmus | OFL-1.1 | no |"); is(look(d).bad.length === 0, "a real address is a source, also at Google");
  for (const [rows, what] of [["| assets/ | all | https://a.b/download/known |  | CC-BY-4.0 | yes |", /wants the author/], ["| assets/ | all | found online | ? | CC0 | no |", /no source/], ["| assets/ | all | https://a.b | Ada | free | no |", /says nothing/], ["| assets/ | all | https://a.b | Ada | CC-BY-NC-4.0 | yes |", /may not be sold/], ["| assets/ | all | https://a.b |  | CC-BY-4.0 | yes |", /wants the author/]]) { list(rows); is(what.test(look(d).bad.join()), `${what}: ${look(d).bad}`); }
  fs.rmSync(d, { recursive: true }); console.log("PASS: a sound list is left in peace; missing files, no source, unclear, forbidden and uncredited licences are found");
}
