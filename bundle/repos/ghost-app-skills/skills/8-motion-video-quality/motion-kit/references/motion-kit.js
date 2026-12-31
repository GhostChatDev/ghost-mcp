// Motion kit, the script half. No library. Everything can be interrupted: a new movement starts where the old one is.
// import { openSheet, close, openDialog, changePage, moveList, leave, count, toast, swipeAway, shake, whenSlow } from "./motion-kit.js"

/** Stiffness pulls, damping brakes, mass 1. Damping under 2 * sqrt(stiffness) swings past the end. */
export const SPRINGS = {
  snappy: { stiffness: 520, damping: 42 },   // rows, returns: does not swing
  soft: { stiffness: 300, damping: 32 },     // sheets, dialogs: hardly swings
  bouncy: { stiffness: 380, damping: 19 },   // one small happy thing on a page
};
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Turns a spring into what the browser understands: { duration, easing: "linear(...)" }. velocity: ways per second at the start. */
export function spring({ stiffness, damping, mass = 1, velocity = 0 }) {
  const step = 1 / 1000, points = [0];
  let x = 0, v = velocity, t = 0;
  do {
    for (let i = 0; i < 4; i++) { v += ((stiffness * (1 - x) - damping * v) / mass) * step / 4; x += v * step / 4; }
    points.push(x); t += step;
  } while (t < 2 && (Math.abs(1 - x) > 0.002 || Math.abs(v) > 0.05));
  const n = Math.max(12, Math.min(40, Math.round(points.length / 12)));
  const list = Array.from({ length: n + 1 }, (_, i) => i === n ? 1 : Number(points[Math.round((i / n) * (points.length - 1))].toFixed(3)));
  const old = globalThis.CSS && !CSS.supports("transition-timing-function", "linear(0, 1)"); // a browser from before 2023: a plain curve
  return { duration: Math.round(t * 1000), easing: old ? "cubic-bezier(.2, .9, .3, 1)" : `linear(${list.join(", ")})` };
}

/** Moves one element from where it is now to { transform, opacity }. Resolves true when it arrived, false when something else took over. */
export async function go(el, to, how = spring(SPRINGS.snappy)) {
  const now = getComputedStyle(el), from = { transform: now.transform, opacity: now.opacity };
  halt(el);
  if (calm()) how = { duration: 100, easing: "linear" }, from.transform = to.transform ?? "none"; // a short fade is allowed, travelling is not
  const run = el.animate([from, { transform: "none", opacity: 1, ...to }], { ...how, fill: "both", id: "kit" });
  try { await run.finished; } catch { return false; }
  Object.assign(el.style, { transform: to.transform === "none" ? "" : to.transform ?? "", opacity: (to.opacity ?? 1) === 1 ? "" : to.opacity });
  run.cancel();
  return true;
}
function halt(el) { for (const a of el.getAnimations()) if (a.id === "kit" || a.animationName) a.cancel(); }

/** 4 A sheet from below. Drag it down on its .m-grip, press Escape or tap beside it to close. */
export function openSheet(sheet) {
  show(sheet, "translateY(100%)", { transform: "none" }, "translateY(100%)");
  const grip = sheet.querySelector(".m-grip");
  if (grip && !grip.dataset.ready) {
    grip.dataset.ready = "1";
    drag(grip, "y", {
      moves: sheet,
      move: (d) => { halt(sheet); sheet.style.transform = `translateY(${d > 0 ? d : d / 6}px)`; }, // upwards it resists
      end: (d, speed) => {
        const high = sheet.offsetHeight;
        if (d > high * 0.35 || (d > 20 && speed > 0.5)) close(sheet, (speed * 1000) / Math.max(1, high - d));
        else go(sheet, { transform: "none" }, spring(SPRINGS.soft));
      },
    });
  }
}
/** 5 A dialog in the middle, for a question that needs an answer. */
export const openDialog = (dialog) => show(dialog, "scale(.94)", { transform: "none", opacity: 1 }, "scale(.97)", 0);

