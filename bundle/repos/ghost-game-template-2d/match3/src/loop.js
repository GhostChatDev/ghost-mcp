// The game loop contract (ghost-skills game-loop-contract; the same as ghost-game-template), engine-free:
// screens title -> playing <-> paused -> over, buttons Play / Pause / Resume / Play again, Enter or Space to start,
// P or Esc to pause, a hidden tab pauses, a saved best score, and a read-only window.game for the checks.
// Sound (src/sound.js) is separate; pass onScreen: (s) => sound.scene(s) so the music follows the screens.
// The engine (Phaser or LittleJS) only draws and calls step(dt) while screen === "playing".
export function createLoop({ saveKey, onStart, onEnd, onScreen }) {
  let screen = "title";
  let state = {};
  try { state = JSON.parse(localStorage.getItem(saveKey) || "{}") || {}; } catch { state = {}; }
  const save = () => { try { localStorage.setItem(saveKey, JSON.stringify(state)); } catch { /* private mode */ } };
  const $ = (id) => document.getElementById(id);
  const loop = {
    get screen() { return screen; },
    get best() { return Number.isFinite(state.best) ? state.best : 0; },
    setScreen(next) {
      screen = next;
      for (const s of ["title", "paused", "over"]) $(`screen-${s}`).hidden = s !== next;
      $("pause-btn").hidden = next !== "playing";
      document.querySelector(`#screen-${next} button`)?.focus({ preventScroll: true });
      onScreen?.(next);                                   // e.g. sound.scene: music plays only while playing
    },
    start() { onStart(); loop.setScreen("playing"); },
    end(score, title, text) {
      if (score > loop.best) { state.best = score; save(); }
      $("over-title").textContent = title;
      $("over-text").textContent = `${text} Best ${loop.best}.`;
      loop.setScreen("over");
      onEnd?.(score);
    },
    togglePause() { if (screen === "playing") loop.setScreen("paused"); else if (screen === "paused") loop.setScreen("playing"); },
  };
  document.addEventListener("click", (e) => {
    const a = e.target.closest("button[data-action]")?.dataset.action;
    if (a === "play" || a === "again") loop.start();
    else if (a === "pause" || a === "resume") loop.togglePause();
  });
  // Arrow keys are not cancelled here: Phaser ignores a key event that is already cancelled, so the engine handles
  // them (the page cannot scroll anyway: body has overflow hidden).
  addEventListener("keydown", (e) => {
    if ((e.code === "Escape" || e.code === "KeyP") && (screen === "playing" || screen === "paused")) loop.togglePause();
    else if (!(e.target instanceof HTMLButtonElement) && (e.code === "Enter" || e.code === "Space") && (screen === "title" || screen === "over")) loop.start();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden && screen === "playing") loop.setScreen("paused"); });
  loop.setScreen("title");
  return loop;
}

// Seeded random numbers: the same run every time, so a run can be replayed and checked.
export function mulberry32(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ?round=N (1..600 s) shortens a run for checks and playtests.
const askedRound = Number(new URLSearchParams(location.search).get("round"));
export const ROUND = askedRound > 0 ? Math.min(600, Math.max(1, askedRound)) : null; // null: the game's own length
