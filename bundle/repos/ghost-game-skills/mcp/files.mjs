// Finding, listing and copying the files of skills. Nothing here reads outside skills/ or writes outside the game.
import fs from "node:fs";
import path from "node:path";

// What can be read as text. Pictures and sounds cannot.
const TEXT = /\.(md|gd|py|mjs|cjs|js|json|txt|gdshader|html|tscn|godot|go|luau|yaml|yml)$/;

const inside = (folder, file) => fs.realpathSync(file).startsWith(fs.realpathSync(folder) + path.sep);
const slashed = (p) => p.split(path.sep).join("/");

export function textFiles(dir) {
  return fs.readdirSync(dir, { recursive: true, withFileTypes: true })
    .filter((e) => e.isFile() && TEXT.test(e.name))
    .map((e) => slashed(path.relative(dir, path.join(e.parentPath, e.name))))
    .filter((f) => !/(^|\/)(__pycache__|\.godot)\//.test(f))
    .sort();
}

// The file a skill's page means by a name: beside the skill, beside its group, in the skill it names,
// else the only file that ends like that (in this skill first, then in all).
export function findFile(skills, top, name, given) {
  const none = new Error(`No such file in ${name}.`);
  const dir = skills.get(name);
  // the ways a page says "this skill's folder"
  const file = String(given).replace(/^(.*skill>\/|SKILL_FOLDER\/|\$skill_dir\/|\.\/)/, "");
  const parts = file.split("/");
  if (!parts.every((p) => p === ".." || /^[A-Za-z0-9_][A-Za-z0-9_.-]*$/.test(p)) || !TEXT.test(file)) throw none;
  const real = (full) => full.startsWith(top + path.sep) && fs.existsSync(full) && fs.statSync(full).isFile() && inside(top, full);

  const places = [];
  for (let at = dir; at.startsWith(top); at = path.dirname(at)) places.push(path.resolve(at, file));
  // a path with .. may be written on a page one folder down, like references/
  if (parts[0] === "..") for (const e of fs.readdirSync(dir, { withFileTypes: true })) if (e.isDirectory()) places.push(path.resolve(dir, e.name, file));
  if (parts[0] === "skills") places.push(path.resolve(top, ...parts.slice(1)));
  const other = parts.findIndex((p) => p !== "..");
  if (skills.has(parts[other])) places.push(path.resolve(skills.get(parts[other]), ...parts.slice(other + 1)));
  const found = places.find(real);
  if (found) return found;
  if (parts.includes("..")) throw none;

  const ends = (folder) => textFiles(folder).filter((f) => `/${f}`.endsWith(`/${file}`)).map((f) => path.join(folder, f)).filter(real);
  let like = ends(dir);
  if (!like.length) like = ends(top);
  if (like.length === 1) return like[0];
  if (!like.length) throw none;
  throw new Error(`${name} has no ${file} of its own, and there are several: ${like.map((f) => slashed(path.relative(top, f))).join(", ")}. Ask with one of these paths, starting skills/.`);
}

// What add_tool copies: everything in scripts/, the Godot scripts in assets/, and the skill's data a script names.
export function toolFiles(dir) {
  const under = (sub, keep) => {
    const from = path.join(dir, sub);
    if (!fs.existsSync(from)) return [];
    return fs.readdirSync(from, { recursive: true, withFileTypes: true })
      .filter((e) => e.isFile() && keep(e.name))
      .map((e) => path.relative(from, path.join(e.parentPath, e.name)))
      .filter((f) => !/__pycache__|\.godot[\\/]/.test(f))
      .map((f) => [path.join(from, f), sub === "scripts" ? f : path.join(sub, f)]);
  };
  const scripts = under("scripts", () => true);
  const code = scripts.map(([from]) => fs.readFileSync(from, "utf8")).join("\n");
  const data = fs.readdirSync(dir, { withFileTypes: true })
    .filter((e) => !/^(scripts|assets)$/.test(e.name) && (e.isDirectory() || e.name.endsWith(".json")) && code.includes(`"${e.name}"`))
    .flatMap((e) => (e.isDirectory() ? under(e.name, () => true) : [[path.join(dir, e.name), e.name]]));
  return [...scripts, ...under("assets", (n) => n.endsWith(".gd")), ...data].sort((a, b) => (a[1] < b[1] ? -1 : 1));
}

// Copies into game/tools/<name>/ and never overwrites. Every folder is checked before anything is made inside it.
export function copyTool(game, name, files) {
  const top = fs.realpathSync(game);
  const folder = (dir) => {
    try { fs.mkdirSync(dir); } catch (err) { if (err.code !== "EEXIST") throw err; }
    if (!fs.existsSync(dir) || !fs.statSync(dir).isDirectory()) {
      throw new Error(`${slashed(path.relative(game, dir))} is a file or a dead link where a folder is needed, so nothing was copied.`);
    }
    if (!inside(top, dir)) throw new Error("tools/ points outside your game, so nothing was copied.");
    return dir;
  };
  const to = path.join(game, "tools", name);
  folder(path.join(game, "tools"));
  folder(to);
  // all folders first: one that links away stops the copy before any file is there
  for (const [, rel] of files) rel.split(path.sep).slice(0, -1).reduce((at, part) => folder(path.join(at, part)), to);
  return files.map(([from, rel]) => {
    try {
      fs.copyFileSync(from, path.join(to, rel), fs.constants.COPYFILE_EXCL);
      return `added tools/${name}/${slashed(rel)}`;
    } catch (err) {
      if (err.code !== "EEXIST") throw err;
      return `kept yours: tools/${name}/${slashed(rel)}`;
    }
  });
}
