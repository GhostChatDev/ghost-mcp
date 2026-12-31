// How often the right skill is named. node scripts/exam.mjs [--misses dev|held]
import fs from "node:fs";
import path from "node:path";
import { catalog, HUB, REPOS } from "../src/core/catalog.mjs";

export function score(rows) {
  const { match } = catalog();
  let first = 0, named = 0;
  const misses = [];
  for (const [task, right] of rows) {
    const got = match(task).split("\n").filter((l) => /^[a-z0-9-]+: /.test(l)).map((l) => l.split(":")[0]);
    if (right.includes(got[0])) first++;
    if (got.some((g) => right.includes(g))) named++; else misses.push(`${task} -> ${got.join(", ") || "nothing"} | want ${right.join(" or ")}`);
  }
  return { n: rows.length, first, named, misses };
}
export const hubExam = () => JSON.parse(fs.readFileSync(path.join(HUB, "match/exam.json"), "utf8"));
export const gameExam = () => Object.entries(JSON.parse(fs.readFileSync(path.join(REPOS, "ghost-game-skills/mcp/exam/wishes.json"), "utf8"))).flatMap(([s, list]) => (Array.isArray(list) ? list.map((t) => [t, [s]]) : []));

if (process.argv[1]?.endsWith("exam.mjs")) {
  const blind = path.join(HUB, "match/blind.json");
  const sets = { ...hubExam(), ...(fs.existsSync(blind) ? { blind: JSON.parse(fs.readFileSync(blind, "utf8")) } : {}), game: gameExam() };
  for (const [name, rows] of Object.entries(sets)) {
    const r = score(rows);
    console.log(`${name}: named ${r.named}/${r.n} (${(100 * r.named / r.n).toFixed(1)}%), first ${r.first} (${(100 * r.first / r.n).toFixed(1)}%)`);
    if (process.argv[2] === "--misses" && process.argv[3] === name) console.log(r.misses.join("\n"));
  }
}
