// Dusk Duel: a 1-on-1 sword-duel starter. Three rivals in a row on a bridge at dusk, each sharper than the last: cut
// in combos, break a guard with a heavy blow, block, parry a blow raised just in time and counter while they reel,
// dodge what you cannot block. The last blow of a duel falls in slow motion. Three looks from the same rules: Shadow
// (silhouettes), Pixel and Painted. The rules and the duel AI are src/fight.js; this file is the ladder, the score,
// the sound and the HUD.
import { createLoop, ROUND } from "./loop.js";
import { createSound } from "./sound.js";
import { createInput } from "./input.js";
import { VIEW, MOVES, createDuel, stepDuel, think } from "./fight.js";
import { createDraw, LOOKS } from "./draw.js";
import { createHost } from "./view.js";

// ---- the rivals: life, and how the duel AI plays (see think() in src/fight.js) ----
//   react: seconds to see a swing coming; block / parry / dodge: chances to answer one; aggression: attacks a second
//   in reach; combo: chance to press on into the next cut; spacing: the distance it keeps
const RIVALS = [
  { name: "Ash", hp: 80, ai: { react: 0.24, block: 0.3, parry: 0.06, dodge: 0.12, aggression: 0.7, combo: 0.35, spacing: 56 } },
  { name: "Wren", hp: 100, ai: { react: 0.17, block: 0.38, parry: 0.14, dodge: 0.2, aggression: 0.95, combo: 0.6, spacing: 50 } },
  { name: "Kestrel", hp: 120, ai: { react: 0.12, block: 0.42, parry: 0.22, dodge: 0.26, aggression: 1.2, combo: 0.8, spacing: 46 } },
];
const LIVES = 3, ROUND_S = ROUND ?? 300, AFTER_S = 2.4;
const SCORE = { damage: 10, combo: 25, counter: 150, parry: 100, evade: 50, duel: 1000, perfect: 2000, second: 10, life: 1000 };

// ---- looks (saved), sound, input ----
const SLUG = "dusk-duel", SETTINGS = `${SLUG}-settings-v1`;
const query = new URLSearchParams(location.search);
const saved = (() => { try { return JSON.parse(localStorage.getItem(SETTINGS) || "{}") ?? {}; } catch { return {}; } })();
let look = LOOKS[query.get("look")] ? query.get("look") : LOOKS[saved.look] ? saved.look : "shadow";
const THEME = {
  shadow: { sky: ["#2a0f3a", "#6a1f4a", "#c8442a", "#ffb05a"], sun: "#ffe6b0", sunGlow: "rgba(255,190,110,0.55)", cloud: "#5a1a3a", ridges: ["#3a1430", "#1e0a1c", "#0c0510"],
    mist: "#ffb070", deck: "#050308", deckTop: "#050308", deckLine: "#050308", rail: "#050308", ink: "#050308", you: "#bff8ff", rival: "#ff6a4a", line: "#050308", rim: "#ffd0a0", dust: "#2a1a24" },
  pixel: { sky: ["#2a1a4a", "#5a2a5a", "#a43a4a", "#e0703a", "#ffb060"], sun: "#ffe0a0", sunGlow: "rgba(0,0,0,0)", cloud: "#7a2a4a", ridges: ["#4a2a4a", "#2a1830", "#160c1c"],
    mist: "#ffb070", deck: "#4a3a3a", deckTop: "#9a7a6a", deckLine: "#2a1e1e", rail: "#2a1e22", ink: "#0a0610", you: "#bff8ff", rival: "#ff7a5a", line: "#0a0610", rim: "#ffd0a0", dust: "#8a6a5a" },
  painted: { sky: ["#3a1f5a", "#8a3a6a", "#e06a4a", "#ffc070"], sun: "#fff0c8", sunGlow: "rgba(255,200,120,0.6)", cloud: "#9a4a6a", ridges: ["#5a3060", "#33203e", "#1a1020"],
    mist: "#ffc890", deck: "#4a3a40", deckTop: "#b08a78", deckLine: "#2a1e24", rail: "#2a1e26", ink: "#0a0610", you: "#9ae8ff", rival: "#ff7050", line: "#120a14", rim: "#ffd8a8", dust: "#9a7a6a" },
};
// How each fighter looks in Pixel and Painted (Shadow draws every one in ink): body, headgear, the cloth tail, the blade.
const SPECS = {
  you: { body: "#2a3a5a", dark: "#1a2440", skin: "#f0c8a0", sash: "#e8f4ff", hat: "#1a2440", gear: "band", blade: "#e8f8ff", hilt: "#8a6a4a" },
  rivals: [
    { body: "#5a4a3a", dark: "#3a2e24", skin: "#d8a888", sash: "#c8b89a", hat: "#3a2e24", gear: "hood", blade: "#d8dde6", hilt: "#4a3a2a" },
    { body: "#3a5a3a", dark: "#24382a", skin: "#e0b898", sash: "#9ad08a", hat: "#1a2a1a", gear: "knot", blade: "#e0f0e0", hilt: "#6a4a2a" },
    { body: "#6a1e2a", dark: "#40121a", skin: "#c89878", sash: "#ffb060", hat: "#2a1010", gear: "brim", blade: "#ffe0c0", hilt: "#2a1a1a" },
  ],
};
let art = createDraw(look, THEME);
const keep = () => { try { localStorage.setItem(SETTINGS, JSON.stringify({ look })); } catch { /* private mode */ } };

