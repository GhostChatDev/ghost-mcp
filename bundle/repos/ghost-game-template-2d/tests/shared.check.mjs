// The starters share some files byte for byte, so a fix in one reaches all: the game loop contract, sound and ZzFX
// in every folder, and the action core (rules, art, host, keys) in every action starter (ghost.json "pack": "action").
//   node tests/shared.check.mjs
import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

const folders = [];
for (const d of await readdir(".", { withFileTypes: true })) {
  if (!d.isDirectory()) continue;
  const meta = await readFile(path.join(d.name, "ghost.json"), "utf8").then(JSON.parse, () => null);
  if (meta) folders.push({ name: d.name, meta });
}
const groups = [
  { files: ["src/loop.js", "src/sound.js", "src/zzfx.js"], folders: folders.map((f) => f.name) },
  { files: ["src/action.js", "src/art.js", "src/host.js", "src/input.js", "src/offline.js", "sw.js"], folders: folders.filter((f) => f.meta.pack === "action").map((f) => f.name) },
];
let failed = 0;
for (const g of groups) for (const file of g.files) {
  const copies = await Promise.all(g.folders.map(async (f) => [f, await readFile(path.join(f, file), "utf8").catch(() => null)]));
  const first = copies.find(([, s]) => s !== null);
  const odd = copies.filter(([, s]) => s !== first?.[1]).map(([f, s]) => (s === null ? `${f} (missing)` : f));
  const ok = !odd.length;
  if (!ok) failed++;
  console.log(`${ok ? "PASS" : "FAIL"}: ${file} is the same in ${g.folders.join(", ")}${ok ? "" : `: differs in ${odd.join(", ")} (from ${first?.[0]})`}`);
}
console.log(failed ? `\n${failed} shared file(s) differ` : "\nAll shared files match");
process.exit(failed ? 1 : 0);
