// The one command every sound and music script of these skills has:
//   node x.mjs list | node x.mjs make <name> <file.wav> [seed] | node x.mjs all <folder> | node x.mjs check
import fs from "node:fs"; import path from "node:path"; import { pathToFileURL } from "node:url";
import { facts, wav } from "./sound.mjs";
export function command(url, things, { loops = false, least = 0.02 } = {}) {
  if (!process.argv[1] || pathToFileURL(fs.realpathSync(process.argv[1])).href !== url) return; // imported, not run
  const [what = "list", name, file, seed = "1"] = process.argv.slice(2), known = Object.keys(things);
  const say = (n, st) => { const f = facts(st); console.log(`${n.padEnd(16)} ${f.seconds.toFixed(2)} s   loud ${f.loud.toFixed(3)}   peak ${f.peak}`); return f; };
  if (what === "list") return console.log(known.join("\n"));
  if (what === "make") {
    if (!things[name] || !file) return console.log(`Say which one and where to: make <name> <file.wav> [seed]. There is: ${known.join(", ")}`), process.exit(1);
    const st = things[name](Number(seed)); say(name, st); return fs.writeFileSync(file, wav(st));
  }
  if (what === "all") { fs.mkdirSync(name ?? "out", { recursive: true }); for (const n of known) { const st = things[n](1); say(n, st); fs.writeFileSync(path.join(name ?? "out", `${n}.wav`), wav(st)); } return; }
  if (what === "check") {
    const bad = [], seen = new Map();
    for (const n of known) {
      const st = things[n](1), f = say(n, st), again = Buffer.from(wav(things[n](1))).toString("base64"), here = Buffer.from(wav(st)).toString("base64");
      if (f.bad || f.clip) bad.push(`${n}: broken or clipped`); if (f.loud < least) bad.push(`${n}: nearly silent`); if (Math.abs(f.dc) > 0.02) bad.push(`${n}: leans to one side of zero`);
      if (!loops && f.ends > 0.002) bad.push(`${n}: clicks at an end`); if (again !== here) bad.push(`${n}: not the same twice`); if (seen.has(here)) bad.push(`${n}: the same as ${seen.get(here)}`); seen.set(here, n);
    }
    console.log(bad.join("\n") || `OK: ${known.length} sounds`); process.exit(bad.length ? 1 : 0);
  }
  console.log("list, make, all or check"); process.exit(1);
}
