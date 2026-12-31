// Starting projects and specs, checking them and packaging games. Only the bundled, reviewed scripts are run.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { HUB, REPOS } from "./catalog.mjs";
import { job, run } from "./jobs.mjs";
import { checkGame, directorPlan, gameIn, notYet, planElsewhere } from "./game.mjs";
import { fresh, inside, slug } from "./paths.mjs";
import { obj, str } from "./skills-tools.mjs";

const STARTER_REPOS = ["ghost-game-template-2d", "ghost-game-template-3d-worlds"].map((r) => path.join(REPOS, r));
export function starters() {
  const out = new Map();
  for (const repo of STARTER_REPOS) {
    for (const e of fs.readdirSync(repo, { withFileTypes: true })) if (e.isDirectory() && fs.existsSync(path.join(repo, e.name, "ghost.json"))) out.set(e.name, repo);
  }
  return out;
}

// Copies a folder tree and never overwrites. Returns [added, kept].
export function merge(from, project, to = ".") {
  const added = [], kept = [];
  for (const e of fs.readdirSync(from, { recursive: true, withFileTypes: true })) {
    if (!e.isFile()) continue;
    const rel = path.relative(from, path.join(e.parentPath, e.name));
    const dest = inside(project, path.join(to, rel));
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    try { fs.copyFileSync(path.join(e.parentPath, e.name), dest, fs.constants.COPYFILE_EXCL); added.push(rel); }
    catch (err) { if (err.code !== "EEXIST") throw err; kept.push(rel); }
  }
  return [added, kept];
}

const temp = () => fs.mkdtempSync(path.join(os.tmpdir(), "ghost-"));
const CHECKS = ["contract", "genre", "publish", "quality"];

function starterGame(project, game) {
  const dir = inside(project, game || ".");
  const meta = path.join(dir, "ghost.json");
  if (!fs.existsSync(meta)) return null;
  const { from } = JSON.parse(fs.readFileSync(meta, "utf8"));
  const root = path.dirname(dir);
  const folder = path.basename(dir);
  const repo = starters().get(from || folder);
  if (!repo) throw new Error(`${folder} comes from the starter "${from}", which ghost-mcp does not have.`);
  return { dir, root, folder, repo };
}

async function checkStarter({ root, folder, repo }, checks) {
  try { await import("playwright"); } catch { throw new Error(`The browser checks need Playwright. In ${HUB} run: npm install && npx playwright install chromium`); }
  const lines = [];
  for (const name of checks) {
    const r = await run(process.execPath, [path.join(repo, "tests", `${name}.check.mjs`), folder], { cwd: root });
    const rows = r.out.split("\n").filter((l) => /^(FAIL|All |\d+ of|.* checks? (passed|failed))/.test(l));
    lines.push(`${r.code === 0 ? "PASSED" : "FAILED"} ${name}`, ...(r.code === 0 ? rows.slice(-1) : (rows.length ? rows : r.out.trim().split("\n").slice(-12))).map((l) => `  ${l}`));
  }
  const text = lines.join("\n");
  if (lines.some((l) => l.startsWith("FAILED"))) throw new Error(text);
  return text;
}

