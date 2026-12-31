// Every path a caller gives is kept inside the project folder, and no tool overwrites a file.
import fs from "node:fs";
import path from "node:path";

export function inside(root, given) {
  if (!root) throw new Error("This needs a project folder. Start the server with --project FOLDER.");
  if (!fs.existsSync(root) || !fs.statSync(root).isDirectory()) throw new Error(`The project folder does not exist: ${root}`);
  const top = fs.realpathSync(root);
  const full = path.resolve(top, String(given ?? "."));
  // the nearest part that exists must, after links are followed, still be inside
  let at = full;
  while (!fs.existsSync(at)) {
    if (fs.lstatSync(at, { throwIfNoEntry: false })) throw new Error(`${given} goes through a dead link.`);
    at = path.dirname(at);
  }
  const real = path.join(fs.realpathSync(at), path.relative(at, full));
  if (real !== top && !real.startsWith(top + path.sep)) throw new Error(`${given} is outside the project folder.`);
  return real;
}

export function slug(name, what = "name") {
  if (!/^[a-z0-9][a-z0-9-]{0,60}$/.test(String(name || ""))) throw new Error(`${what} must be small letters, digits and dashes.`);
  return String(name);
}

export function fresh(root, given) {
  const full = inside(root, given);
  if (fs.existsSync(full)) throw new Error(`${given} is already there. Nothing was changed; give another name.`);
  return full;
}
