// node mcp/install-test.mjs: serves this repository like the public website and runs install.mjs for real.
import assert from "node:assert/strict";
import crypto from "node:crypto";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "site/files.json"), "utf8"));
const firstPath = manifest.files[0].path;
let corrupt = false, tamper = false;

const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(new URL(req.url, "http://localhost").pathname).slice(1);
  const full = path.join(root, rel);
  if (!rel || rel.includes("..") || !fs.existsSync(full) || !fs.statSync(full).isFile()) { res.writeHead(404).end(); return; }
  const body = fs.readFileSync(full);
  if (corrupt && rel === firstPath) body[0] ^= 0xff;
  if (tamper && rel.startsWith("v/") && rel.endsWith("/site/files.json")) body[body.length - 1] ^= 1;
  res.writeHead(200, { "content-type": "application/octet-stream" }).end(body);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;

function runNode(args, env) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, args, { env });
    let stdout = "", stderr = "";
    child.stdout.on("data", (d) => (stdout += d));
    child.stderr.on("data", (d) => (stderr += d));
    const timer = setTimeout(() => child.kill("SIGKILL"), 45000);
    child.on("close", (status) => { clearTimeout(timer); resolve({ status, stdout, stderr }); });
  });
}

try {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ggs-install-"));
  const game = path.join(tmp, "my game");
  fs.mkdirSync(game);
  fs.writeFileSync(path.join(game, "project.godot"), "config_version=5\n");
  const home = path.join(tmp, "home");
  fs.mkdirSync(home);
  const installDir = path.join(tmp, "skills-copy");
  const env = { ...process.env, HOME: home, XDG_CONFIG_HOME: path.join(home, ".config"), GGS_BASE: base };

  const out = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", installDir, "--write"], env);
  assert.equal(out.status, 0, out.stdout + out.stderr);
  assert.match(out.stdout, /Checked: the helper answers/);

  const cfg = JSON.parse(fs.readFileSync(path.join(game, ".cursor/mcp.json"), "utf8"));
  const entry = cfg.mcpServers["ghost-game-skills"];
  assert.equal(entry.command, "node");
  assert.equal(entry.args[0], path.join(installDir, "mcp/server.mjs"));
  assert.deepEqual(entry.args.slice(1), ["--game", game]);

  // The downloaded copy must run on its own and read its skills.
  const reply = spawnSync(process.execPath, [entry.args[0], "--game", game], {
    input: '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_skills","arguments":{"words":"feel"}}}\n',
    encoding: "utf8",
  });
  assert.equal(reply.status, 0, reply.stderr);
  assert.match(reply.stdout, /feel-tricks/);

  // --pin: exactly that version, also when the website has a newer one; nothing else gets through
  const oldest = JSON.parse(fs.readFileSync(path.join(root, "v/index.json"), "utf8"))[0].version, pinned = path.join(tmp, "pinned");
  const get = (version) => runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", pinned, "--pin", version], env);
  const one = await get(oldest);
  assert.equal(one.status, 0, one.stdout + one.stderr);
  const want = JSON.parse(fs.readFileSync(path.join(root, "v", oldest, "site/files.json"), "utf8")).files;
  for (const f of want) assert.equal(crypto.createHash("sha256").update(fs.readFileSync(path.join(pinned, f.path))).digest("hex"), f.sha256, f.path);
  const none = await get("0".repeat(64)); assert.equal(none.status, 1); assert.match(none.stderr, /There is no version 0{64} on the website/);
  assert.match((await get("latest")).stderr, /Say the version after --pin/);
  tamper = true;
  const false_ = await get(oldest); assert.equal(false_.status, 1); assert.match(false_.stderr, /is not version/);
  tamper = false;

  // A download with a broken checksum must stop and leave the app config and old copy untouched.
  corrupt = true;
  const before = fs.readFileSync(path.join(game, ".cursor/mcp.json"), "utf8");
  const bad = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", installDir, "--write"], env);
  assert.equal(bad.status, 1, "a bad checksum must fail");
  assert.match(bad.stderr, /checksum mismatch/);
  assert.equal(fs.readFileSync(path.join(game, ".cursor/mcp.json"), "utf8"), before, "config must not change on a failed download");
  assert.ok(fs.existsSync(path.join(installDir, "mcp/server.mjs")), "the earlier good install must survive a failed update");

  // 1) --dir pointing to a folder holding the user's own files must stop and erase nothing.
  corrupt = false;
  const userDir = path.join(tmp, "my-precious-stuff");
  fs.mkdirSync(userDir);
  fs.writeFileSync(path.join(userDir, "notes.txt"), "do not delete me");
  const refused1 = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", userDir, "--write"], env);
  assert.equal(refused1.status, 1, "must refuse a non-empty user folder");
  assert.equal(fs.readFileSync(path.join(userDir, "notes.txt"), "utf8"), "do not delete me");
  assert.ok(!fs.existsSync(path.join(userDir, "mcp/server.mjs")), "must not write into a user folder");

  // 2) --dir that IS or CONTAINS the game folder must stop and change nothing.
  const refused2 = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", game, "--write"], env);
  assert.equal(refused2.status, 1, "must refuse --dir equal to the game folder");
  assert.ok(fs.existsSync(path.join(game, "project.godot")), "project.godot must survive");
  const refused3 = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", tmp, "--write"], env);
  assert.equal(refused3.status, 1, "must refuse --dir that holds the game folder");
  assert.ok(fs.existsSync(path.join(game, "project.godot")), "project.godot must survive a parent --dir");

  // 2b) Symlink bypass: a link to the game folder (or inside it) must be refused.
  const linkToGame = path.join(tmp, "link-to-game");
  fs.symlinkSync(game, linkToGame, "dir");
  const refusedLink1 = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", linkToGame, "--write"], env);
  assert.equal(refusedLink1.status, 1, "must refuse --dir that is a symlink to the game folder");
  const linkForGame = path.join(tmp, "link-for-game");
  fs.symlinkSync(game, linkForGame, "dir");
  // --game given via a symlink, --dir set to the real folder: must still be caught by realpath comparison.
  const refusedLink3 = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", linkForGame, "--dir", game, "--write"], env);
  assert.equal(refusedLink3.status, 1, "must refuse --dir equal to realpath of a symlinked --game");
  assert.ok(fs.existsSync(path.join(game, "project.godot")), "game files must survive symlink attacks");

  // 3) Re-running over our OWN earlier install (it has our marker) must work.
  const again = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", installDir, "--write"], env);
  assert.equal(again.status, 0, "reinstalling over our own marked folder must work: " + again.stderr);

  // 4) Ownership is per file: the installer only replaces or removes files it wrote itself and that are unchanged.
  const install = (dir) => runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--dir", dir, "--write"], env);
  const put = (file, text) => { fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, text); };
  const read = (file) => fs.readFileSync(file, "utf8");
  const sha = (text) => crypto.createHash("sha256").update(text).digest("hex");

  // 4a) A forged marker (the old token, or a JSON record that does not match the files) never gets anything replaced.
  for (const [name, marker] of [
    ["forged-token", "ghost-game-skills-install v1\n"],
    ["forged-json", JSON.stringify({ tool: "ghost-game-skills-install", files: { "mcp/server.mjs": [sha("something else")] } })],
  ]) {
    const forged = path.join(tmp, name);
    put(path.join(forged, ".ggs-install"), marker);
    put(path.join(forged, "mcp/server.mjs"), "// the user's own server");
    put(path.join(forged, "skills/mine/notes.md"), "my notes");
    const res = await install(forged);
    assert.equal(res.status, 1, `${name}: must refuse: ${res.stdout}${res.stderr}`);
    assert.equal(read(path.join(forged, "mcp/server.mjs")), "// the user's own server", name);
    assert.equal(read(path.join(forged, "skills/mine/notes.md")), "my notes", name);
    assert.deepEqual(fs.readdirSync(forged).sort(), [".ggs-install", "mcp", "skills"], `${name}: nothing added`);
  }

  // 4b) The user's own files and folders inside an earlier install survive an update.
  put(path.join(installDir, "skills/my-own-skill/SKILL.md"), "mine");
  put(path.join(installDir, "mcp/my-notes.txt"), "mine too");
  const update = await install(installDir);
  assert.equal(update.status, 0, update.stderr);
  assert.equal(read(path.join(installDir, "skills/my-own-skill/SKILL.md")), "mine");
  assert.equal(read(path.join(installDir, "mcp/my-notes.txt")), "mine too");

  // 4c) An installed file the user edited is not overwritten: stop and say which one.
  const edited = path.join(installDir, "AGENTS.md");
  const original = read(edited);
  fs.writeFileSync(edited, "my own edit");
  const stopped = await install(installDir);
  assert.equal(stopped.status, 1, "must not overwrite an edited file");
  assert.match(stopped.stderr, /AGENTS\.md/);
  assert.equal(read(edited), "my own edit");
  fs.writeFileSync(edited, original);

  // 4d) A link inside the install that leads elsewhere is never written through.
  const elsewhere = path.join(tmp, "elsewhere");
  fs.cpSync(path.join(installDir, "skills"), elsewhere, { recursive: true });
  put(path.join(elsewhere, "private.txt"), "private");
  fs.renameSync(path.join(installDir, "skills"), path.join(tmp, "skills-aside"));
  fs.symlinkSync(elsewhere, path.join(installDir, "skills"), "dir");
  const viaLink = await install(installDir);
  assert.equal(viaLink.status, 1, "must refuse to write through a link: " + viaLink.stdout);
  assert.equal(read(path.join(elsewhere, "private.txt")), "private");
  assert.ok(fs.lstatSync(path.join(installDir, "skills")).isSymbolicLink(), "the link stays");
  fs.unlinkSync(path.join(installDir, "skills"));
  fs.renameSync(path.join(tmp, "skills-aside"), path.join(installDir, "skills"));

  // 4e) A file an earlier version installed and this one no longer has is removed; a path outside the folder never is.
  const marker = JSON.parse(read(path.join(installDir, ".ggs-install")));
  put(path.join(installDir, "skills/gone-now/SKILL.md"), "old skill");
  put(path.join(tmp, "outside.txt"), "outside");
  marker.files["skills/gone-now/SKILL.md"] = [sha("old skill")];
  marker.files["../outside.txt"] = [sha("outside")];
  fs.writeFileSync(path.join(installDir, ".ggs-install"), JSON.stringify(marker));
  const cleaned = await install(installDir);
  assert.equal(cleaned.status, 0, cleaned.stderr);
  assert.ok(!fs.existsSync(path.join(installDir, "skills/gone-now")), "stale installed file is removed");
  assert.equal(read(path.join(tmp, "outside.txt")), "outside");

  // 4f) --dir without a folder, and a link that points at the user's own folder.
  const bare = await runNode([path.join(root, "mcp/install.mjs"), "cursor", "--game", game, "--write", "--dir"], env);
  assert.equal(bare.status, 1, "--dir without a folder must stop, not fall back to another folder");
  const linkToUser = path.join(tmp, "link-to-user");
  fs.symlinkSync(userDir, linkToUser, "dir");
  assert.equal((await install(linkToUser)).status, 1);
  assert.deepEqual(fs.readdirSync(userDir), ["notes.txt"]);

  fs.rmSync(tmp, { recursive: true, force: true });
  console.log("PASS: install.mjs downloads, verifies checksums, connects an app, and refuses a bad download");
} finally {
  server.closeAllConnections?.();
  server.close();
}