function show(dialog, start, to, end, fade) {
  dialog.dataset.end = end;
  if (fade === 0) dialog.dataset.fade = "1";
  if (!dialog.open) {                                  // caught while closing: it turns round where it is
    Object.assign(dialog.style, { transform: calm() ? "" : start, opacity: fade === 0 || calm() ? 0 : "" });
    dialog.showModal();
  }
  dialog.offsetWidth;                                  // the backdrop needs one look at "closed" before it can fade
  dialog.classList.add("m-open");
  if (!dialog.dataset.wired) {
    dialog.dataset.wired = "1";
    dialog.addEventListener("cancel", (e) => { e.preventDefault(); close(dialog); });
    dialog.addEventListener("click", (e) => {          // a tap beside it
      if (e.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (e.clientY < r.top || e.clientY > r.bottom || e.clientX < r.left || e.clientX > r.right) close(dialog);
    });
  }
  return go(dialog, to, spring(SPRINGS.soft));
}
/** Closes a sheet or a dialog, also in the middle of opening. Focus goes back to where it was. */
export async function close(dialog, velocity = 0) {
  dialog.classList.remove("m-open");
  const fades = dialog.dataset.fade || calm();
  const how = velocity > 0 ? spring({ ...SPRINGS.snappy, velocity: Math.min(velocity, 20) }) : { duration: fades ? 140 : 200, easing: "cubic-bezier(.55, 0, .85, .3)" };
  if (await go(dialog, { transform: calm() ? "none" : dialog.dataset.end, opacity: fades ? 0 : 1 }, how)) {
    dialog.close(); dialog.style.transform = dialog.style.opacity = "";
    const box = dialog.querySelector(".m-toasts");     // a toast that came while it was open lives on in the page
    if (box) { document.body.append(box); box.showPopover?.(); }
  }
}

/** 6 Changes the page. update() puts the new one there. Browsers without View Transitions just change. */
export async function changePage(update, { back = false } = {}) {
  if (!document.startViewTransition || calm()) { await update(); scrollTo(0, 0); return; }
  const name = back ? "m-back" : "m-forward", root = document.documentElement;
  root.classList.remove("m-back", "m-forward"); root.classList.add(name);
  const change = lastChange = document.startViewTransition(async () => { await update(); if (!back) scrollTo(0, 0); });
  try { await change.finished; } finally { if (change === lastChange) root.classList.remove(name); } // a newer change keeps its direction
}
let lastChange;

/** 3 Changes a list. Rows that stay slide to their new place, new rows appear. change() adds, removes or sorts. */
export function moveList(list, change) {
  const before = new Map([...list.children].map((el) => [el, el.getBoundingClientRect()]));
  list.style.animation = "none";
  change();
  const rows = [...list.children];
  for (const el of rows) { halt(el); Object.assign(el.style, { animation: "none", transform: "", opacity: "" }); } // measure without what still moves
  const places = rows.map((el) => el.getBoundingClientRect());          // read all, then write: no jerk
  return Promise.all(rows.map((el, i) => {
    const was = before.get(el), now = places[i];
    if (!was) { if (!calm()) el.style.transform = "translateY(-14px)"; el.style.opacity = 0; return go(el, { opacity: 1, transform: "none" }); }
    const x = was.left - now.left, y = was.top - now.top;
    if ((!x && !y) || calm()) { el.style.transform = ""; return true; }
    el.style.transform = `translate(${x}px, ${y}px)`;
    return go(el, { transform: "none" });
  }));
}
/** A row fades out before you take it from the list. */
export const leave = (el) => go(el, { opacity: 0, transform: "scale(.97)" }, { duration: 140, easing: "ease-in" });

/** 7 Counts from the last number to a new one. The first number stands in data-value, as in <b data-value="184">€184</b>; without it: from 0. */
export function count(el, to, { ms = 700, show = (n) => Math.round(n).toLocaleString() } = {}) {
  const from = Number(el.dataset.value ?? 0);
  el.dataset.value = to;
  for (const a of el.getAnimations()) if (a.id === "count") a.cancel();
  if (calm() || from === to) { el.textContent = show(to); return; }
  const clock = el.animate([], { duration: ms, easing: "cubic-bezier(.16, 1, .3, 1)", id: "count", fill: "both" }); // moves nothing, only tells the time
  const tick = () => {
    if (clock.playState === "idle") return;                                                            // a newer number took over
    const p = clock.playState === "finished" ? 1 : clock.effect.getComputedTiming().progress ?? 0;
    el.textContent = show(p === 1 ? to : from + (to - from) * p);
    if (p < 1) requestAnimationFrame(tick); else clock.cancel();
  };
  tick();
}

/** 8 Shows waiting blocks only when it takes longer than 200 ms, and then for 400 ms at least: no flash. */
export async function whenSlow(work, showWaiting, { after = 200, atLeast = 400 } = {}) {
  let since = 0;
  const timer = setTimeout(() => { since = performance.now(); showWaiting(); }, after);
  try { return await work; } finally {
    clearTimeout(timer);
    if (since) await new Promise((r) => setTimeout(r, Math.max(0, atLeast - (performance.now() - since))));
  }
}

/** 9 A short message below. With an action it stays longer. Waits while the finger or the mouse is on it. */
export function toast(text, { action, onAction, ms = action ? 6000 : 3500 } = {}) {
  let box = document.querySelector(".m-toasts");
  if (!box) { box = Object.assign(document.createElement("div"), { className: "m-toasts" }); box.setAttribute("role", "status"); box.popover = "manual"; }
  const host = [...document.querySelectorAll("dialog[open]")].at(-1) ?? document.body;                 // outside an open dialog nothing can be pressed
  if (box.parentNode !== host) host.append(box);
  if (box.showPopover) { if (box.matches(":popover-open")) box.hidePopover(); box.showPopover(); }                                                  // on top of everything, also of an open sheet
  while (box.children.length > 2) box.firstChild.remove();
  const el = Object.assign(document.createElement("div"), { className: "m-toast" });
  el.append(Object.assign(document.createElement("span"), { textContent: text }));
  let timer, gone = false;
  const away = async (speed = 0) => {
    if (gone) return; gone = true; clearTimeout(timer);
    await go(el, { transform: "translateY(130%)", opacity: 0 }, speed ? spring({ ...SPRINGS.snappy, velocity: speed }) : { duration: 180, easing: "ease-in" });
    el.remove(); if (!box.children.length) box.hidePopover?.();
  };
  const wait = () => { clearTimeout(timer); timer = setTimeout(away, ms); };
  if (action) { const b = Object.assign(document.createElement("button"), { type: "button", textContent: action }); b.onclick = () => { away(); onAction?.(); }; el.append(b); }
  for (const on of ["pointerenter", "focusin"]) el.addEventListener(on, () => clearTimeout(timer));
  for (const off of ["pointerleave", "focusout"]) el.addEventListener(off, wait);
  drag(el, "y", { move: (d) => { halt(el); el.style.transform = `translateY(${d > 0 ? d : d / 6}px)`; }, end: (d, s) => d > 30 || s > 0.4 ? away(4) : go(el, { transform: "none" }) });
  box.append(el);
  if (!calm()) el.style.transform = "translateY(130%)"; else el.style.opacity = 0;
  go(el, { transform: "none", opacity: 1 }, spring(SPRINGS.soft)); wait();
  return away;
}

/** 10 A row that can be thrown to the side. Always give a button that does the same: not everybody can swipe. */
export function swipeAway(el, onAway) {
  el.classList.add("m-swipe");
  drag(el, "x", {
    move: (d) => { halt(el); el.style.transform = `translateX(${d}px)`; el.style.opacity = 1 - Math.min(0.5, Math.abs(d) / el.offsetWidth); },
    end: async (d, speed) => {
      const wide = el.offsetWidth, thrown = Math.abs(d) > wide * 0.4 || (Math.abs(d) > 20 && speed * Math.sign(d) > 0.5);
      if (!thrown) return go(el, { transform: "none" });
      if (await go(el, { transform: `translateX(${Math.sign(d) * 110}%)`, opacity: 0 }, spring({ ...SPRINGS.snappy, velocity: Math.min(12, (Math.abs(speed) * 1000) / wide) }))) onAway(el);
    },
  });
}

/** 12 Shakes a field once. Write the reason beside it, and set aria-invalid. */
export function shake(el) {
  el.classList.remove("m-shake"); el.offsetWidth; el.classList.add("m-shake");
  el.addEventListener("animationend", () => el.classList.remove("m-shake"), { once: true });
}

// Finger or mouse along one axis. Speed is in px per ms over the last 80 ms: that is what a throw feels like.
function drag(el, axis, { move, end, moves = el }) {
  let start, trail, on = false;
  const at = (e) => axis === "x" ? [e.clientX, e.clientY] : [e.clientY, e.clientX];
  el.addEventListener("pointerdown", (e) => { if (e.button || e.target.closest("input, select, textarea")) return; start = at(e); trail = [[e.timeStamp, start[0]]]; on = false; });
  el.addEventListener("pointermove", (e) => {
    if (!start) return;
    const [a, b] = at(e), d = a - start[0];
    if (!on) {
      if (Math.abs(b - start[1]) > 10 && Math.abs(b - start[1]) > Math.abs(d)) { start = null; return; } // it goes the other way: that is scrolling
      if (Math.abs(d) < 6) return;
      const m = new DOMMatrix(getComputedStyle(moves).transform);          // caught in flight: go on from there
      on = true; el.setPointerCapture(e.pointerId); start[0] = a - (axis === "x" ? m.m41 : m.m42);
    }
    trail.push([e.timeStamp, a]); trail = trail.filter(([t]) => e.timeStamp - t < 80);
    move(a - start[0]);
  });
  const up = (e) => {
    if (start && on) {
      const [a] = at(e), [t0, a0] = trail[0], ms = Math.max(1, e.timeStamp - t0);
      end(e.type === "pointercancel" ? 0 : a - start[0], e.type === "pointercancel" ? 0 : (a - a0) / ms);
      el.addEventListener("click", stop, { capture: true, once: true }); setTimeout(() => el.removeEventListener("click", stop, { capture: true }), 60);
    }
    start = null; on = false;
  };
  const stop = (e) => { e.preventDefault(); e.stopPropagation(); };     // a swipe is not a tap
  el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up);
}