// Music: an original, driving 4-bar loop for the bridge (D minor: Dm C Bb A), one token per sixteenth.
const SONG = { bpm: 132, tracks: [
  { instrument: [.5, 0, 0, .01, .08, .18, 2, 1], notes: "D2 . . D2 . . D2 . D2 . . D2 . . C2 . Bb1 . . Bb1 . . Bb1 . Bb1 . . Bb1 . . A1 . G1 . . G1 . . G1 . G1 . . G1 . . F1 . A1 . . A1 . . A1 . A1 . . A1 . C#2 E2 ." },
  { instrument: [.12, 0, 0, .005, .06, .2, 0, .9], notes: "D4 . F4 . A4 . . . G4 . F4 . E4 . . . D4 . . . F4 . E4 . D4 . C4 . D4 . . . Bb3 . D4 . F4 . . . E4 . D4 . C4 . . . A3 . C#4 . E4 . G4 . F4 . E4 . C#4 . . ." },
  { instrument: [.3, 0, 0, .001, .02, .1, 4, 1, -6, , , , , 1], notes: "D1 . . . . . D1 . D1 . . . D1 . . . D1 . . . . . D1 . D1 . . . D1 . . . D1 . . . . . D1 . D1 . . . D1 . . . D1 . . . . . D1 . D1 . . . D1 . D1 ." },
] };
const sound = createSound({ saveKey: `${SLUG}-sound-v1`, music: SONG, effects: {
  start: [, , 180, .05, .25, .5, 1, 1.2, , , 270, .12, .12],
  round: [.7, , 110, .01, .3, .8, 1, .6, , , , , , .2],
  swing: [.4, , 700, .005, .02, .08, 3, 2.4, -60, , , , , .5],
  heavy: [.5, , 300, .02, .06, .16, 3, 2, -30, , , , , .7],
  hit: [.7, , 240, .005, .02, .1, 4, 1.6, -14, , , , , .7],
  smash: [.9, , 120, .005, .06, .3, 4, 2, -6, , , , , 1],
  block: [.6, , 1500, .002, .02, .1, 3, 2.6, , , -400, .01, , .3],
  parry: [.7, , 1900, .002, .05, .25, 1, 2, , , 950, .03],
  guardbreak: [.8, , 400, .005, .06, .25, 3, 1.6, -20, , -100, .05, , .6],
  dodge: [.35, , 500, .01, .03, .12, 3, 1.4, 20, , , , , .4],
  jump: [.3, , 220, .01, .03, .08, 1, 1.4, 8],
  ko: [1.1, , 80, .01, .2, .7, 4, 1.4, -2, , , , , .8, , .3],
  win: [, , 440, .02, .25, .5, 1, 1.5, , , 220, .12, .12],
  lose: [, , 300, .04, .3, .5, 1, .5, -3, , , , , , , , .1],
} });
const input = createInput();

// ---- the run: a ladder of duels ----
let duel, score = 0, lives = LIVES, timeLeft = ROUND_S, won = false, stage = 0, tries = 0, phase = "fight", afterT = 0, aiMem = {}, bannerT = 0, beaten = [], log = [], answers = {};
const loop = createLoop({
  saveKey: `${SLUG}-save-v1`,
  onScreen: (s) => { sound.scene(s); document.body.classList.toggle("playing", s === "playing"); },
  onStart() {
    input.reset();
    score = 0; lives = LIVES; timeLeft = ROUND_S; won = false; tries = 0; beaten = []; log = []; answers = {};
    startDuel(0);
    sound.play("start");
  },
});
function startDuel(i) {
  stage = i;
  duel = createDuel({ seed: 11 + i * 7 + tries * 101, hp: [MOVES.hp, RIVALS[i].hp] });
  aiMem = { wait: 1 };                                   // the rival bows for a second before the first move
  phase = "fight"; afterT = 0;
  banner(`Duel ${i + 1} of ${RIVALS.length}: ${RIVALS[i].name}`, 1.6);
}
duel = createDuel({ hp: [MOVES.hp, RIVALS[0].hp] });