export function projectTools(project) {
  const folder = () => inside(project, ".");
  return [
    { name: "start_project", writes: true,
      description: "Start a project in the project folder. kind: a browser game starter (platformer, tower-defense, match3, action, run-gun, metroidvania, roguelite, cinematic, fighter, phaser, littlejs, shooter, city, voxel), 'brief' (PRODUCT.md, DESIGN.md and AGENTS.md templates) or 'godot-plan' (GAME.md and BOARD.md). Never overwrites.",
      inputSchema: obj({ kind: str, name: str, title: str }, ["kind"]),
      run: async ({ kind, name, title }) => {
        const root = folder();
        if (kind === "godot-plan") {
          const game = gameIn(root), wait = notYet(game);
          if (wait) throw new Error(`${wait} Nothing was changed.`);
          if (directorPlan(game)) return planElsewhere;
          const py = path.join(REPOS, "ghost-game-skills/skills");
          const script = fs.readdirSync(py, { recursive: true }).find((f) => f.endsWith(path.join("studio-project", "scripts", "start.py")));
          const r = await run(process.env.PYTHON || "python3", ["-B", path.join(py, script), game], { timeout: 30000 });
          if (r.code) throw new Error(r.out);
          return r.out || "Done.";
        }
        if (kind === "brief") {
          const t = path.join(REPOS, "ghost-project-template");
          const rows = [["PRODUCT.template.md", "PRODUCT.md"], ["DESIGN.template.md", "DESIGN.md"], ["AGENTS.md", "AGENTS.md"]].map(([a, b]) => {
            try { fs.copyFileSync(path.join(t, a), inside(project, b), fs.constants.COPYFILE_EXCL); return `added ${b}`; }
            catch (e) { if (e.code !== "EEXIST") throw e; return `kept yours: ${b}`; }
          });
          return `${rows.join("\n")}\nFill in PRODUCT.md and DESIGN.md with the person before building.`;
        }
        const repo = starters().get(kind);
        if (!repo) throw new Error(`No starter "${kind}". There is: ${[...starters().keys()].join(", ")}, brief, godot-plan.`);
        const game = slug(name || kind + "-game");
        fresh(project, game);
        const tmp = temp();
        try {
          const made = path.join(tmp, "repo");
          const r = await run(process.execPath, [path.join(repo, "tools/new-game.mjs"), "--from", kind, "--name", game, "--title", String(title || game).slice(0, 60), "--repo", made], { cwd: repo, timeout: 60000 });
          if (r.code) throw new Error(r.out);
          const [added, kept] = merge(made, project);
          return `${game}/ is made from the ${kind} starter: ${added.length} files.${kept.length ? `\nKept yours: ${kept.join(", ")}` : ""}\nNext: fill in ${game}/PRODUCT.md, then check_project with game "${game}".`;
        } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
      } },
    { name: "start_spec", writes: true, description: "Make specs/<number>-<name>/ with spec.md, plan.md and tasks.md to fill in before building a bigger feature.",
      inputSchema: obj({ name: str }, ["name"]),
      run: ({ name }) => {
        const root = folder(), specs = path.join(root, "specs");
        const used = fs.existsSync(specs) ? fs.readdirSync(specs).map((d) => Number(d.split("-")[0]) || 0) : [];
        const dir = `specs/${String(Math.max(0, ...used) + 1).padStart(3, "0")}-${slug(name)}`;
        const [added] = merge(path.join(REPOS, "ghost-project-template/references/spec-driven/templates"), project, dir);
        return `${dir}/: ${added.join(", ")}\nFill spec.md first and ask the person every [NEEDS CLARIFICATION] before writing plan.md.`;
      } },
    { name: "check_project", writes: true,
      description: "Check a project. For a game made from a starter: play it in a real browser (checks: contract, genre, publish, quality). For a Godot game: say what is there and missing.",
      inputSchema: obj({ game: str, checks: { type: "array", items: { type: "string", enum: CHECKS } } }),
      run: ({ game, checks }) => {
        const found = starterGame(project, game);
        if (found) {
          const want = checks?.length ? checks : ["contract"];
          if (want.some((c) => !CHECKS.includes(c))) throw new Error(`checks are: ${CHECKS.join(", ")}`);
          return job(`checking ${found.folder}`, () => checkStarter(found, want));
        }
        const dir = gameIn(inside(project, game || "."));
        if (fs.existsSync(path.join(dir, "project.godot"))) return checkGame(dir);
        return "Nothing here that ghost-mcp can check: no ghost.json (a starter game) and no project.godot. Run the project's own tests.";
      } },
    { name: "add_feel_tricks", writes: true, description: "Copy the game feel tricks and their test into the Godot game. Never overwrites.", inputSchema: obj({}),
      run: async () => {
        const game = gameIn(folder()), wait = notYet(game);
        if (wait) throw new Error(`${wait} Nothing was changed.`);
        const top = path.join(REPOS, "ghost-game-skills/skills");
        const script = fs.readdirSync(top, { recursive: true }).find((f) => f.endsWith(path.join("feel-tricks", "scripts", "add.py")));
        const r = await run(process.env.PYTHON || "python3", ["-B", path.join(top, script), game], { timeout: 30000 });
        if (r.code) throw new Error(r.out);
        return r.out || "Done.";
      } },
    { name: "package_game", writes: true, description: "Zip a starter game so it runs with no internet (itch.io, any host). Writes dist/<name>.zip.",
      inputSchema: obj({ game: str }, ["game"]),
      run: ({ game }) => {
        const found = starterGame(project, game);
        if (!found) throw new Error(`${game} is not a game made from a starter (no ghost.json).`);
        const zip = fresh(project, path.join(path.relative(folder(), found.root), "dist", `${found.folder}.zip`));
        return job(`packaging ${found.folder}`, async () => {
          const tmp = temp();
          try {
            const r = await run(process.execPath, [path.join(found.repo, "tools/package.mjs"), found.folder, "--out", tmp], { cwd: found.root });
            if (r.code) throw new Error(r.out.slice(-1500));
            fs.mkdirSync(path.dirname(zip), { recursive: true });
            fs.copyFileSync(path.join(tmp, `${found.folder}.zip`), zip, fs.constants.COPYFILE_EXCL);
            return `Wrote ${path.relative(folder(), zip)} (${(fs.statSync(zip).size / 1024).toFixed(0)} KB).`;
          } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
        });
      } },
  ];
}
