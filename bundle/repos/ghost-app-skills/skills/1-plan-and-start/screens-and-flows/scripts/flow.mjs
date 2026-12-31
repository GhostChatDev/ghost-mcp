// Draws the screens of an app from a small JSON file as one SVG and finds dead ends. Plain Node 22, no packages.
//   node flow.mjs demo OUT_FOLDER          writes a good and a broken example, and checks itself
//   node flow.mjs FLOW.json OUT.svg        draws yours; exit 1 when there are faults
//
// { "app": "...", "start": "home", "goal": "booked", "max_taps": 4,
//   "menu": ["home", "repairs"],              screens in the menu that is always there
//   "from_message": ["repair"],               screens people open straight from an email or a shared link
//   "screens": { "home": { "title": "Home", "kind": "plain", "go": { "Book a repair": "pick" } } } }
// kind: plain (only words and buttons), data (loads something), form (sends something), done (a result)
// states: { "empty": { "say": "No repairs yet", "go": { "Book a repair": "pick" } } }
// A button leads to a screen's name, or to "back", "again" (same screen, try again) or "outside" (phone, mail, other site).
// "menu": false in a screen hides the menu there.
import { readFileSync, realpathSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const NEEDS = { plain: [], done: [], data: ["loading", "empty", "error", "denied", "full"], form: ["sending", "error", "denied"] };
const STUCK = ["empty", "error", "denied"]; // states in which a person needs a button
const SPECIAL = ["back", "again", "outside"];
const VAGUE = /^(ok|okay|submit|yes|no|go|next|continue|click here|here|more|proceed|confirm|done)$/i;
const has = (o, k) => Object.hasOwn(o ?? {}, k);

export function check(flow) {
  const s = flow.screens ?? {}, names = Object.keys(s), faults = [], look = [];
  const menu = flow.menu ?? [], doors = [flow.start, ...(flow.from_message ?? [])];
  for (const [word, list] of [["start", [flow.start]], ["goal", [flow.goal]], ["menu", menu], ["from_message", flow.from_message ?? []]])
    for (const n of list) if (!has(s, n)) faults.push(`${word}: there is no screen "${n}"`);
  const main = {}, all = {}; // main: the normal buttons and the menu; all: also the buttons of states, and "back"
  for (const n of names) {
    const withMenu = s[n].menu === false ? [] : menu.filter((m) => m !== n && has(s, m));
    main[n] = [...Object.values(s[n].go ?? {}), ...withMenu].filter((t) => has(s, t));
    all[n] = [...main[n], ...Object.values(s[n].states ?? {}).flatMap((x) => Object.values(x.go ?? {})).filter((t) => has(s, t))];
  }
  for (const n of names) {
    const { kind = "plain", states = {}, go = {} } = s[n];
    if (!has(NEEDS, kind)) { faults.push(`${n}: kind "${kind}" is not plain, data, form or done`); continue; }
    for (const st of NEEDS[kind]) if (!has(states, st)) faults.push(`${n}: the state "${st}" is missing`);
    for (const [st, x] of Object.entries(states)) {
      if (!x.say?.trim()) faults.push(`${n}, ${st}: no words for the person`);
      if (/something went wrong|an error occurred|oops/i.test(x.say ?? "")) look.push(`${n}, ${st}: "${x.say}" does not say what happened or what to do`);
      if (STUCK.includes(st) && !Object.keys(x.go ?? {}).length) faults.push(`${n}, ${st}: dead end, no button leads out`);
    }
    for (const [where, set] of [[n, go], ...Object.entries(states).map(([k, x]) => [`${n}, ${k}`, x.go ?? {}])])
      for (const [word, to] of Object.entries(set)) {
        if (!has(s, to) && !SPECIAL.includes(to)) faults.push(`${where}: "${word}" leads to "${to}", which is not there`);
        if (VAGUE.test(word.trim())) look.push(`${where}: the button "${word}" does not say what happens`);
      }
    if (!Object.keys(go).length) main[n].length ? look.push(`${n}: only the menu leads on`) : faults.push(`${n}: dead end, no button and no menu`);
    if (Object.keys(go).length > 6) look.push(`${n}: ${Object.keys(go).length} buttons, which one matters?`);
  }
  if (menu.length > 5) look.push(`the menu has ${menu.length} places, a phone has room for 5`);
  const walk = (from, next) => { // breadth first: how many taps to each screen, and from where
    const seen = new Map(from.filter((n) => has(s, n)).map((n) => [n, { taps: 0, by: null }]));
    for (const n of seen.keys()) for (const t of next(n)) if (!seen.has(t)) seen.set(t, { taps: seen.get(n).taps + 1, by: n });
    return seen;
  };
  const place = walk([flow.start], (n) => all[n]);
  for (const [n, p] of walk(doors, (d) => all[d])) if (!place.has(n)) place.set(n, p);
  for (const n of names) if (!place.has(n)) faults.push(`${n}: nobody gets here, no button leads to it`);
  for (const n of names) if (Object.values(s[n].go ?? {}).includes("back")) all[n].push(...names.filter((p) => p !== n && all[p].includes(n)));
  const home = walk([flow.start, flow.goal], (n) => names.filter((p) => all[p].includes(n)));
  for (const n of names) if (!home.has(n) && Object.keys(s[n].go ?? {}).length) faults.push(`${n}: trap, no way from here to the start or the goal`);
  const first = walk([flow.start], (n) => main[n]), path = [];
  if (has(s, flow.goal)) {
    if (!first.has(flow.goal)) faults.push(`the goal "${flow.goal}" cannot be reached from "${flow.start}"`);
    else {
      for (let n = flow.goal; n; n = first.get(n).by) path.unshift(n);
      const max = flow.max_taps ?? 4;
      if (path.length - 1 > max) faults.push(`${path.length - 1} taps to the goal, wanted ${max} or fewer`);
    }
  }
  return { faults, look, path, taps: path.length ? path.length - 1 : null, place };
}

export function draw(flow, r = check(flow)) {
  const s = flow.screens, W = 270, GAP = 100, PAD = 40, TOP = 116;
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const cut = (t, n) => ([...String(t)].length > n ? [...String(t)].slice(0, n - 1).join("") + "…" : String(t));
  const text = (x, y, t, size, fill, more = "") => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${more}>${esc(t)}</text>`;
  const depth = (n) => r.place.get(n)?.taps ?? Math.max(0, ...[...r.place.values()].map((p) => p.taps)) + 1;
  const cols = [];
  for (const n of Object.keys(s)) (cols[depth(n)] ??= []).push(n);
  const boxes = {};
  cols.forEach((col, c) => { // a column has the screens that need the same number of taps
    const by = (n) => { const p = cols[c - 1]?.filter((q) => Object.values(s[q].go ?? {}).includes(n)).map((q) => boxes[q].y); return p?.length ? Math.min(...p) : 1e6; };
    if (c) col.sort((a, b) => by(a) - by(b));
    let y = TOP;
    for (const n of col) {
      const rows = [], put = (word, to, st) => rows.push({ word, to, st, arrow: has(s, to) && depth(to) === c + 1 && (!st || r.place.get(to)?.by === n) });
      for (const [w, t] of Object.entries(s[n].go ?? {})) put(w, t);
      for (const [st, x] of Object.entries(s[n].states ?? {})) for (const [w, t] of Object.entries(x.go ?? {})) put(w, t, st);
      const chips = [...new Set([...(NEEDS[s[n].kind ?? "plain"] ?? []), ...Object.keys(s[n].states ?? {})])];
      let h = 46 + (chips.length ? 28 : 0);
      for (const row of rows) { row.dy = h; h += row.arrow ? 26 : 40; }
      boxes[n] = { x: PAD + c * (W + GAP), y, h: h + 10, rows, chips };
      y += h + 10 + 30;
    }
  });
  const lines = [], out = [], bad = (n) => r.faults.some((f) => f.startsWith(`${n}:`) || f.startsWith(`${n},`));
  for (const [n, b] of Object.entries(boxes)) {
    const inPath = r.path.includes(n), x = b.x;
    out.push(`<rect x="${x}" y="${b.y}" width="${W}" height="${b.h}" rx="12" fill="#fff" stroke="${bad(n) ? "#b3261e" : inPath ? "#0b6b58" : "#aab4b1"}" stroke-width="${bad(n) || inPath ? 2.5 : 1.2}"/>`);
    const tag = (flow.menu ?? []).includes(n) ? "in menu" : (flow.from_message ?? []).includes(n) ? "from a message" : "";
    out.push(text(x + 14, b.y + 28, cut(s[n].title ?? n, tag ? 17 : 26), 16, "#14211e", 'font-weight="700"'));
    if (tag) out.push(text(x + W - 14, b.y + 27, tag, 11, "#4c5b57", 'text-anchor="end"'));
    let cx = x + 12;
    for (const st of b.chips) {
      const there = has(s[n].states, st) && !r.faults.some((f) => f.startsWith(`${n}, ${st}:`)), w = st.length * 6.1 + 12;
      out.push(`<rect x="${cx}" y="${b.y + 41}" width="${w}" height="20" rx="10" fill="${there ? "#e2efeb" : "#fff"}" stroke="${there ? "#e2efeb" : "#b3261e"}" ${there ? "" : 'stroke-dasharray="3 2"'}/>`);
      out.push(text(cx + w / 2, b.y + 55, st, 11, there ? "#0b4d40" : "#b3261e", 'text-anchor="middle"'));
      cx += w + 4;
    }
    for (const row of b.rows) {
      const y = b.y + row.dy + 17, wrong = !has(s, row.to) && !SPECIAL.includes(row.to);
      out.push(text(x + 14, y, cut(row.st ? `${row.st}: ${row.word}` : row.word, 36), 13, wrong ? "#b3261e" : row.st ? "#4c5b57" : "#14211e", row.st ? "" : 'font-weight="600"'));
      const where = { __proto__: null, back: "goes back", again: "tries again", outside: "leaves the app" }[row.to] ?? (wrong ? `to ${row.to}: not there` : `to ${s[row.to].title ?? row.to}`);
      if (!row.arrow) { out.push(text(x + 14, y + 15, cut(where, 40), 11, wrong ? "#b3261e" : "#4c5b57")); continue; }
      const t = boxes[row.to], x1 = x + W, x2 = t.x - 4, y2 = t.y + 23;
      const strong = inPath && r.path[r.path.indexOf(n) + 1] === row.to && !row.st;
      lines.push(`<path d="M${x1} ${y - 4} C${x1 + 50} ${y - 4} ${x2 - 50} ${y2} ${x2} ${y2}" fill="none" stroke="${strong ? "#0b6b58" : "#8a9693"}" stroke-width="${strong ? 3 : 1.5}" marker-end="url(#${strong ? "b" : "a"})"/>`);
    }
  }
  const all = Object.values(boxes), wide = Math.max(760, ...all.map((b) => b.x + W + PAD)), low = Math.max(TOP, ...all.map((b) => b.y + b.h));
  const notes = [...r.faults.map((f) => ["#b3261e", `Fault: ${f}`]), ...r.look.map((f) => ["#7a5200", `Look: ${f}`])];
  if (!notes.length) notes.push(["#0b6b58", "No faults found."]);
  const high = low + 50 + notes.length * 22 + 20;
  const way = r.path.length ? `${r.taps} ${r.taps === 1 ? "tap" : "taps"}: ${r.path.map((n) => s[n].title ?? n).join(", ")}` : "No way from the start to the goal";
  const head = (id, c) => `<marker id="${id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="${id === "b" ? 5 : 8}" markerHeight="${id === "b" ? 5 : 8}" orient="auto"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${wide}" height="${high}" viewBox="0 0 ${wide} ${high}" font-family="system-ui, 'Segoe UI', Roboto, Arial, sans-serif" role="img" aria-label="${esc(flow.app ?? "App")}: ${esc(way)}">
<defs>${head("a", "#8a9693")}${head("b", "#0b6b58")}</defs><rect width="100%" height="100%" fill="#f4f7f6"/>
${text(PAD, 46, flow.app ?? "App", 24, "#14211e", 'font-weight="700"')}
${text(PAD, 72, way, 14, "#0b6b58", 'font-weight="600"')}
${lines.join("\n")}\n${out.join("\n")}
${notes.map(([c, t], i) => text(PAD, low + 50 + i * 22, t, 13, c)).join("\n")}\n</svg>\n`;
}

