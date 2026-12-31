// Finding and reading skills, and copying their scripts into the project.
import fs from "node:fs";
import path from "node:path";
import { catalog, REPOS } from "./catalog.mjs";
import { copyTool, findFile, textFiles, toolFiles } from "./files.mjs";
import { engineOf, gameIn } from "./game.mjs";
import { inside } from "./paths.mjs";

export const str = { type: "string" };
export const obj = (properties, required = []) => ({ type: "object", properties, ...(required.length ? { required } : {}) });

export function skillOf(name) {
  const s = catalog().skills.get(String(name || ""));
  if (!s) throw new Error(`No skill called ${name || "(empty)"}. Use find_skill or list_skills.`);
  return s;
}

export function skillTools(project) {
  return [
    { name: "find_skill", description: "Say in plain words what you want or what is wrong; get the one skill to read now and at most two more, with why.",
      inputSchema: obj({ task: str }, ["task"]),
      run: ({ task = "" }) => catalog().match(task, project ? engineOf(gameIn(project)) : "") },
    { name: "list_skills", description: "List the skills. Narrow with words, or area: game, app, media, code or 3d.",
      inputSchema: obj({ words: str, area: str }),
      run: ({ words = "", area = "" }) => {
        const want = String(words).toLowerCase().split(/\s+/).filter(Boolean);
        const rows = [...catalog().skills.values()].filter((s) => !area || s.area === area)
          .map((s) => `${s.name} [${s.area}]: ${catalog().about.get(s.name).slice(0, 150)}`).filter((r) => want.every((w) => r.toLowerCase().includes(w)));
        if (!rows.length) return "No skill has all those words.";
        return rows.length > 60 ? `${rows.length} skills. Give words or an area to narrow it, or use find_skill.\n${rows.map((r) => r.split(":")[0]).sort().join("\n")}` : rows.sort().join("\n");
      } },
    { name: "get_skill", description: "Read one skill, or a file it names (for example references/jump.md).",
      inputSchema: obj({ name: str, file: str }, ["name"]),
      run: ({ name, file }) => {
        const s = skillOf(name), top = path.join(REPOS, s.repo);
        return fs.readFileSync(findFile(catalog().dirs, top, s.name, String(file || "SKILL.md")), "utf8");
      } },
    { name: "list_skill_files", description: "List the text and code files of one skill, to read with get_skill.",
      inputSchema: obj({ name: str }, ["name"]),
      run: ({ name }) => textFiles(skillOf(name).dir).join("\n") },
    { name: "list_tools", description: "List the skills that come with ready scripts.", inputSchema: obj({}),
      run: () => [...catalog().dirs].map(([n, d]) => [n, toolFiles(d).map(([, rel]) => rel.split(path.sep).join("/"))]).filter(([, f]) => f.length).map(([n, f]) => `${n}: ${f.join(", ")}`).sort().join("\n") },
    { name: "add_tool", writes: true, description: "Copy one skill's scripts into tools/ in the project. Never overwrites.",
      inputSchema: obj({ name: str }, ["name"]),
      run: ({ name }) => {
        const s = skillOf(name);
        const root = inside(project, ".");
        const files = toolFiles(s.dir);
        if (!files.length) throw new Error(`${name} has no tools. Use list_tools.`);
        const lines = copyTool(gameIn(root), s.name, files);
        // the sound, music and picture scripts import ../../../../lib: give them that folder too
        if (s.repo === "ghost-coding-math-skills") {
          const lib = path.join(REPOS, s.repo, "lib"), inTool = path.join(gameIn(root), "tools", s.name);
          for (const f of fs.readdirSync(inTool).filter((f) => f.endsWith(".mjs"))) {
            const at = path.join(inTool, f);
            fs.writeFileSync(at, fs.readFileSync(at, "utf8").replaceAll("../../../../lib/", "./lib/"));
          }
          fs.mkdirSync(inside(project, path.join(path.relative(root, inTool), "lib")), { recursive: true });
          for (const f of fs.readdirSync(lib).filter((f) => !f.endsWith(".test.mjs"))) {
            if (!fs.existsSync(path.join(inTool, "lib", f))) fs.copyFileSync(path.join(lib, f), path.join(inTool, "lib", f));
          }
        }
        return `${lines.join("\n")}\nRead how to use them with get_skill ${s.name}.`;
      } },
  ];
}
