// node scripts/look-at-ui-test.mjs: the script of menus-with-taste finds planted faults and is silent about a sound page.
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("../skills/5-design-and-feel/menus-with-taste/scripts/look_at_ui.mjs", import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "look-ui-"));
const page = (name, css, body) => { const f = path.join(tmp, name); fs.writeFileSync(f, `<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0;font:18px sans-serif;background:#102028;color:#fff}${css}</style>${body}`); return f; };
const look = (file, ...more) => new Promise((done) => {
  const child = spawn(process.execPath, [script, file, `${file}-out`, ...more]); let text = "";
  child.stdout.on("data", (d) => (text += d)); child.stderr.on("data", (d) => (text += d));
  child.on("close", (status) => done({ status, text }));
});
const bad = page("bad.html", "p{color:#2a3a42;font-family:Nosuchfont,serif}small{font-size:9px}button{height:20px;width:30px;transition:all .3s;outline:0!important}.w{width:2000px}@keyframes a{to{transform:translateX(9px)}}i{display:block;animation:a 1s infinite;width:9px;height:9px}", "<p>hidden words</p><small>tiny words</small><button>Go</button><button></button><div class=w>x</div><i></i>");
const good = page("good.html", "h1{font-size:48px}button{display:block;min-height:48px;width:200px;font:18px sans-serif;background:#ffcf6b;color:#102028;border:0}button+button{background:none;color:#fff}:focus-visible{outline:3px solid #fff}", "<h1>Name</h1><button>Continue</button><button>Settings</button>");
const far = page("far.html", ":focus-visible{outline:3px solid #fff}a{display:inline-block;min-height:48px;padding:0 20px}", "<h1>Name</h1><div style='height:3000px'></div><a href='#x'>Play</a>");
const panel = page("panel.html", ":focus-visible{outline:3px solid #fff}button{min-height:48px;width:200px;background:#ffcf6b;color:#102028}dialog{width:300px;font:20px sans-serif;background:#fff;color:#102028}p{color:#1c2c34}", "<p style='position:absolute;top:300px'>under the panel</p><button aria-label=Pause onclick='d.showModal()'>II</button><dialog id=d style='margin:200px auto;height:300px'>Resting</dialog>");
const [b, g, f, o, no] = await Promise.all([look(bad), look(good), look(far, "--long"), look(panel, "--click", "Pause", "--sizes", "390x844"), look(good, "--click", "Nowhere", "--sizes", "390x844")]);
if (/Needs playwright/.test(b.text)) { console.log("NOT CHECKED: playwright is not on this computer"); process.exit(0); }
for (const want of [/"hidden words" is hard to read/, /"tiny words" is 9 px/, /"Go" is 30 x 20/, /a control has no name/, /px wider than the screen/, /"Go" does not show that the keyboard/, /transition: all/, /1 things keep moving/]) assert.match(b.text, want);
assert.match(b.text, /the letters "Nosuchfont" are not here/);
assert.equal(b.status, 1);
assert.match(g.text, /^0 to mend/m, g.text);
assert.equal(g.status, 0);
assert.match(f.text, /no button on the first screen/);
assert.equal(o.status, 0, o.text); // a symbol button is found, words under the open panel do not count
assert.match(no.text, /nothing called "Nowhere" can be pressed/); assert.equal(no.status, 1);
assert.ok(fs.statSync(`${good}-out/sheet.png`).size > 5000);
// letters with their licence, from npm
const getter = path.join(path.dirname(script), "get_font.mjs"), get = (...a) => spawnSync(process.execPath, [getter, ...a], { encoding: "utf8" });
const font = get(path.join(tmp, "fonts"), "Limelight", "Federo");
if (/npm could not get/.test(font.stdout)) console.log("NOT CHECKED: get_font.mjs, npm is not reachable");
else {
  assert.equal(font.status, 0, font.stdout);
  assert.match(fs.readFileSync(path.join(tmp, "fonts/LICENSE-limelight.txt"), "utf8"), /SIL Open Font License/i);
  assert.equal(fs.readFileSync(path.join(tmp, "fonts/fonts.css"), "utf8").match(/@font-face/g).length, 2);
  assert.match(get(path.join(tmp, "fonts"), "Nosuchfont Atall").stdout, /There is no free font/);
  const lettered = page("lettered.html", "h1{font:48px Limelight}", "<link rel=stylesheet href=fonts/fonts.css><h1>Quiet Floor</h1>");
  assert.doesNotMatch((await look(lettered, "--sizes", "390x844")).text, /are not here/);
}
fs.rmSync(tmp, { recursive: true });
console.log("PASS: look_at_ui.mjs finds 10 planted faults and is silent about a sound menu, and get_font.mjs brings letters with their licence");
