// Start a new game from a starter, ready to change and already passing its checks.
//   node tools/new-game.mjs --from platformer --name cave-run --title "Cave Run"            (a folder in this repo)
//   node tools/new-game.mjs --from match3 --name gem-rush --title "Gem Rush" --repo ../gem-rush   (a new repository)
// It copies the starter folder, gives the game its own title, manifest name and save slots (two games on one site
// must not share a best score or a mute setting), copies the starter's bot, and adds the game to CI. With --repo it
// writes a whole repository: the game folder, the checks, the tools, CI and AGENTS.md. Then: edit the rules, the
// level or waves, SONG and icons/icon.svg, and run the three checks.
import { cp, readFile, writeFile, mkdir, readdir, access } from "node:fs/promises";
import path from "node:path";

const arg = (k) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : null; };
const FROM = arg("from"), NAME = arg("name"), TITLE = arg("title"), REPO = arg("repo");
const ROOT = path.resolve(".");
const fail = (m) => { console.error(`new-game: ${m}`); process.exit(2); };
if (!FROM || !NAME || !TITLE) fail('needs --from <starter> --name <folder-name> --title "Title" [--repo <dir>]');
if (!/^[a-z0-9][a-z0-9-]*$/.test(NAME)) fail("--name must be lower-case letters, digits and dashes");
const meta = JSON.parse(await readFile(path.join(ROOT, FROM, "ghost.json"), "utf8").catch(() => fail(`no starter "${FROM}" (a folder with ghost.json)`)));
const exists = (p) => access(p).then(() => true, () => false);
const target = REPO ? path.resolve(REPO) : ROOT;
const dir = path.join(target, NAME);
if (await exists(dir)) fail(`${dir} already exists`);

await mkdir(target, { recursive: true });
await cp(path.join(ROOT, FROM), dir, { recursive: true });
const slug = NAME;
const edit = async (file, f) => { const p = path.join(dir, file); await writeFile(p, f(await readFile(p, "utf8"))); };
const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
await edit("index.html", (s) => s.replace(/<title>[^<]*<\/title>/, `<title>${esc(TITLE)}</title>`).replace(/(<h1 id="t">)[^<]*(<\/h1>)/, `$1${esc(TITLE)}$2`));
// Every save slot is renamed: "<slug>-...-v1" keys, and a starter that builds them from one SLUG constant.
await edit("src/main.js", (s) => s.split(`"${meta.slug}-`).join(`"${slug}-`).split(`SLUG = "${meta.slug}"`).join(`SLUG = "${slug}"`));
await edit("manifest.webmanifest", (s) => JSON.stringify({ ...JSON.parse(s), name: TITLE, short_name: TITLE.slice(0, 12) }, null, 2) + "\n");
await writeFile(path.join(dir, "ghost.json"), JSON.stringify({ ...meta, bot: NAME, slug, from: FROM }, null, 2) + "\n");
await writeFile(path.join(dir, "PRODUCT.md"), `# ${TITLE}\n\nStarted from \`${FROM}\` (${meta.genre}). Fill this in before changing the rules.\n\n` +
  "- **The game in one line:**\n- **What makes it its own game (the twist):**\n- **The core loop (what the player repeats):**\n" +
  "- **How a run ends (win and lose):**\n- **The look (art-styles) and the music's mood:**\n- **What is saved:**\n");

// The checks and tools travel with the game; its bot starts as the starter's bot.
const copyIfMissing = async (rel) => { const to = path.join(target, rel); if (!(await exists(to))) { await mkdir(path.dirname(to), { recursive: true }); await cp(path.join(ROOT, rel), to, { recursive: true }); } };
await mkdir(path.join(target, "tests", "bots"), { recursive: true });
await cp(path.join(ROOT, "tests", "bots", `${meta.bot}.js`), path.join(target, "tests", "bots", `${NAME}.js`));
if (REPO) {
  for (const rel of ["tests/lib.mjs", "tests/contract.check.mjs", "tests/genre.check.mjs", "tests/publish.check.mjs", "tests/quality.check.mjs",
    "tools/icons.mjs", "tools/package.mjs", "tools/new-game.mjs", ".github/workflows/checks.yml", ".github/workflows/ghost-screenshots.yml", ".github/workflows/workflow-security.yml", ".github/dependabot.yml", "AGENTS.md", "CLAUDE.md", "LICENSE"]) await copyIfMissing(rel);
  await writeFile(path.join(target, ".gitignore"), "node_modules/\ntest-results/\ndist/\n");
  await writeFile(path.join(target, "README.md"), `# ${TITLE}\n\nA browser game in \`${NAME}/\`, started from ghost-game-template-2d \`${FROM}\`. ` +
    "Read AGENTS.md. Checks:\n\n```sh\n" + `npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1 phaser@4.2.1 littlejsengine@1.31.2\n` +
    `node tests/contract.check.mjs ${NAME}\nnode tests/genre.check.mjs ${NAME}\nnode tests/publish.check.mjs ${NAME}\nnode tests/quality.check.mjs ${NAME}\n` + "```\n");
  await writeFile(path.join(target, "index.html"), `<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=${NAME}/"><title>${esc(TITLE)}</title><a href="${NAME}/">${esc(TITLE)}</a>\n`);
}
// CI: the game joins the matrix (a new repository gets only this game).
const ci = path.join(target, ".github", "workflows", "checks.yml");
if (await exists(ci)) {
  const y = await readFile(ci, "utf8");
  const m = y.match(/starter: \[([^\]]*)\]/);
  let out = m ? y.replace(m[0], `starter: [${REPO ? NAME : [...m[1].split(",").map((s) => s.trim()).filter(Boolean), NAME].join(", ")}]`) : y;
  // A new repository has none of the starters, so the jobs that make games from them and compare them go.
  if (REPO) out = out.replace(/\n  # A new game made with tools\/new-game\.mjs[\s\S]*?(?=\n  # |$)/, "\n").replace(/\n  # The starters' shared files[\s\S]*?(?=\n  # |$)/, "\n");
  await writeFile(ci, out);
}
const files = (await readdir(dir, { recursive: true })).length;
console.log(`${path.relative(process.cwd(), dir) || dir}: "${TITLE}" from ${FROM} (${meta.genre}), ${files} files; save slots ${slug}-save-v1 / ${slug}-sound-v1; bot tests/bots/${NAME}.js`);
console.log(`Next: fill in ${NAME}/PRODUCT.md, change the rules, SONG and icons/icon.svg (node tools/icons.mjs ${NAME}), then run the checks.`);