export function example() {
  const denied = { say: "Please sign in to see your repairs.", go: { "Sign in": "signin" } };
  return {
    app: "Bike repair desk", start: "home", goal: "booked", max_taps: 4, menu: ["home", "repairs", "help"], from_message: ["repair"],
    screens: {
      home: { title: "Home", kind: "plain", go: { "Book a repair": "when" } },
      when: { title: "Pick a day", kind: "data", go: { "Use this day": "details", "Back": "back" }, states: {
        loading: { say: "Looking for free days" }, empty: { say: "All days are taken for 3 weeks.", go: { "Call the shop": "outside" } },
        error: { say: "The days did not load. Check your connection.", go: { "Try again": "again" } },
        denied: { say: "Booking is closed for this account.", go: { "Call the shop": "outside" } }, full: { say: "3 weeks, free days first" } } },
      details: { title: "Your bike", kind: "form", menu: false, go: { "Book Tuesday 9:00": "booked", "Back": "back" }, states: {
        sending: { say: "Booking your repair" }, error: { say: "Someone took this time. Your words are kept.", go: { "Pick another day": "when" } }, denied: { say: "This phone number cannot book online.", go: { "Call the shop": "outside" } } } },
      booked: { title: "Booked", kind: "done", go: { "See my repair": "repair" } },
      repairs: { title: "My repairs", kind: "data", go: { "Open a repair": "repair" }, states: {
        loading: { say: "Loading your repairs" }, empty: { say: "No repairs yet.", go: { "Book a repair": "when" } },
        error: { say: "Your repairs did not load.", go: { "Try again": "again" } }, denied, full: { say: "20 at a time, newest first" } } },
      repair: { title: "One repair", kind: "data", go: { "Ask the shop": "outside", "All my repairs": "repairs" }, states: {
        loading: { say: "Loading the repair" }, empty: { say: "This repair was removed.", go: { "All my repairs": "repairs" } },
        error: { say: "The repair did not load.", go: { "Try again": "again" } }, denied, full: { say: "Long notes fold after 6 lines" } } },
      signin: { title: "Sign in", kind: "form", menu: false, go: { "Send me a code": "code", "Back": "back" }, states: {
        sending: { say: "Sending the code" }, error: { say: "This address is not complete.", go: { "Change the address": "again" } }, denied: { say: "Too many tries. Wait 10 minutes.", go: { "Call the shop": "outside" } } } },
      code: { title: "Type the code", kind: "form", menu: false, go: { "Sign in now": "repairs", "Back": "back" }, states: {
        sending: { say: "Checking the code" }, error: { say: "The code is wrong or old.", go: { "Send a new code": "signin" } }, denied: { say: "Too many tries. Wait 10 minutes.", go: { "Call the shop": "outside" } } } },
      help: { title: "Help", kind: "plain", go: { "Call the shop": "outside", "Book a repair": "when" } },
    },
  };
}

