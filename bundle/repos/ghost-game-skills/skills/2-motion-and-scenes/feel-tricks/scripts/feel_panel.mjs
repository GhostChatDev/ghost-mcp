// Turn the numbers of a browser game while it runs: sliders over the picture, before and after on one key. No library, any engine.
//   export const FEEL = { speed: 220, jump: 560, gravity: 1400, shake: true };      all numbers of the feel in one object, and the game reads FEEL.speed each time
//   if (location.search.includes("tune")) (await import("./feel_panel.mjs")).panel(FEEL);      then open the game with ?tune
// F2 or three fingers: open and shut. F3 or "Before": the old numbers, again: yours. "Keep" remembers them in this browser. "Copy" gives the lines for your file.
// More than one object: panel({ hero: HERO, camera: CAMERA }). An own range: panel(FEEL, { range: { speed: [0, 900, 10] } }).

export function panel(numbers, { range = {}, name = "feel-panel", open = true } = {}) {
  const groups = Object.values(numbers).every((v) => v && typeof v === "object") ? numbers : { Feel: numbers }, knobs = [], box = document.createElement("div"), root = box.attachShadow({ mode: "open" }); let before = false;
  root.innerHTML = `<style>:host{all:initial;position:fixed;inset:0 0 0 auto;width:min(300px,80vw);z-index:2147483000;font:14px system-ui;color:#fff}:host([hidden]){display:none}
section{box-sizing:border-box;height:100%;overflow:auto;padding:12px;background:#171a26ee;border-radius:14px 0 0 14px;touch-action:pan-y}nav{display:flex;flex-wrap:wrap;gap:6px}
button{font:inherit;min-height:44px;padding:0 12px;border:0;border-radius:8px;background:#4a526e;color:#fff}button:hover{background:#626c90}button[aria-pressed=true]{background:#8a6a24}b{display:block;margin:14px 0 4px;font-size:17px;color:#ffcf6b}
label{display:block;margin-top:8px}label.new{color:#ffcf6b}input{display:block;box-sizing:border-box;width:100%;height:34px;margin:0;accent-color:#ffcf6b}input[type=checkbox]{width:34px}p{min-height:1.3em;margin:8px 0 0;color:#ffcf6b;white-space:pre-wrap;user-select:text}</style><section><nav></nav><p role="status"></p></section>`;
  const nav = root.querySelector("nav"), told = root.querySelector("p"), list = root.querySelector("section"), tell = (t) => { told.textContent = t; };
  const short = (v) => typeof v === "number" ? String(+v.toPrecision(4)) : String(v), changed = () => knobs.filter((k) => k.now !== k.old);
  const paint = (k) => { const own = k.now !== k.old; k.text.textContent = `${k.key}   ${short(k.now)}${own ? `   (was ${short(k.old)})` : ""}`; k.label.className = own ? "new" : ""; if (typeof k.old === "boolean") k.input.checked = k.now; else { if (k.now > +k.input.max) k.input.max = k.now; if (k.now < +k.input.min) k.input.min = k.now; k.input.value = k.now; } };
  const turn = (k, v) => { k.now = v; if (before) swap(); k.group[k.key] = v; paint(k); };
  function swap() { before = !before; for (const k of knobs) k.group[k.key] = before ? k.old : k.now; first.setAttribute("aria-pressed", before); tell(before ? "BEFORE: the old numbers. F3 for yours" : "Yours"); }
  const lines = () => Object.entries(groups).map(([n, g]) => { const c = changed().filter((k) => k.group === g); return c.length ? `// ${n}\n${c.map((k) => `${k.key}: ${short(k.now)}, // was ${short(k.old)}`).join("\n")}` : ""; }).filter(Boolean).join("\n");
  const keep = () => { try { localStorage.setItem(name, JSON.stringify(Object.fromEntries(changed().map((k) => [k.id, k.now])))); tell(`${changed().length} numbers kept in this browser`); } catch { tell("This browser keeps nothing (private window)"); } };
  const copy = async () => { const t = lines(); if (!t) return tell("Nothing is changed"); try { await navigator.clipboard.writeText(t); tell(`Copied. Put it into your file:\n${t}`); } catch { tell(`Put it into your file:\n${t}`); } };
  const button = (t, f) => { const b = document.createElement("button"); b.textContent = t; b.tabIndex = -1; b.onclick = f; nav.append(b); return b; }, first = button("Before (F3)", swap); button("Keep", keep); button("Copy", copy); button("Shut (F2)", () => { box.hidden = true; });
  for (const [title, group] of Object.entries(groups)) { const h = document.createElement("b"); h.textContent = title; list.append(h);
    for (const [key, v] of Object.entries(group)) { if (typeof v !== "boolean" && !Number.isFinite(v)) continue; const k = { group, key, id: `${title}.${key}`, old: v, now: v, label: document.createElement("label"), text: document.createElement("span"), input: document.createElement("input") };
      k.input.tabIndex = -1; if (typeof v === "boolean") { k.input.type = "checkbox"; k.input.onchange = () => turn(k, k.input.checked); } else { const far = Math.max(Math.abs(v) * 3, 1), [lo, hi, step] = range[key] ?? [v < 0 ? -far : 0, v < 0 ? 0 : far, Number.isInteger(v) && Math.abs(v) >= 3 ? 1 : far / 300]; Object.assign(k.input, { type: "range", min: lo, max: hi, step }); k.input.oninput = () => turn(k, +(+k.input.value).toPrecision(6)); }
      k.input.onpointerup = () => k.input.blur(); k.label.append(k.text, k.input); list.append(k.label); knobs.push(k); paint(k); } }
  if (!Object.values(groups).every((g) => !Object.isFrozen(g))) tell("This object is frozen (Object.freeze): it cannot be turned");
  try { const was = JSON.parse(localStorage.getItem(name) ?? "{}"); for (const k of knobs) if (typeof was[k.id] === typeof k.old) turn(k, was[k.id]); } catch { /* nothing kept */ }
  const keys = (e) => { if (e.code !== "F2" && e.code !== "F3") return; e.preventDefault(); if (e.repeat) return; if (e.code === "F2") box.hidden = !box.hidden; else swap(); }, fingers = (e) => { if (e.touches.length === 3) box.hidden = !box.hidden; };
  for (const t of ["pointerdown", "pointerup", "pointermove", "mousedown", "mouseup", "click", "touchstart", "touchend", "wheel"]) box.addEventListener(t, (e) => e.stopPropagation()); // a slider is no blow in the game
  addEventListener("keydown", keys, true); addEventListener("touchstart", fingers, { passive: true }); box.hidden = !open; document.body.append(box);
  return { swap, keep, lines, get open() { return !box.hidden; }, close() { removeEventListener("keydown", keys, true); removeEventListener("touchstart", fingers); box.remove(); } };
}