function controls() {
  const h = host.touch, any = (...k) => input.any(...k);
  const dir = h.dir || (any("ArrowRight", "KeyD") ? 1 : 0) - (any("ArrowLeft", "KeyA") ? 1 : 0);
  const jump = input.take("ArrowUp", "KeyW", "Space") || (h.jump && !controls.touchJump);
  controls.touchJump = h.jump;
  return { dir, jump, light: input.take("KeyJ", "KeyX"), heavy: input.take("KeyK", "KeyC"), block: any("KeyL", "KeyV", "ArrowDown", "KeyS"), dodge: input.take("ShiftLeft", "ShiftRight", "KeyI") };
}

function step(dt) {
  bannerT = Math.max(0, bannerT - dt);
  const ctlA = phase === "fight" ? controls() : {};
  const ctlB = phase === "fight" ? think(duel, duel.b, duel.a, RIVALS[stage].ai, aiMem) : {};
  if (phase !== "fight") input.reset();
  stepDuel(duel, ctlA, ctlB, dt);
  for (const e of duel.events) {
    const mine = e.who === "you";
    if (e.type === "hit") {
      sound.play(e.move === "heavy" || e.move === "rising" ? "smash" : "hit");
      if (e.from === "you") score += e.damage * SCORE.damage + (e.combo > 1 ? (e.combo - 1) * SCORE.combo : 0) + (e.counter ? SCORE.counter : 0);
    } else if (e.type === "swing") sound.play(e.move === "heavy" ? "heavy" : "swing");
    else if (e.type === "block") sound.play("block");
    else if (e.type === "parry") { sound.play("parry"); if (mine) score += SCORE.parry; }
    else if (e.type === "guardbreak") sound.play("guardbreak");
    else if (e.type === "evade") { sound.play("dodge"); if (mine) score += SCORE.evade; }
    else if (e.type === "dodge") sound.play("dodge");
    else if (e.type === "jump") sound.play("jump");
    else if (e.type === "ko") { sound.play("ko"); banner(e.by === "you" ? `${RIVALS[stage].name} falls` : "You fall", AFTER_S); }
    if (e.type !== "land" && e.type !== "swing") { log.push(`${e.who}:${e.type}`); if (log.length > 40) log.shift(); }
  }
  art.react(duel.events);
  if (duel.over && phase === "fight") { phase = "after"; afterT = AFTER_S; }
  if (phase === "after") { afterT -= dt; if (afterT <= 0) return next(); }
  return tick(dt);
}
function next() {
  for (const [k, v] of Object.entries(aiMem.stats?.answers ?? {})) answers[k] = (answers[k] ?? 0) + v;
  if (duel.over === "you") {
    const perfect = duel.a.hp === duel.a.maxHp;
    score += SCORE.duel * (stage + 1) + (perfect ? SCORE.perfect : 0);
    beaten.push({ name: RIVALS[stage].name, life: duel.a.hp, perfect, tries: tries + 1 });
    tries = 0;
    if (stage === RIVALS.length - 1) return finish();
    sound.play("round");
    return startDuel(stage + 1);
  }
  lives--; tries++;
  if (lives <= 0) { sound.play("lose"); return loop.end(score, "Defeated", `${RIVALS[stage].name} holds the bridge. Rivals beaten: ${beaten.length} of ${RIVALS.length}. Score ${score}.`); }
  sound.play("round");
  startDuel(stage);
}
function tick(dt) {
  timeLeft = Math.max(0, timeLeft - dt);
  if (timeLeft === 0 && loop.screen === "playing") { sound.play("lose"); loop.end(score, "Night falls", `The light is gone with ${RIVALS[stage].name} still standing. Rivals beaten: ${beaten.length} of ${RIVALS.length}. Score ${score}.`); }
}
function finish() {
  won = true;
  const bonus = Math.round(timeLeft) * SCORE.second + lives * SCORE.life;
  score += bonus;
  sound.play("win");
  loop.end(score, "The bridge is yours", `All ${RIVALS.length} rivals beaten (${beaten.filter((b) => b.perfect).length} without a scratch), bonus ${bonus}. Score ${score}.`);
}
function banner(text, seconds) { bannerT = seconds; const el = $("banner"); el.textContent = text; }