function demo(out) {
  mkdirSync(out, { recursive: true });
  const good = example(), bad = example();
  bad.app += ", broken on purpose";
  delete bad.screens.repairs.states.error; // 1 missing state
  delete bad.screens.repairs.states.empty.go; // 2 dead end in a state
  bad.screens.booked = { title: "Booked", kind: "done", menu: false }; // 3 dead end after the goal
  bad.screens.help.go["Read the prices"] = "prices"; // 4 leads to nothing
  bad.screens.settings = { title: "Settings", kind: "plain", go: { OK: "home" } }; // 5 nobody gets here, and a vague button
  bad.max_taps = 2; // 6 the way is too long
  const g = check(good), b = check(bad);
  for (const [n, f, r] of [["flow", good, g], ["broken", bad, b]]) {
    writeFileSync(join(out, `${n}.json`), JSON.stringify(f, null, 2) + "\n");
    writeFileSync(join(out, `${n}.svg`), draw(f, r));
  }
  const want = ['repairs: the state "error"', "repairs, empty: dead end", "booked: dead end", '"prices", which is not there', "settings: nobody gets here", "3 taps to the goal"];
  const wrong = want.filter((w) => !b.faults.some((f) => f.includes(w)));
  if (g.faults.length || g.look.length) wrong.push(`the good flow has faults: ${[...g.faults, ...g.look]}`);
  if (g.taps !== 3) wrong.push(`3 taps wanted, ${g.taps} counted`);
  if (b.faults.length !== want.length || b.look.length !== 1) wrong.push(`the broken flow should have 6 faults and 1 look: ${JSON.stringify(b.faults)} ${JSON.stringify(b.look)}`);
  console.log(wrong.length ? `WRONG\n${wrong.join("\n")}` : `OK: good flow, ${g.taps} taps and 0 faults; broken flow, all ${want.length} faults found. Look at ${join(out, "flow.svg")} and broken.svg`);
  return wrong.length ? 1 : 0;
}

