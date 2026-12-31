// All skills of all repositories in bundle/repos, one name each. The first repository in ORDER wins a doubled name.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { recommender } from "./match.mjs";

export const HUB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
export const REPOS = path.join(HUB, "bundle/repos");
const ORDER = ["ghost-game-skills", "ghost-app-skills", "ghost-skills", "ghost-coding-math-skills", "ghost-blender-lab"];
const AREA = { "ghost-game-skills": "game", "ghost-app-skills": "app", "ghost-skills": "media", "ghost-coding-math-skills": "code", "ghost-blender-lab": "3d" };

function scan() {
  const skills = new Map(), shadowed = [];
  const walk = (dir, repo) => {
    if (fs.existsSync(path.join(dir, "SKILL.md"))) {
      const name = path.basename(dir);
      if (skills.has(name)) shadowed.push({ name, repo });
      else skills.set(name, { name, dir, repo, area: AREA[repo] });
      return;
    }
    for (const e of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) if (e.isDirectory()) walk(path.join(dir, e.name), repo);
  };
  for (const repo of ORDER) {
    const dir = path.join(REPOS, repo, "skills");
    if (fs.existsSync(dir)) walk(dir, repo);
  }
  return { skills, shadowed };
}

export const front = (text) => {
  const head = text.match(/^---\r?\n([\s\S]*?)\r?\n---/)?.[1] || "";
  const block = head.match(/^description:\s*([^\n]*(?:\n[ \t]+[^\n]*)*)/m)?.[1] || "";
  return block.replace(/^\s*[>|][+-]?\s*/, "").replace(/\s+/g, " ").trim().replace(/^["']|["']$/g, "");
};

let cache;
export function catalog() {
  if (cache) return cache;
  const { skills, shadowed } = scan();
  const about = new Map([...skills].map(([n, s]) => [n, front(fs.readFileSync(path.join(s.dir, "SKILL.md"), "utf8"))]));
  const read = (...p) => { try { return fs.readFileSync(path.join(...p), "utf8"); } catch { return ""; } };
  const game = path.join(REPOS, "ghost-game-skills/skills");
  const wishes = read(game, "WISHES.md") + "\n" + read(HUB, "match/wishes.md");
  const asks = read(game, "ASKS.md") + "\n" + read(HUB, "match/asks.md");
  const dirs = new Map([...skills].map(([n, s]) => [n, s.dir]));
  const match = recommender(HUB, dirs, wishes, asks, new Map([...skills].map(([n, x]) => [n, x.area])));
  cache = { skills, shadowed, about, dirs, match };
  return cache;
}
