// 3D: Blender (the bpy module) builds from data only (a level plan or an outside model), never from code a caller sends.
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { HUB, REPOS } from "./catalog.mjs";
import { checkGlb } from "./glb.mjs";
import { job, run, status } from "./jobs.mjs";
import { fresh, inside, slug } from "./paths.mjs";
import { obj, str } from "./skills-tools.mjs";

const num = { type: "number" };
export function blenderPython() {
  const venv = path.join(HUB, ".venv-blender", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  return process.env.GHOST_BLENDER_PYTHON || (fs.existsSync(venv) ? venv : null);
}

async function build(project, a) {
  const py = blenderPython();
  if (!py) throw new Error(`Blender is not set up (about 1 GB). Run once: node ${path.join(HUB, "src/cli.mjs")} setup-blender`);
  const name = slug(a.name);
  const out = fresh(project, path.join("assets3d", name));
  const budget = { tris: a.max_tris ?? 1500, materials: a.max_materials ?? 8, textures: 0, kb: a.max_kb ?? 200 };
  const spec = { kind: a.kind, name: `SM_${name.replaceAll("-", "_")}`, output: `assets/${name}.glb`, budget, qa_profile: "game", export_preset: "gltf", size_tolerance: 0.01 };
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ghost-3d-"));
  try {
    fs.cpSync(path.join(REPOS, "ghost-blender-lab"), tmp, { recursive: true, filter: (f) => !f.includes(`${path.sep}node_modules`) });
    const dir = path.join(tmp, "assets-src/blender", `made-${name}`);
    fs.mkdirSync(dir, { recursive: true });
    if (a.kind === "blockout") {
      if (!a.plan || typeof a.plan !== "object") throw new Error("A blockout needs plan: {grid, bounds, pieces, markers}. Read get_skill ghost-sketch-to-mesh.");
      fs.writeFileSync(path.join(dir, "blockout.json"), JSON.stringify(a.plan));
      if (!a.size_m) throw new Error("A blockout needs size_m: [width, depth, height] in metres.");
      Object.assign(spec, { size_m: a.size_m, required_markers: (a.plan.markers || []).map((m) => m.id) });
    } else {
      if (!a.source || !a.licence || !a.made_with) throw new Error("An import needs source (a .glb, .gltf, .fbx or .obj in the project), licence and made_with. No licence, no import.");
      if (!(a.height_m > 0)) throw new Error("An import needs height_m, the real height in metres.");
      const src = inside(project, a.source), ext = path.extname(src).toLowerCase();
      if (![".glb", ".gltf", ".fbx", ".obj"].includes(ext) || !fs.existsSync(src)) throw new Error("source must be a .glb, .gltf, .fbx or .obj file in the project.");
      fs.copyFileSync(src, path.join(dir, `source${ext}`));
      Object.assign(spec, {
        source: { file: `source${ext}`, sha256: crypto.createHash("sha256").update(fs.readFileSync(src)).digest("hex"), made_with: a.made_with, licence: a.licence, author: a.author || "not said" },
        fit: { axis: "z", meters: a.height_m }, decimate: true,
      });
    }
    fs.writeFileSync(path.join(dir, "asset.json"), JSON.stringify(spec, null, 2));
    const dist = path.join(tmp, "dist", name);
    const r = await run(py, ["-B", path.join(tmp, "tools/blender/make_asset.py"), dir, "--out", dist], { cwd: tmp });
    const rows = r.out.split("\n").filter((l) => /^(PASSED|FAILED|UNVERIFIED)/.test(l));
    const glb = path.join(dist, `${name}.glb`);
    if (r.code !== 0 || !fs.existsSync(glb)) throw new Error(`The build failed. Nothing was added to the project.\n${(rows.filter((l) => !l.startsWith("PASSED")).join("\n") || r.out.slice(-2000))}`);
    fs.mkdirSync(out, { recursive: true });
    for (const f of fs.readdirSync(dist)) if (/\.(glb|png|json)$/.test(f)) fs.copyFileSync(path.join(dist, f), path.join(out, f), fs.constants.COPYFILE_EXCL);
    fs.copyFileSync(path.join(dir, "asset.json"), path.join(out, "asset.json"), fs.constants.COPYFILE_EXCL);
    return `Wrote assets3d/${name}/ (${name}.glb, report.json and any review pictures).\n${rows.join("\n")}`;
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

export function assetTools(project) {
  return [
    { name: "make_3d_asset", writes: true,
      description: "Build a .glb with Blender. kind 'blockout': a level from a plan (pieces and markers). kind 'import': fit an outside model to a real height and triangle budget (its licence is required). Writes assets3d/<name>/.",
      inputSchema: obj({ name: str, kind: { type: "string", enum: ["blockout", "import"] }, plan: { type: "object" }, size_m: { type: "array", items: num, minItems: 3, maxItems: 3 },
        source: str, licence: str, made_with: str, author: str, height_m: num, max_tris: num, max_materials: num, max_kb: num }, ["name", "kind"]),
      run: (a) => job(`building ${a.name}`, () => build(project, a)) },
    { name: "check_3d_asset", description: "Check a .glb: the Khronos validator, its size, triangles and materials, and your budgets.",
      inputSchema: obj({ file: str, max_tris: num, max_materials: num, max_kb: num, height_m: num }, ["file"]),
      run: async ({ file, ...want }) => {
        const full = inside(project, file);
        if (!fs.existsSync(full)) throw new Error(`${file} is not there.`);
        const r = await checkGlb(full, want);
        if (!r.ok) throw new Error(r.text);
        return r.text;
      } },
    { name: "job_status", description: "Get the result of a long job another tool started.", inputSchema: obj({ id: str }, ["id"]),
      run: ({ id }) => status(id) },
  ];
}