// ---- the HUD (the page) and the picture (src/draw.js) ----
const $ = (id) => document.getElementById(id);
const hud = (id, text) => { const el = $(id); if (el.textContent !== text) el.textContent = text; };
function draw(dt) {
  const specs = { you: SPECS.you, rival: SPECS.rivals[stage] };
  art.draw(duel, { dt: loop.screen === "playing" ? dt : 0, specs });
  const a = duel.a, b = duel.b;
  hud("rival-name", RIVALS[stage].name);
  hud("score", `Score ${score}`);
  hud("lives", `Lives ${lives}`);
  hud("stage", `Duel ${stage + 1}/${RIVALS.length}`);
  hud("time", `${Math.ceil(timeLeft)}`);
  hud("best", `Best ${loop.best}`);
  $("you-life").style.width = `${(a.hp / a.maxHp) * 100}%`;
  $("rival-life").style.width = `${(b.hp / b.maxHp) * 100}%`;
  $("banner").hidden = !(bannerT > 0 && loop.screen === "playing");
  const combo = a.combo >= 2 && a.comboT > 0;
  $("combo").hidden = !combo;
  if (combo) hud("combo", `${a.combo} hits`);
}
const host = createHost({ getArt: () => art, step, draw, playing: () => loop.screen === "playing", playerX: () => duel.a.x / VIEW.w });

function showLook() { for (const btn of document.querySelectorAll('button[data-action="look"]')) btn.textContent = `Look: ${LOOKS[look]}`; }
document.addEventListener("click", (e) => {
  if (e.target.closest("button[data-action]")?.dataset.action !== "look") return;
  const k = Object.keys(LOOKS); look = k[(k.indexOf(look) + 1) % k.length]; keep(); art = createDraw(look, THEME); showLook();
});
showLook();

// Read-only debug output for the checks, the bot (tests/bots/fighter.js) and the Ghost Screenshots play test.
const r1 = (v) => +v.toFixed(1), r2 = (v) => +v.toFixed(2);
const view = (f) => ({ x: r1(f.x), y: r1(f.y), vx: r1(f.vx), vy: r1(f.vy), w: f.w, h: f.h, face: f.face, hp: f.hp, maxHp: f.maxHp, state: f.state, t: r2(f.t), onGround: f.onGround,
  move: f.move?.name ?? null, chain: f.chain, moveT: r2(f.moveT), moveId: f.moveId, landed: f.landed, blockT: r2(f.blockT), dodgeCool: r2(f.dodgeCool), stun: r2(f.stun),
  combo: f.combo, reeling: f.reeling, alive: f.alive, stats: { ...f.stats } });
Object.defineProperty(window, "game", { value: Object.freeze({
  get screen() { return loop.screen; }, get score() { return score; }, get best() { return loop.best; },
  get lives() { return lives; }, get timeLeft() { return r2(timeLeft); }, get won() { return won; }, get look() { return look; }, get looks() { return Object.keys(LOOKS); },
  get player() { return view(duel.a); }, get foe() { return view(duel.b); },
  get stage() { return stage + 1; }, get stages() { return RIVALS.length; }, get rival() { return { name: RIVALS[stage].name, hp: RIVALS[stage].hp, ai: { ...RIVALS[stage].ai } }; },
  get rivals() { return RIVALS.map((x) => ({ name: x.name, hp: x.hp, ai: { ...x.ai } })); },
  get phase() { return phase; }, get over() { return duel.over; }, get slowmo() { return r2(duel.slowmo); }, get shake() { return r2(duel.shake); }, get hitstop() { return r2(duel.hitstop); },
  get beaten() { return beaten.map((b) => ({ ...b })); }, get tries() { return tries; }, get log() { return log.slice(); },
  get answers() { const out = { ...answers }; for (const [k, v] of Object.entries(aiMem.stats?.answers ?? {})) out[k] = (out[k] ?? 0) + v; return out; },
  get rules() { return JSON.parse(JSON.stringify(MOVES)); }, get view() { return { ...VIEW }; },
  get frames() { return host.frames; }, get steps() { return host.steps; }, get ready() { return host.ready; }, get particles() { return art.particles; },
  get muted() { return sound.muted; }, get musicOff() { return sound.musicOff; }, get music() { return sound.musicInfo(); },
  get output() { return sound.output(); }, get sounds() { return sound.played; }, get soundLevels() { return sound.levels(); },
}) });