if (process.argv[1] && import.meta.filename === realpathSync(process.argv[1])) {
  const [a, b] = process.argv.slice(2);
  if (!a || !b) { console.log("node flow.mjs demo OUT_FOLDER | node flow.mjs FLOW.json OUT.svg"); process.exit(2); }
  if (a === "demo") process.exit(demo(b));
  let flow;
  try { flow = JSON.parse(readFileSync(a, "utf8")); } catch (e) { console.log(e.code === "ENOENT" ? `There is no file ${a}` : `${a} cannot be read as JSON: ${e.message}`); process.exit(2); }
  const isObject = (x) => x !== null && typeof x === "object" && !Array.isArray(x), odd = !isObject(flow?.screens) || !Object.keys(flow.screens).length ? "it needs \"screens\": { \"home\": { ... } }"
    : Object.entries(flow.screens).map(([n, x]) => (isObject(x) && [x.go ?? {}, x.states ?? {}, ...Object.values(x.states ?? {}), ...Object.values(x.states ?? {}).map((y) => y?.go ?? {})].every(isObject) ? "" : `screen "${n}": the screen, its "go", its "states" and each state are objects { ... }`)).find(Boolean);
  if (odd || ![flow.menu ?? [], flow.from_message ?? []].every(Array.isArray)) { console.log(`${a}: ${odd || '"menu" and "from_message" are lists [ ... ]'}`); process.exit(2); }
  const r = check(flow);
  writeFileSync(b, draw(flow, r));
  for (const f of r.faults) console.log(`FAULT ${f}`);
  for (const f of r.look) console.log(`LOOK  ${f}`);
  console.log(`${Object.keys(flow.screens).length} screens, ${r.taps ?? "no"} ${r.taps === 1 ? "tap" : "taps"} to the goal, ${r.faults.length} faults: ${b}`);
  process.exit(r.faults.length ? 1 : 0);
}
