// Genre checks for the genre starters: the rules that make each genre work, and a playtest by its bot
// (tests/bots/<folder>.js) with a short balance report. Writes test-results/<folder>/genre.json.
//   node tests/genre.check.mjs <folder>     (<folder>/ghost.json: { "genre", "bot" })
import { mkdir, writeFile, readFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { start, g, press, screenIs, runBot } from "./lib.mjs";

const FOLDER = process.argv[2];
const OUT = path.join("test-results", FOLDER);
await mkdir(OUT, { recursive: true });
const checks = [];
const record = (check, ok, detail) => { checks.push({ check, ok, detail }); console.log(`${ok ? "PASS" : "FAIL"}: ${check}: ${detail}`); };
const { open, close } = await start(FOLDER);
// <folder>/ghost.json says which genre's checks apply and which bot plays it (a copy keeps its genre's checks).
const META = JSON.parse(await readFile(path.join(FOLDER, "ghost.json"), "utf8").catch(() => "{}"));
const GENRE = META.genre ?? FOLDER, BOT = META.bot ?? FOLDER;
const balance = [];

// The bot plays RUNS full runs; every run must reach its goal, and the report says how close each one was.
async function playtest(runs, seconds, query, summary) {
  for (let i = 1; i <= runs; i++) {
    const { context, page, errors, ready } = await open(undefined, query);
    if (!ready) { record(`bot run ${i}`, false, "not ready"); await context.close(); continue; }
    await press(page, "Play", false);
    const t0 = Date.now();
    const botError = await runBot(page, BOT, seconds);
    const end = await g(page);
    const row = { run: i, seconds: +((Date.now() - t0) / 1000).toFixed(1), ...summary(end), errors: errors.length + (botError ? 1 : 0) };
    balance.push(row);
    await page.screenshot({ path: path.join(OUT, `bot-${i}.png`) });
    await context.close();
    if (botError) row.botError = botError;
  }
  return balance;
}

if (GENRE === "platformer") {
  // The level text itself.
  const level = (await readFile(path.join(FOLDER, "src", "level.js"), "utf8")).match(/LEVEL = \[([\s\S]*?)\];/)[1].match(/"([^"]*)"/g).map((s) => s.slice(1, -1));
  const count = (ch) => level.join("").split(ch).length - 1;
  const sameWidth = level.every((r) => r.length === level[0].length);
  const walled = level.every((r) => r[0] === "#" && r.at(-1) === "#") && [...level.at(-1)].some((c) => c === "#");
  record("level: well formed", sameWidth && walled && count("P") === 1 && count("F") === 1,
    `${level.length} rows of ${level[0].length}; same width ${sameWidth}; outer walls ${walled}; start ${count("P")}, flag ${count("F")}, ${count("o")} coins, ${count("e")} walkers`);

  // A held jump clears 3 tiles; a tapped one is lower (variable jump height).
  const jump = async (holdMs) => {
    const { context, page } = await open();
    await press(page, "Play", false);
    await page.waitForTimeout(300);
    await page.keyboard.down("Space"); await page.waitForTimeout(holdMs); await page.keyboard.up("Space");
    await page.waitForTimeout(900);
    const s = (await g(page)).stats;
    await context.close();
    return s;
  };
  const full = await jump(600), tap = await jump(40);
  record("jump: a held jump clears 3 tiles, a tap jumps lower", full.peak >= 3 * 32 && full.peak < 5 * 32 && tap.peak < full.peak * 0.8 && full.jumps === 1,
    `held ${full.peak.toFixed(0)} px (3 tiles is 96), tapped ${tap.peak.toFixed(0)} px`);

  // The rules have no randomness: one run is the whole story (the bot runs inside the fixed step).
  const runs = await playtest(1, 150, "?round=120", (e) => ({ won: e.won, score: e.score, lives: e.lives, timeLeft: +e.timeLeft.toFixed(1),
    coins: `${e.coinsTotal - e.coins}/${e.coinsTotal}`, jumps: e.stats.jumps, stomps: e.stats.stomps, hurts: e.stats.hurts, hurtAt: e.stats.hurtAt.join("; ") }));
  const won = runs.filter((r) => r.won).length;
  record("bot: finishes the level", won === runs.length && runs.every((r) => !r.errors),
    runs.map((r) => `run ${r.run}: ${r.won ? "won" : "LOST"} in ${(120 - r.timeLeft).toFixed(1)} s game time, ${r.hurts} hit(s), ${r.stomps} stomp(s), coins ${r.coins}${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the level is not trivial", runs.every((r) => r.jumps >= 8), `jumps per run: ${runs.map((r) => r.jumps).join(", ")} (at least 8)`);
}

if (GENRE === "tower-defense") {
  // Building: a tap on grass builds and costs gold; a tap on the road builds nothing.
  {
    const { context, page } = await open();
    await press(page, "Play", false);
    await page.waitForTimeout(300);
    const box = await page.locator("canvas").first().boundingBox();
    const s0 = await g(page);
    const tapTile = (c, r) => page.mouse.click(box.x + (c + 0.5) / s0.map[0].length * box.width, box.y + (r + 0.5) / s0.map.length * box.height);
    await tapTile(3, 0); // grass
    await page.waitForTimeout(200);
    const s1 = await g(page);
    await tapTile(4, 1); // road
    await page.waitForTimeout(200);
    const s2 = await g(page);
    record("building: grass takes a tower and costs gold, the road takes none",
      s1.towers.length === 1 && s0.gold - s1.gold === s0.tower.cost && s2.towers.length === 1 && s2.gold === s1.gold,
      `towers ${s0.towers.length} -> ${s1.towers.length} -> ${s2.towers.length}; gold ${s0.gold} -> ${s1.gold} -> ${s2.gold}`);
    await context.close();
  }
  // Doing nothing must lose: the waves are a real threat.
  {
    const { context, page } = await open();
    await press(page, "Play", false);
    await page.keyboard.press("KeyF");
    await screenIs(page, "over", 150000);
    const e = await g(page);
    record("no towers: the gate falls", e.screen === "over" && !e.won && e.lives === 0, `over: ${e.screen === "over"}, won ${e.won}, lives ${e.lives}, reached wave ${e.wave}`);
    await context.close();
  }
  const runs = await playtest(1, 200, "", (e) => ({ won: e.won, score: e.score, lives: e.lives, wave: `${e.wave}/${e.waves}`, gold: e.gold,
    built: e.stats.built, upgraded: e.stats.upgraded, kills: e.stats.kills, leaks: e.stats.leaks }));
  record("bot: holds every wave", runs.every((r) => r.won && !r.errors), runs.map((r) => `${r.won ? "won" : "LOST"} at wave ${r.wave}, ${r.lives} lives left, ${r.built} towers, ${r.upgraded} upgrades, ${r.kills} kills, ${r.leaks} leaks${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: it is not a walkover", runs.every((r) => r.leaks >= 1 || r.lives < 10), `leaks ${runs.map((r) => r.leaks).join(", ")} (want at least one: a perfect bot run means the waves are too easy)`);
}

if (GENRE === "match3") {
  // Board rules, computed here from window.game.board (digits, one row per string; the same rules as the game).
  const matchCount = (b) => {
    let n = 0;
    for (let r = 0; r < b.length; r++) for (let c = 0; c < b.length; c++) {
      if (c <= b.length - 3 && b[r][c] === b[r][c + 1] && b[r][c] === b[r][c + 2]) n++;
      if (r <= b.length - 3 && b[r][c] === b[r + 1][c] && b[r][c] === b[r + 2][c]) n++;
    }
    return n;
  };
  const swap = (b, a, z) => { const x = b.map((row) => [...row]); [x[a.r][a.c], x[z.r][z.c]] = [x[z.r][z.c], x[a.r][a.c]]; return x.map((row) => row.join("")); };
  const { context, page } = await open();
  await press(page, "Play", false);
  await page.waitForFunction(() => window.game.idle);
  const s0 = await g(page);
  record("board: starts with no line and at least one move", matchCount(s0.board) === 0 && !!s0.hint, `lines ${matchCount(s0.board)}, a move: ${JSON.stringify(s0.hint)}`);
  const box = await page.locator("canvas").first().boundingBox();
  const tapCell = (t) => page.mouse.click(box.x + (t.c + 0.5) / s0.size * box.width, box.y + (t.r + 0.5) / s0.size * box.height);
  // A swap that makes no line slides back.
  let bad = null;
  for (let r = 0; r < s0.size && !bad; r++) for (let c = 0; c < s0.size - 1 && !bad; c++) {
    const a = { c, r }, z = { c: c + 1, r };
    if (s0.board[r][c] !== s0.board[r][c + 1] && matchCount(swap(s0.board, a, z)) === 0) bad = { a, z };
  }
  await tapCell(bad.a); await tapCell(bad.z);
  await page.waitForTimeout(100);
  await page.waitForFunction(() => window.game.idle);
  const s1 = await g(page);
  record("tap: a swap that makes no line is undone", JSON.stringify(s1.board) === JSON.stringify(s0.board) && s1.score === 0 && s1.stats.invalid === 1,
    `board unchanged: ${JSON.stringify(s1.board) === JSON.stringify(s0.board)}, score ${s1.score}, refused swaps ${s1.stats.invalid}`);
  // A swap that makes a line clears it and scores; the board comes to rest with no line left on it.
  await tapCell(s1.hint.a); await tapCell(s1.hint.b);
  await page.waitForTimeout(100);
  await page.waitForFunction(() => window.game.idle);
  const s2 = await g(page);
  record("tap: a matching swap clears and scores, and the board settles", s2.score > 0 && s2.stats.cleared >= 3 && matchCount(s2.board) === 0 && !!s2.hint,
    `score ${s2.score}, cleared ${s2.stats.cleared}, lines left ${matchCount(s2.board)}, a next move: ${!!s2.hint}`);
  // A swipe swaps too.
  const h = s2.hint, cx = (t) => box.x + (t.c + 0.5) / s2.size * box.width, cy = (t) => box.y + (t.r + 0.5) / s2.size * box.height;
  await page.mouse.move(cx(h.a), cy(h.a)); await page.mouse.down();
  await page.mouse.move((cx(h.a) + cx(h.b)) / 2 + (cx(h.b) - cx(h.a)) * 0.4, (cy(h.a) + cy(h.b)) / 2 + (cy(h.b) - cy(h.a)) * 0.4, { steps: 5 });
  await page.mouse.up();
  await page.waitForTimeout(100);
  await page.waitForFunction(() => window.game.idle);
  const s3 = await g(page);
  record("swipe: dragging a gem onto its neighbour swaps them", s3.score > s2.score, `score ${s2.score} -> ${s3.score}`);
  await context.close();

  const runs = await playtest(1, 120, "?round=60", (e) => ({ score: e.score, swaps: e.stats.swaps, refused: e.stats.invalid, cleared: e.stats.cleared,
    bestChain: e.stats.bestCombo, shuffles: e.stats.shuffles }));
  const r = runs[0];
  record("bot: plays a 60 s round by keyboard", r.swaps >= 40 && r.refused === 0 && !r.errors && !r.botError,
    `${r.swaps} swaps (a move every ~1.5 s), ${r.refused} refused, score ${r.score}, ${r.cleared} gems, longest chain ${r.bestChain}, ${r.shuffles} reshuffles${r.botError ? `, bot error ${r.botError}` : ""}`);
}

if (GENRE === "catch" || GENRE === "dodge") {
  // An idle player and the bot each play a 30 s round: the bot must do clearly better, and the idle one must not win.
  const summary = (e) => ({ score: e.score, lives: e.lives, timeLeft: +(+e.timeLeft).toFixed(1), ...(e.stats ?? {}) });
  const { context, page } = await open(undefined, "?round=30");
  await press(page, "Play", false);
  await screenIs(page, "over", 60000);
  const idle = summary(await g(page));
  await context.close();
  const [bot] = await playtest(1, 60, "?round=30", summary);
  balance.unshift({ run: "idle", ...idle });
  const better = GENRE === "catch" ? bot.score >= idle.score + 10 && bot.score >= 20 : bot.score >= idle.score + 8;
  record("bot: skill pays (bot vs a player who does nothing)", better && !bot.errors && !bot.botError,
    `idle: score ${idle.score}, lives ${idle.lives}; bot: score ${bot.score}, lives ${bot.lives}${bot.botError ? `, bot error ${bot.botError}` : ""}`);
  record("idle: doing nothing does not win", idle.lives < 3 || idle.score < (GENRE === "catch" ? 10 : 30), `idle score ${idle.score}, lives ${idle.lives}`);
}

// ---- the action starters (ghost.json "pack": "action"): helpers, the look button, a closed stage ----
// Waits counted in game time (fixed rule steps), so a slow machine holds keys for the same game time as a fast one.
const steps = (page) => page.evaluate(() => window.game.steps);
const wait = async (page, ms) => {
  const want = (await steps(page)) + Math.round(ms * 60 / 1000);
  await page.waitForFunction((n) => window.game.steps >= n || window.game.screen !== "playing", want, { timeout: ms * 20 + 5000 });
};
// What the player did at every rule step, for moves that last a moment (a dash, a slash, a push off a wall): one read
// after a wait can come after the moment on a slow machine, which runs several steps a frame.
const watch = (page) => page.evaluate(() => { window.__seen = []; globalThis.ghostBot = () => { window.__seen.push({ ...window.game.player, moves: { ...window.game.moves } }); }; });
const seen = (page) => page.evaluate(() => { globalThis.ghostBot = null; return window.__seen; });
// A tap: key down and up in one go, before the next rule step (two separate key presses can straddle a slow frame).
const tapKey = (page, code) => page.evaluate((c) => { for (const type of ["keydown", "keyup"]) (document.activeElement || document.body).dispatchEvent(new KeyboardEvent(type, { code: c, key: c, bubbles: true, cancelable: true })); }, code);
const play = async (query = "") => { const o = await open(undefined, query); await press(o.page, "Play", false); await wait(o.page, 200); return o; };
if (META.pack === "action") {
  // The look button changes the picture and nothing else, and the choice is saved.
  const { context, page, ready, errors } = await open(undefined, "?look=pixel");
  if (!ready) { record("loads", false, `not ready: ${errors.slice(0, 2).join("; ")}`); await context.close(); await close(); process.exit(1); }
  const a = await page.screenshot(), lookA = (await g(page)).look;
  await page.locator('button[data-action="look"]').first().click();
  await page.waitForTimeout(400);
  const b = await page.screenshot(), s = await g(page);
  await page.goto(page.url().split("?")[0]); await page.waitForFunction(() => window.game?.ready);   // no ?look= this time
  const kept = (await g(page)).look;
  await context.close();
  record("look: Pixel and Painted, saved", lookA === "pixel" && s.look === "painted" && kept === "painted" && !a.equals(b) && s.screen === "title",
    `${lookA} -> ${s.look} (picture changed: ${!a.equals(b)}), after a reload: ${kept}`);
}

if (GENRE === "action") {
  // The stage text: one start, one boss, closed at both ends, the boss door where the game says.
  const s0 = await (async () => { const { context, page } = await open(); const s = await g(page); await context.close(); return s; })();
  const map = s0.map, n = (ch) => map.join("").split(ch).length - 1;
  const closed = map.every((r) => r.length === map[0].length && r[0] === "#" && r.at(-1) === "#");
  const doorOk = s0.door && s0.door.rows.every((r) => map[r][s0.door.c] === " ") && map[s0.door.rows[0] - 1][s0.door.c] === "#";
  record("stage: well formed", closed && n("P") === 1 && n("K") === 1 && doorOk,
    `${map.length} rows of ${map[0].length}; closed ${closed}; start ${n("P")}, boss ${n("K")}; boss door open at column ${s0.door?.c}: ${doorOk}; ${s0.enemies.length} enemies, ${n("o")} crystals, ${n("C")} checkpoints`);

  // Jump: a held jump goes about 3.5 tiles high, a tap clearly lower.
  {
    // Held: Space down for the whole jump. Tapped: down and up before the next step (the jump is cut at once).
    const peak = async (held) => {
      const { context, page } = await play();
      // The highest point is seen before every rule step: a read now and then can miss the top of the arc when a
      // slow machine runs several steps a frame.
      const y0 = (await g(page)).player.y;
      await page.evaluate(() => { window.__top = window.game.player.y; globalThis.ghostBot = () => { window.__top = Math.min(window.__top, window.game.player.y); }; });
      if (held) await page.keyboard.down("Space"); else await tapKey(page, "Space");
      await page.waitForFunction((y) => window.game.player.y < y || window.game.screen !== "playing", y0, { timeout: 5000 }).catch(() => {});   // off the ground
      await wait(page, 50 * 1000 / 60);
      await page.keyboard.up("Space");
      const top = await page.evaluate(() => { globalThis.ghostBot = null; return window.__top; });
      await context.close();
      return y0 - top;
    };
    const full = await peak(true), tap = await peak(false);
    record("move: a held jump clears 3 tiles, a tap jumps lower", full >= 48 && full <= 70 && tap < full * 0.7, `held ${full.toFixed(0)} px (3 tiles is 48), tapped ${tap.toFixed(0)} px`);
  }

  // Dash, slash and the charged shot.
  {
    const { context, page } = await play();
    await watch(page);
    await page.keyboard.press("KeyK"); await wait(page, 480);
    const dashing = (await seen(page)).filter((p) => p.state === "dash"), d = dashing.reduce((m, p) => (Math.abs(p.vx) > Math.abs(m.vx) ? p : m), { state: "idle", vx: 0 });
    await watch(page);
    await page.keyboard.press("KeyJ"); await wait(page, 560);
    const a = { attacking: (await seen(page)).some((p) => p.attacking) };
    await page.keyboard.down("KeyL"); await wait(page, 1100);
    const charged = (await g(page)).player.charge;
    await page.keyboard.up("KeyL"); await wait(page, 50);
    const s = await g(page);
    await context.close();
    record("move: dash, slash and a charged shot", d.state === "dash" && Math.abs(d.vx) >= 250 && a.attacking && charged >= 0.9 && s.moves.bigshot === 1 && s.moves.shoot === 1,
      `dash: ${d.state} at ${d.vx} px/s; slash: attacking ${a.attacking}; charge ${charged} s, then shots: ${s.moves.shoot ?? 0} small, ${s.moves.bigshot ?? 0} charged`);
  }

  // Wall jump: run into the wall left of the start, jump, keep pushing into it, jump again off it.
  {
    const { context, page } = await play();
    await page.keyboard.down("ArrowLeft"); await wait(page, 900);
    await page.keyboard.down("Space"); await wait(page, 250);
    const onWall = (await g(page)).player.wall;
    await watch(page);
    await page.keyboard.up("Space"); await page.keyboard.press("Space"); await wait(page, 60);
    const log = await seen(page), after = log.find((p) => (p.moves.walljump ?? 0) >= 1);    // the first step after the wall jump
    const s = { ...(await g(page)), player: after ?? log.at(-1) };
    await page.keyboard.up("ArrowLeft");
    await context.close();
    record("move: wall jump", onWall === -1 && s.moves.walljump === 1 && s.player.vx > 0, `against the wall: ${onWall}; wall jumps ${s.moves.walljump ?? 0}, then moving ${s.player.vx > 0 ? "away from it" : "not away"} (vx ${s.player.vx})`);
  }

  // The bot plays the stage: it must beat the boss, and the stage must ask for the moves (wall jumps, dashes, fights).
  const runs = await playtest(1, 240, "", (e) => ({ won: e.won, rank: e.rank, score: e.score, lives: e.lives, gameSeconds: +(300 - e.timeLeft).toFixed(1),
    kills: `${e.stats.kills}`, damage: e.stats.damage, walljumps: e.moves.walljump ?? 0, dashes: e.moves.dash ?? 0, reflects: e.moves.reflect ?? 0, hurt: e.hurtLog.join("; ") }));
  record("bot: beats the stage and the boss", runs.every((r) => r.won && !r.errors), runs.map((r) => `run ${r.run}: ${r.won ? `won, rank ${r.rank}` : "LOST"} in ${r.gameSeconds} s game time, ${r.lives} lives left, ${r.damage} damage${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the stage asks for the moves", runs.every((r) => r.walljumps >= 3 && +r.kills >= 8), runs.map((r) => `${r.walljumps} wall jumps (at least 3), ${r.kills} kills (at least 8), ${r.dashes} dashes`).join("; "));
}

if (GENRE === "run-gun") {
  // The stage text: one start, one tank, closed at both ends, hostages and crates to find.
  const s0 = await (async () => { const { context, page } = await open(); const s = await g(page); await context.close(); return s; })();
  const map = s0.map, n = (ch) => map.join("").split(ch).length - 1;
  const closed = map.every((r) => r.length === map[0].length && r[0] === "#" && r.at(-1) === "#");
  record("stage: well formed", closed && n("P") === 1 && n("K") === 1 && n("H") >= 3 && n("w") >= 2,
    `${map.length} rows of ${map[0].length}; closed ${closed}; start ${n("P")}, tank ${n("K")}; ${n("H")} hostages, ${n("w")} crates, ${s0.enemies.length} enemies`);

  // Eight-way aim: Up fires straight up, Up with Right on a diagonal; Down on the ground crouches (lower, still).
  {
    const { context, page } = await play();
    const shotAt = async (keys) => {
      for (const k of keys) await page.keyboard.down(k);
      await wait(page, 120);
      await page.keyboard.press("KeyJ"); await wait(page, 50);
      const s = await g(page);
      for (const k of keys) await page.keyboard.up(k);
      await wait(page, 300);
      return s.shots.filter((x) => x.from === "player").at(-1);
    };
    const upShot = await shotAt(["ArrowUp"]), diag = await shotAt(["ArrowUp", "ArrowRight"]);
    await page.keyboard.down("ArrowDown"); await wait(page, 150);
    const c = (await g(page)).player;
    await page.keyboard.up("ArrowDown");
    await context.close();
    record("move: aim eight ways, crouch", upShot && Math.abs(upShot.vx) < 1 && upShot.vy < 0 && diag && diag.vx > 0 && diag.vy < 0 && c.crouch && c.h < 20 && Math.abs(c.vx) < 1,
      `up: (${upShot?.vx}, ${upShot?.vy}); up-right: (${diag?.vx}, ${diag?.vy}); crouched ${c.crouch}, ${c.h} px tall, moving ${c.vx}`);
  }

  // A grenade blows up where it lands, and the first crate gives the spread gun (three shots a pull). The grenade is
  // thrown at the start, before any enemy is in reach: a press made while hurt, dead or coming back is not a throw.
  {
    const { context, page } = await play();
    const g0 = (await g(page)).grenades, hurts0 = (await g(page)).stats.hurts;
    await page.keyboard.press("KeyK"); await wait(page, 1500);
    const e = await g(page);
    await page.keyboard.down("ArrowRight");
    await page.waitForFunction(() => window.game.weapon.name !== "pistol" || window.game.player.x > 260 || window.game.screen !== "playing", null, { timeout: 30000 }).catch(() => {});
    await page.keyboard.up("ArrowRight");
    const w = (await g(page)).weapon;
    const before = (await g(page)).stats.shots;
    // The most player shots in the air at once, seen before every rule step (a slow machine runs several steps a frame,
    // and the spread may hit the gunner ahead before a single read after the pull).
    await page.evaluate(() => { window.__most = 0; globalThis.ghostBot = () => { window.__most = Math.max(window.__most, window.game.shots.filter((x) => x.from === "player").length); }; });
    await page.keyboard.press("KeyJ");
    await page.waitForFunction((n) => window.game.stats.shots > n || window.game.screen !== "playing", before, { timeout: 5000 }).catch(() => {});   // the pull itself
    await wait(page, 30);
    const s = await g(page);
    const three = await page.evaluate(() => { globalThis.ghostBot = null; return window.__most; });
    await context.close();
    record("weapons: a crate's spread gun and a grenade", w.name === "spread" && three === 3 && s.stats.shots === before + 1 && e.grenades === g0 - 1 && e.moves.boom === 1 && e.stats.hurts === hurts0,
      `grenades ${g0} -> ${e.grenades}, blasts ${e.moves.boom ?? 0} (hurt meanwhile: ${e.stats.hurts - hurts0}); crate gave: ${w.name} (${w.ammo} rounds); one pull: ${three} shots`);
  }

  // The bot plays the stage: it must destroy the tank, free hostages on the way, and use grenades.
  const runs = await playtest(1, 240, "", (e) => ({ won: e.won, score: e.score, lives: e.lives, gameSeconds: +(300 - e.timeLeft).toFixed(1),
    kills: e.stats.kills, freed: e.freed, grenades: e.moves.throw ?? 0, damage: e.stats.damage, hurt: e.hurtLog.join("; ") }));
  record("bot: destroys the tank", runs.every((r) => r.won && !r.errors), runs.map((r) => `run ${r.run}: ${r.won ? "won" : "LOST"} in ${r.gameSeconds} s game time, ${r.lives} lives left, ${r.damage} damage${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the stage asks for the moves", runs.every((r) => r.freed >= 3 && r.grenades >= 2 && r.kills >= 10), runs.map((r) => `${r.freed} hostages freed (at least 3), ${r.grenades} grenades (at least 2), ${r.kills} kills (at least 10)`).join("; "));
}

if (GENRE === "metroidvania") {
  // The castle text: whole rooms, closed all round, one start, relic, key and boss, a locked door, shrines, candles.
  const s0 = await (async () => { const { context, page } = await open(); const s = await g(page); await context.close(); return s; })();
  const map = s0.map, n = (ch) => map.join("").split(ch).length - 1, [RW, RH] = s0.roomSize;
  const closed = map.every((r) => r.length === map[0].length && r[0] === "#" && r.at(-1) === "#") && !/[^#]/.test(map[0]) && !/[^#]/.test(map.at(-1));
  const whole = map.length % RH === 0 && map[0].length % RW === 0;
  record("castle: well formed", closed && whole && n("P") === 1 && n("K") === 1 && n("a") === 1 && n("k") === 1 && n("D") >= 1 && n("S") >= 2 && n("c") >= 4,
    `${map[0].length / RW} x ${map.length / RH} rooms of ${RW} x ${RH} tiles; closed ${closed}; start ${n("P")}, boss ${n("K")}, relic ${n("a")}, key ${n("k")}, door tiles ${n("D")}, shrines ${n("S")}, candles ${n("c")}`);

  // The relic is the way to the key: a held jump stays under 4 tiles, and the key stands at least 4 tiles above the
  // nearest floor below its ledge, so it needs the second jump.
  {
    const { context, page } = await play();
    // The highest point, seen before every rule step (a read now and then can miss the top of the arc when a slow
    // machine runs several steps a frame).
    const y0 = (await g(page)).player.y;
    await page.evaluate(() => { window.__top = window.game.player.y; globalThis.ghostBot = () => { window.__top = Math.min(window.__top, window.game.player.y); }; });
    await page.keyboard.down("Space");
    await page.waitForFunction((y) => window.game.player.y < y || window.game.screen !== "playing", y0, { timeout: 5000 }).catch(() => {});   // off the ground
    await wait(page, 50 * 1000 / 60);
    await page.keyboard.up("Space");
    const top = await page.evaluate(() => { globalThis.ghostBot = null; return window.__top; });
    await context.close();
    const full = y0 - top, T = s0.tile;
    const kc = map.findIndex((r) => r.includes("k")), kx = map[kc].indexOf("k");
    let ledge = kc; while (ledge < map.length && map[ledge][kx] !== "#") ledge++;       // the ledge the key stands on
    let below = ledge; while (below < map.length && map[below][kx] === "#") below++;    // under the ledge...
    let floor = below; while (floor < map.length && map[floor][kx] !== "#" && map[floor][kx] !== "=") floor++;
    // ...the floor or platform beside it a hero would jump from: the nearest standing spot left or right of the ledge.
    let lift = Infinity;
    for (let c = 1; c < map[0].length - 1; c++) for (let r = ledge; r < map.length - 1; r++) {
      const standHere = map[r][c] === " " && map[r - 1][c] === " " && "#=".includes(map[r + 1][c]);
      if (standHere && Math.abs(c - kx) <= 6 && map[ledge][c] !== "#") lift = Math.min(lift, (r + 1 - ledge) * T);
    }
    record("move: the key needs the relic's second jump", full >= 48 && full < 64 && lift >= 64 && lift <= 96,
      `a held jump: ${full.toFixed(0)} px (3 tiles is 48, 4 is 64); the key's ledge stands ${lift} px above the nearest floor beside it`);
  }

  // Rooms flip: walk right from the start into the next room; the map marks it.
  {
    const { context, page } = await play();
    const r0 = (await g(page)).room;
    await page.keyboard.down("ArrowRight");
    await page.waitForFunction((r) => window.game.room !== r || window.game.screen !== "playing", r0, { timeout: 30000 }).catch(() => {});
    await page.keyboard.up("ArrowRight");
    const s = await g(page), lit = await page.locator(`#map i[data-room="${s.room}"]`).getAttribute("class").catch(() => null);
    await context.close();
    record("rooms: walk into the next room, and the map marks it", r0 !== s.room && s.visited.includes(s.room) && s.visited.length === 2 && lit === "here",
      `${r0} -> ${s.room}; visited ${s.visited.join(" ")}; map cell class "${lit}"`);
  }

  // A candle whipped gives a heart, and the door is locked until the key.
  {
    const { context, page } = await play();
    const h0 = (await g(page)).hearts, door0 = (await g(page)).door;
    await page.keyboard.down("ArrowRight");
    for (let k = 0; k < 60 && (await g(page)).hearts === h0; k++) { await page.keyboard.press("KeyJ"); await wait(page, 120); }
    await page.keyboard.up("ArrowRight");
    const s = await g(page);
    await context.close();
    record("candles give hearts; the door starts locked", s.hearts === h0 + 1 && door0 === "locked", `hearts ${h0} -> ${s.hearts}; door ${door0}`);
  }

  // The bot explores: relic, key, door, the Gargoyle. It must win and use what the castle asks for.
  const runs = await playtest(1, 300, "", (e) => ({ won: e.won, score: e.score, lives: e.lives, gameSeconds: +(480 - e.timeLeft).toFixed(1),
    rooms: e.visited.length, relic: e.relic, key: e.keyFound, doubleJumps: e.moves.jump2 ?? 0, unlocked: e.moves.unlock ?? 0, kills: e.stats.kills, damage: e.stats.damage, hurt: e.hurtLog.join("; ") }));
  record("bot: frees the keep", runs.every((r) => r.won && !r.errors), runs.map((r) => `run ${r.run}: ${r.won ? "won" : "LOST"} in ${r.gameSeconds} s game time, ${r.lives} lives left, ${r.damage} damage${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the castle asks for the relic and the key", runs.every((r) => r.relic && r.key && r.doubleJumps >= 1 && r.unlocked === 1 && r.rooms >= 6),
    runs.map((r) => `relic ${r.relic}, key ${r.key}, ${r.doubleJumps} double jumps (at least 1), door opened ${r.unlocked}, ${r.rooms} of 7 rooms (at least 6)`).join("; "));
}

if (GENRE === "roguelite") {
  // Floors from chunks: for 100 runs, every floor of the run's order can be crossed from the start to the way down
  // (or the Warden), by walking, dropping and jumping (3 tiles up, 5 across) on tiles that hold, around spikes and
  // loose floor. Worked out here from the chunk text, not by the bot.
  const s0 = await (async () => {
    const { context, page } = await open();
    const s = await g(page);
    s.plans = await page.evaluate(() => Array.from({ length: 100 }, (_, i) => Array.from({ length: window.game.floors }, (_, f) => window.game.planOf(i + 1, f + 1))));
    await context.close();
    return s;
  })();
  const crossable = (rows) => {
    const W = rows[0].length, H = rows.length, at = (c, r) => (c < 0 || c >= W ? "#" : r < 0 || r >= H ? " " : rows[r][c]);
    const solid = (c, r) => "#L|D".includes(at(c, r)), floor = (c, r) => at(c, r) === "#" || at(c, r) === "=";
    const stand = (c, r) => !solid(c, r) && !solid(c, r - 1) && at(c, r) !== "^" && floor(c, r + 1);
    const find = (ch) => { for (let r = 0; r < H; r++) { const c = rows[r].indexOf(ch); if (c >= 0) return [c, r]; } return null; };
    const start = find("P"), goal = find("E") ?? find("K");
    if (!start || !goal) return false;
    const seen = new Set([start.join()]), q = [start];
    while (q.length) {
      const [c, r] = q.shift();
      if (Math.abs(c - goal[0]) <= 1 && r === goal[1]) return true;
      const next = [];
      for (const d of [-1, 1]) {
        if (stand(c + d, r)) next.push([c + d, r]);
        else if (!solid(c + d, r) && !solid(c + d, r - 1)) for (let rr = r + 1; rr < H && !solid(c + d, rr); rr++) if (stand(c + d, rr)) { next.push([c + d, rr]); break; }
      }
      for (let dc = -5; dc <= 5; dc++) for (let dr = -3; dr <= 1; dr++) {
        const c2 = c + dc, r2 = r + dr;
        if ((!dc && dr >= 0) || !stand(c2, r2) || Math.abs(dc) > (dr <= -3 ? 2 : dr === -2 ? 3 : dr === -1 ? 4 : 5)) continue;
        let clear = true;
        for (let rr = Math.min(r2 - 1, r - 2); rr < r && clear; rr++) if (solid(c, rr)) clear = false;
        for (let cc = c + Math.sign(dc); dc && cc !== c2 + Math.sign(dc) && clear; cc += Math.sign(dc)) for (const rr of dr < 0 ? [r2 - 1, r2] : [r - 2, r - 1]) if (solid(cc, rr)) clear = false;
        if (clear) next.push([c2, r2]);
      }
      for (const n of next) if (!seen.has(n.join())) { seen.add(n.join()); q.push(n); }
    }
    return false;
  };
  const rowsOf = (plan) => Array.from({ length: 17 }, (_, r) => plan.map((n) => s0.chunks[n][r]).join(""));
  const bad = [], orders = new Set();
  s0.plans.forEach((floors, i) => floors.forEach((plan, f) => { orders.add(plan.join()); if (!crossable(rowsOf(plan))) bad.push(`run ${i + 1} floor ${f + 1} (${plan.join(" ")})`); }));
  const chunkRows = Object.entries(s0.chunks).every(([, c]) => c.length === 17 && c.every((r) => r.length === c[0].length));
  record("floors: every run's floors can be crossed", !bad.length && chunkRows && orders.size >= 100,
    `${s0.plans.length} runs x ${s0.floors} floors from ${Object.keys(s0.chunks).length} chunks (17 rows each: ${chunkRows}); ${orders.size} different floors; ${bad.length ? `cannot cross: ${bad.slice(0, 4).join("; ")}` : "all crossable"}`);

  // ?seed=N repeats a run: the same floors, and the same moves give the same game, step for step. Without it every run
  // digs a new order.
  {
    const snap = `(game) => game.steps >= 900 && (window.__snap = JSON.stringify({ plan: game.plan, player: game.player, enemies: game.enemies, score: game.score, floor: game.floor }), true)`;
    const runTo = async (query) => {
      const { context, page } = await open(undefined, query);
      const done = runBot(page, BOT, 60, snap);
      await page.waitForFunction(() => window.__bot);
      await press(page, "Play", false);
      await done;
      const out = await page.evaluate(() => window.__snap);
      await context.close();
      return out;
    };
    const a = await runTo("?seed=7"), b = await runTo("?seed=7");
    const { context, page } = await open();
    const seeds = [];
    for (let i = 0; i < 2; i++) { await press(page, "Play", false); const s = await g(page); seeds.push([s.seed, s.plan.join(" ")]); await page.reload(); await page.waitForFunction(() => window.game?.ready); }
    await context.close();
    record("seed: ?seed repeats a run; each new run digs a new order", !!a && a === b && seeds[0][0] !== seeds[1][0] && seeds[0][1] !== seeds[1][1],
      `?seed=7 twice, 900 steps of the bot: ${a === b ? "the same game" : "DIFFERENT"} (${JSON.parse(a ?? "{}").player?.x} / ${JSON.parse(b ?? "{}").player?.x}); new runs: seed ${seeds[0][0]} (${seeds[0][1]}) then seed ${seeds[1][0]} (${seeds[1][1]})`);
  }

  // Boons: after the first floor the rules wait on three boons; the one taken does what it says, and the hero carries
  // it (and life and knives) to the next floor.
  {
    const { context, page } = await open(undefined, "?seed=2");
    const done = runBot(page, BOT, 120, `(game) => !!game.picking`);
    await page.waitForFunction(() => window.__bot);
    await press(page, "Play", false);
    await done;
    const before = await g(page);
    await wait(page, 300);
    const still = await g(page);
    const pickable = (before.picking ?? []).map((id, i) => [id, i]).filter(([id]) => id !== "leech");
    const [id, i] = pickable[0] ?? [];
    if (id) await page.keyboard.press(`Digit${i + 1}`);
    await wait(page, 100);
    const after = await g(page);
    await context.close();
    const p0 = before.player, p1 = after.player;
    const effect = {
      vigor: p1.maxHp === p0.maxHp + 3 && p1.hp === Math.min(p1.maxHp, p0.hp + 3),
      edge: p1.damage.every((d, k) => d === p0.damage[k] + 1),
      quiver: after.knives === before.knives + 4,
      fleet: p1.run === p0.run + 20 && p1.rollCool < p0.rollCool,
      wings: !p0.doubleJump && p1.doubleJump,
    }[id];
    record("boons: three to choose, the one taken applies and carries on", before.picking?.length === 3 && still.player.x === p0.x && still.timeLeft === before.timeLeft && !!effect && after.floor === 2 && after.picking === null && after.boons.includes(id),
      `offered ${before.picking?.join(", ")} (rules waiting: ${still.player.x === p0.x && still.timeLeft === before.timeLeft}); took ${id}: ${effect ? "applied" : "NOT applied"} (life ${p0.hp}/${p0.maxHp} -> ${p1.hp}/${p1.maxHp}, sword ${p0.damage} -> ${p1.damage}, knives ${before.knives} -> ${after.knives}, run ${p0.run} -> ${p1.run}, double jump ${p1.doubleJump}); now floor ${after.floor}`);
  }

  // The bot plays two whole runs on fixed seeds: three floors and the Warden, on one life.
  const summary = (e) => ({ won: e.won, seed: e.seed, floor: e.floor, score: e.score, life: `${e.player.hp}/${e.player.maxHp}`, gameSeconds: +(600 - e.timeLeft).toFixed(1),
    boons: e.boons.join(" "), kills: e.kills, gold: e.gold, rolls: e.moves.roll ?? 0, knives: e.moves.throw ?? 0, hurt: e.hurtLog.join("; ") });
  for (const seed of [3, 8]) await playtest(1, 300, `?seed=${seed}`, summary);
  record("bot: wins runs on two seeds", balance.length === 2 && balance.every((r) => r.won && !r.errors),
    balance.map((r) => `seed ${r.seed}: ${r.won ? "won" : `LOST on floor ${r.floor}`} in ${r.gameSeconds} s game time, life ${r.life}, boons ${r.boons}${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the run asks for the moves", balance.every((r) => r.rolls >= 3 && r.kills >= 8),
    balance.map((r) => `seed ${r.seed}: ${r.rolls} rolls (at least 3), ${r.kills} kills (at least 8), ${r.knives} knives`).join("; "));
}

if (GENRE === "cinematic") {
  // The halls: whole rooms, closed all round; a start, the captain, the way out and his door; lanterns, a plate with
  // its gates, loose floor, spikes, wardens.
  const s0 = await (async () => { const { context, page } = await open(); const s = await g(page); await context.close(); return s; })();
  const map = s0.map, n = (ch) => map.join("").split(ch).length - 1, [RW, RH] = s0.roomSize, T = s0.tile, rules = s0.rules;
  const closed = map.every((r) => r.length === map[0].length && r[0] === "#" && r.at(-1) === "#") && !/[^#]/.test(map[0]) && !/[^#]/.test(map.at(-1));
  const whole = map.length % RH === 0 && map[0].length % RW === 0;
  record("halls: well formed", closed && whole && n("P") === 1 && n("Q") === 1 && n("E") === 1 && n("D") >= 1 && n("l") >= 3 && n("p") >= 1 && n("|") >= 2 && n("L") >= 1 && n("^") >= 3 && n("G") >= 3,
    `${map[0].length / RW} x ${map.length / RH} rooms of ${RW} x ${RH} tiles; closed ${closed}; start ${n("P")}, captain ${n("Q")}, way out ${n("E")}, door tiles ${n("D")}, lanterns ${n("l")}, plates ${n("p")}, gate tiles ${n("|")}, loose ${n("L")}, spikes ${n("^")}, wardens ${n("G")}`);

  // Every drop on the way is one a careful player survives: from where the bot climbs on, the halls are walked by the
  // bot below; here, the moves themselves. The bot is stopped once it has climbed the gatehouse wall (left of the
  // spikes, on the upper floor), and the keys are pressed by hand from there.
  const climbed = `(game) => (game.moves.climb ?? 0) >= 1 && game.player.onGround`;
  const upTop = async () => {
    const o = await open();
    const done = runBot(o.page, BOT, 60, climbed);
    await o.page.waitForFunction(() => window.__bot);
    await press(o.page, "Play", false);
    await done;
    await wait(o.page, 150);
    return o;
  };
  const hold = async (page, keys, ms) => { for (const k of keys) await page.keyboard.down(k); await wait(page, ms); for (const k of keys) await page.keyboard.up(k); };
  {
    // A held jump stays under 3 tiles, so the 3-tile wall was climbed by its ledge (a grab, then a climb).
    const { context, page } = await play();
    // The highest point, seen before every rule step (a read now and then can miss the top of the arc when a slow
    // machine runs several steps a frame).
    const y0 = (await g(page)).player.y;
    await page.evaluate(() => { window.__top = window.game.player.y; globalThis.ghostBot = () => { window.__top = Math.min(window.__top, window.game.player.y); }; });
    await page.keyboard.down("Space");
    await page.waitForFunction((y) => window.game.player.y < y || window.game.screen !== "playing", y0, { timeout: 5000 }).catch(() => {});   // off the ground
    await wait(page, 50 * 1000 / 60);
    await page.keyboard.up("Space");
    const top = await page.evaluate(() => { globalThis.ghostBot = null; return window.__top; });
    await context.close();
    const o = await upTop(), s = await g(o.page);
    await o.context.close();
    const full = y0 - top;
    record("move: a 3-tile wall is climbed by its ledge", full >= 32 && full < 48 && s.moves.grab >= 1 && s.moves.climb >= 1 && s.player.y === 11 * T && s.player.hp === s.player.maxHp,
      `a held jump: ${full.toFixed(0)} px (3 tiles is ${3 * T}); the bot caught the ledge ${s.moves.grab} time(s), climbed ${s.moves.climb}, now on the upper floor at y ${s.player.y} (${11 * T} expected), life ${s.player.hp}/${s.player.maxHp}`);
  }
  {
    // Spikes cut a hurried step; a careful one (Shift) crosses them, and stops at the next edge instead of going over.
    let o = await upTop();
    await hold(o.page, ["ArrowRight"], 1200);
    const run = await g(o.page);
    await o.context.close();
    o = await upTop();
    await hold(o.page, ["ShiftLeft", "ArrowRight"], 5000);
    const step = await g(o.page);
    const edge = 23 * T;
    // Then off the edge with a walk (3 tiles down): no harm. Read at the landing (the warden below comes for you).
    const landing = async (page) => { await page.waitForFunction(() => !window.game.player.onGround, null, { timeout: 5000 }).catch(() => {}); await page.waitForFunction(() => window.game.player.onGround, null, { timeout: 5000 }).catch(() => {}); return g(page); };
    await o.page.keyboard.down("ArrowRight");
    const walked = await landing(o.page);
    await o.page.keyboard.up("ArrowRight");
    await o.context.close();
    record("move: spikes cut a hurried step, a careful one crosses them", run.hurtLog.some((h) => h.startsWith("spikes")) && step.hurtLog.length === 0 && step.moves.safeSpikes >= 3 && step.player.x > 18 * T,
      `running: ${run.hurtLog.join(", ") || "no harm"} (life ${run.player.hp}/${run.player.maxHp}); careful: ${step.moves.safeSpikes} spike tiles crossed, ${step.hurtLog.join(", ") || "no harm"}, at x ${step.player.x}`);
    record("move: a careful step stops at an edge; a 3-tile drop does no harm", step.player.y === 11 * T && step.player.x <= edge + step.player.w / 2 && step.player.x > edge - T && walked.player.y === 14 * T && walked.hurtLog.length === 0 && walked.player.hp === walked.player.maxHp,
      `held Shift and Right for 5 s: stopped at x ${step.player.x} on the upper floor (the edge is at ${edge}); walked off: landed at y ${walked.player.y}, life ${walked.player.hp}/${walked.player.maxHp}`);
    // A jump off the same edge falls from the top of the jump: past ${rules.fallHurt} tiles, it hurts.
    o = await upTop();
    await hold(o.page, ["ShiftLeft", "ArrowRight"], 5000);
    await o.page.keyboard.down("ArrowRight"); await o.page.keyboard.down("Space");      // a full jump: Space held
    const jumped = await landing(o.page);
    await o.page.keyboard.up("ArrowRight"); await o.page.keyboard.up("Space");
    await o.context.close();
    record(`move: a fall of ${rules.fallHurt} tiles hurts (${rules.fallKill} kills)`, jumped.hurtLog.includes("fall in room 0,0") && jumped.player.hp === jumped.player.maxHp - 1 && jumped.player.y === 14 * T,
      `jumped off the 3-tile edge (the jump adds its height to the fall): ${jumped.hurtLog.join(", ") || "no harm"}, life ${jumped.player.hp}/${jumped.player.maxHp}, landed at y ${jumped.player.y}`);
  }
  {
    // A plate opens the gates for a few seconds, then they shut again; loose floor gives way after it is stood on.
    const { context, page } = await open();
    const gateAt = (s) => { for (let r = 0; r < map.length; r++) { const c = map[r].indexOf("|"); if (c >= 0) return [c, r]; } return null; };
    const [gc, gr] = gateAt(s0);
    const before = s0.tiles[gr][gc];
    const done = runBot(page, BOT, 60, `(game) => game.gateOpen > ${rules.gateOpen - 0.1}`);
    await page.waitForFunction(() => window.__bot);
    await press(page, "Play", false);
    await done;
    await hold(page, ["ArrowLeft"], 250);                    // off the plate: the time starts
    const open1 = await g(page);
    await wait(page, (rules.gateOpen + 0.5) * 1000);
    const shut = await g(page);
    await context.close();
    const L = []; map.forEach((r, ri) => [...r].forEach((ch, ci) => { if (ch === "L") L.push([ci, ri]); }));
    const fell = L.filter(([c, r]) => open1.tiles[r][c] === "0").length;
    record("gates: a plate opens them for a while, then they shut", before === "5" && open1.tiles[gr][gc] === "0" && shut.tiles[gr][gc] === "5" && shut.gateOpen === 0,
      `gate at ${gc},${gr}: ${before === "5" ? "shut" : "open"} at the start, ${open1.tiles[gr][gc] === "0" ? "open" : "SHUT"} off the plate (${open1.gateOpen} s left), ${shut.tiles[gr][gc] === "5" ? "shut" : "STILL OPEN"} ${rules.gateOpen + 0.5} s later`);
    record("loose floor: it falls once crossed", fell >= 1 && open1.moves.crumble >= 1 && open1.player.alive,
      `${fell} of ${L.length} loose tiles fell under the bot (${open1.moves.loose ?? 0} shook, ${open1.moves.crumble ?? 0} fell), the bot crossed: ${open1.player.alive}`);
  }
  {
    // A duel: a warden strikes whoever stands in its reach, and raises its blade against a swing while it stands ready.
    const { context, page } = await open();
    const done = runBot(page, BOT, 60, `(game) => game.player.onGround && game.player.y === ${14 * T} && game.player.x > ${23 * T}`);
    await page.waitForFunction(() => window.__bot);
    await press(page, "Play", false);
    await done;
    // Stand still in its reach: it winds up and strikes.
    const s1 = await g(page);
    const near = (s) => s.enemies.find((x) => x.kind === "guard" && Math.abs(x.y - s.player.y) < 20);
    for (let k = 0; k < 40 && (await g(page)).stats.hurts === s1.stats.hurts; k++) await wait(page, 100);
    const s2 = await g(page);
    // Swing at it while it stands ready (on guard, its next move due): it blocks.
    for (let k = 0; k < 200; k++) {
      const s = await g(page), e = near(s);
      if (!e || (s.moves.block ?? 0) >= 1) break;
      const dx = e.x - s.player.x, side = dx > 0 ? "ArrowRight" : "ArrowLeft";
      if (Math.sign(dx) !== s.player.face || Math.abs(dx) > 30) { await page.keyboard.down(side); await wait(page, 30); await page.keyboard.up(side); }
      else if (e.state === "guard" && e.cd <= 0.2 && !s.player.attacking) await page.keyboard.press("KeyJ");
      await wait(page, 30);
    }
    const s3 = await g(page);
    await context.close();
    record("duel: a warden strikes whoever stands in reach, and blocks swings", s2.stats.hurts > s1.stats.hurts && !!s2.hurtLog.at(-1)?.startsWith("hit") && (s3.moves.block ?? 0) >= 1,
      `standing still: hurt ${s2.stats.hurts - s1.stats.hurts} time(s) (${s2.hurtLog.join(", ")}); swinging at it: ${s3.moves.block ?? 0} swing(s) blocked, ${s3.stats.hits - s2.stats.hits} landed`);
  }

  // The bot plays the whole halls: every room, every lantern, the wardens and the captain, and out.
  const runs = await playtest(1, 300, "", (e) => ({ won: e.won, score: e.score, lives: e.lives, life: `${e.player.hp}/${e.player.maxHp}`, gameSeconds: +(600 - e.timeLeft).toFixed(1),
    rooms: e.visited.length, lanterns: `${e.lanterns}/${e.lanternCount}`, kills: e.stats.kills, parries: e.moves.parried ?? 0, blocked: e.moves.block ?? 0, climbs: e.moves.climb ?? 0,
    carefulSpikes: e.moves.safeSpikes ?? 0, gates: e.moves.gate ?? 0, crumbled: e.moves.crumble ?? 0, unlocked: e.moves.unlock ?? 0, damage: e.stats.damage, hurt: e.hurtLog.join("; ") }));
  record("bot: gets out of the halls", runs.every((r) => r.won && !r.errors),
    runs.map((r) => `run ${r.run}: ${r.won ? "won" : "LOST"} in ${r.gameSeconds} s game time, ${r.lives} lives left, ${r.damage} damage${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the halls ask for every move", runs.every((r) => r.rooms === 6 && r.lanterns === `${s0.lanternCount}/${s0.lanternCount}` && r.climbs >= 2 && r.carefulSpikes >= 4 && r.parries >= 3 && r.gates >= 2 && r.crumbled >= 1 && r.unlocked === 1 && r.kills === n("G") + n("Q")),
    runs.map((r) => `${r.rooms} of 6 rooms, lanterns ${r.lanterns}, ${r.climbs} ledge climbs (at least 2), ${r.carefulSpikes} spike tiles crossed carefully (at least 4), ${r.parries} parries (at least 3), gates opened ${r.gates} (at least 2), ${r.crumbled} loose tiles fell, door opened ${r.unlocked}, ${r.kills} of ${n("G") + n("Q")} wardens beaten`).join("; "));
}

if (GENRE === "fighter") {
  // ---- the rules, on src/fight.js itself: exact presses at exact steps, no rival AI unless asked ----
  const { MOVES, createDuel, stepDuel, think } = await import(pathToFileURL(path.resolve(FOLDER, "src", "fight.js")).href);
  const s0 = await (async () => { const { context, page } = await open(); const s = await g(page); await context.close(); return s; })();
  const STEP = 1 / 60;
  // A duel with the two fighters `gap` apart; a(i, duel) and b(i, duel) give each step's controls.
  const duelOf = ({ gap = 40, steps = 120, a = () => ({}), b = () => ({}), seed = 3, hp } = {}) => {
    const d = createDuel({ seed, hp }); d.b.x = d.a.x + gap; const log = [];
    for (let i = 0; i < steps && !d.over; i++) { stepDuel(d, a(i, d) ?? {}, b(i, d) ?? {}, STEP); for (const e of d.events) log.push({ i, ...e }); }
    return { d, log, n: (type, who) => log.filter((e) => e.type === type && (!who || e.who === who)).length };
  };

  // Combos: press Cut again as each cut lands: cut, slash, a rising cut that knocks the foe down; the foe gets up
  // untouchable for a moment. Cutting as fast as the cuts allow, without the chain, does not lock a foe: the blade
  // passes over a fallen fighter and a launched one takes one hit.
  {
    const r = duelOf({ steps: 120, a: (i, d) => ({ light: i === 0 || (d.a.state === "attack" && d.a.landed) }) });
    const hits = r.log.filter((e) => e.type === "hit" && e.from === "you");
    const down = r.log.some((e) => e.who === "rival" && e.type === "land" && e.hard);
    record("combo: three cuts chain, the last knocks the foe down", hits.map((h) => h.move).join(",") === "cut,slash,rising" && hits.at(-1).combo === 3 && down && r.d.b.hp === 100 - 5 - 6 - 11,
      `hits ${hits.map((h) => `${h.move} ${h.damage} (combo ${h.combo})`).join(", ")}; knocked down ${down}; foe life ${r.d.b.hp}/100`);
    const mash = duelOf({ steps: 60 * 10, a: (i, d) => ({ light: true, dir: Math.abs(d.b.x - d.a.x) > 40 ? Math.sign(d.b.x - d.a.x) : 0 }) });
    record("combo: no endless lock", mash.d.a.stats.bestCombo <= 3 && mash.d.a.stats.hits >= 6 && mash.n("getup", "rival") >= 2,
      `10 s of cutting at a passive foe: ${mash.d.a.stats.hits} hits, longest combo ${mash.d.a.stats.bestCombo} (at most 3), the foe got up ${mash.n("getup", "rival")} times`);
  }

  // Guard: a block held early stops a cut (no damage) and shoves; raised just before the blow it is a parry: the
  // attacker reels, and a cut on a reeling fighter is a counter for extra damage. A heavy blow breaks a held guard.
  {
    const cut = (i) => ({ light: i === 20 });
    const held = duelOf({ steps: 60, a: cut, b: () => ({ block: true }) });
    const parried = duelOf({ steps: 90, a: cut, b: (i) => ({ block: i >= 20 + Math.round(MOVES.light[0].startup * 60) - 3, light: i === 40 }) });
    const counter = parried.log.find((e) => e.type === "hit" && e.from === "rival");
    const heavy = duelOf({ steps: 60, a: (i) => ({ heavy: i === 20 }), b: () => ({ block: true }) });
    record("guard: block, parry and counter, a heavy breaks a guard",
      held.n("block", "rival") === 1 && held.d.b.hp === 100 && parried.n("parry", "rival") === 1 && counter?.counter && counter.damage === Math.round(MOVES.light[0].damage * MOVES.counter) && heavy.n("guardbreak", "rival") === 1 && heavy.d.b.state === "reel",
      `held block: ${held.n("block", "rival")} blocked, life ${held.d.b.hp}/100; late block: ${parried.n("parry", "rival")} parry, the attacker ${parried.log.find((e) => e.type === "parry") ? "reeled" : "did not reel"}, counter ${counter ? `${counter.damage} damage (a plain cut is ${MOVES.light[0].damage})` : "none"}; heavy on a held guard: ${heavy.n("guardbreak", "rival")} guard break, foe ${heavy.d.b.state}`);
  }

  // Dodge: a dodge started as the blow comes makes it miss (its safe moment); one too late does not.
  {
    const at = (late) => duelOf({ steps: 60, a: (i) => ({ heavy: i === 10 }), b: (i) => { const at = 10 + Math.round(MOVES.heavy.startup * 60) - (late ? -2 : 4); return { dodge: i === at, dir: i === at ? 1 : 0 }; } });
    const early = at(false), late = at(true);
    record("dodge: a dodge in time makes a blow miss, a late one does not", early.n("evade", "rival") === 1 && early.d.b.hp === 100 && late.d.b.hp < 100,
      `in time: ${early.n("evade", "rival")} evaded, life ${early.d.b.hp}/100; too late: life ${late.d.b.hp}/100`);
  }

  // The duel AI (both fighters with a deep life so the minute runs out): against a player who swings at it every 0.8 s
  // (a cut, then a heavy blow), the sharpest rival blocks,
  // parries and dodges, and counters while the player reels; the first rival lets more blows through.
  {
    const vs = (lv) => { const mem = { wait: 0 }; const r = duelOf({ steps: 60 * 60, seed: 9, hp: [5000, 5000], a: (i, d) => ({ light: i % 96 === 0, heavy: i % 96 === 48, dir: Math.abs(d.b.x - d.a.x) > 44 ? Math.sign(d.b.x - d.a.x) : 0 }), b: (i, d) => think(d, d.b, d.a, lv, mem) });
      return { ...r, answers: mem.stats?.answers ?? {} }; };
    const hard = vs(s0.rivals.at(-1).ai), easy = vs(s0.rivals[0].ai);
    const counters = hard.d.b.stats.counters, answered = (x) => (x.answers.block ?? 0) + (x.answers.parry ?? 0) + (x.answers.dodge ?? 0);
    record("duel AI: blocks, parries, dodges and counters", hard.n("block", "rival") >= 1 && hard.n("parry", "rival") >= 1 && hard.n("dodge", "rival") >= 1 && counters >= 1 && hard.d.a.stats.hits < hard.d.a.stats.swings,
      `${s0.rivals.at(-1).name} against a cut or a heavy every 0.8 s for 60 s: ${hard.n("block", "rival")} blocks, ${hard.n("parry", "rival")} parries, ${hard.n("dodge", "rival")} dodges, ${counters} counters; the player landed ${hard.d.a.stats.hits} of ${hard.d.a.stats.swings} blows (${s0.rivals[0].name}: ${easy.d.a.stats.hits} of ${easy.d.a.stats.swings})`);
  }

  // ---- in the page ----
  // The finishing blow: the bot plays to the first knock-out; the duel slows down and the screen shakes.
  {
    const { context, page } = await open();
    const done = runBot(page, BOT, 120, `(game) => game.over !== null`);
    await page.waitForFunction(() => window.__bot);
    await press(page, "Play", false);
    await done;
    const k = await g(page);
    await wait(page, 300);
    const k2 = await g(page);                              // read before the picture: a screenshot can take a second
    await page.screenshot({ path: path.join(OUT, "finisher.png") });
    await wait(page, 3000);
    const k3 = await g(page);
    await context.close();
    record("finisher: the last blow falls in slow motion, the screen shakes, the next duel follows", k.over === "you" && k.slowmo > 0.5 && k.shake > 0.5 && k2.slowmo > 0 && k3.stage === 2 && k3.phase === "fight" && k3.foe.hp === k3.rivals[1].hp,
      `knock-out by ${k.over}: slow motion ${k.slowmo} s, shake ${k.shake}; 0.3 s later slow motion ${k2.slowmo} s; 3 s later duel ${k3.stage} of ${k3.stages} against ${k3.rival.name} (${k3.foe.hp} life)`);
  }

  // The looks: Shadow, Pixel and Painted from the same duel; the Look button cycles them and the choice is saved.
  {
    const { context, page } = await open(undefined, "?look=shadow");
    const shots = [], seen = [];
    for (let i = 0; i < 3; i++) {
      seen.push((await g(page)).look); shots.push(await page.locator("canvas").screenshot());
      await page.locator('button[data-action="look"]').first().click(); await page.waitForTimeout(300);
    }
    await page.locator('button[data-action="look"]').first().click(); await page.waitForTimeout(300);   // shadow -> pixel
    await page.goto(page.url().split("?")[0]); await page.waitForFunction(() => window.game?.ready);
    const kept = (await g(page)).look;
    await context.close();
    const differ = !shots[0].equals(shots[1]) && !shots[1].equals(shots[2]) && !shots[0].equals(shots[2]);
    record("looks: Shadow, Pixel and Painted, saved", seen.join(",") === "shadow,pixel,painted" && differ && kept === "pixel",
      `${seen.join(" -> ")} (each picture different: ${differ}); after a reload: ${kept}`);
  }

  // A player who does nothing loses to the first rival.
  {
    const { context, page } = await open();
    await press(page, "Play", false);
    await page.waitForFunction(() => window.game.lives < 3 || window.game.screen !== "playing", null, { timeout: 60000 }).catch(() => {});
    const s = await g(page);
    await context.close();
    record("idle: standing still loses a duel", s.lives === 2 && s.stage === 1 && s.beaten.length === 0, `lives ${s.lives}, duel ${s.stage}, rivals beaten ${s.beaten.length}, the first rival's life ${s.foe.hp}/${s.foe.maxHp}`);
  }

  // The bot fights the whole ladder.
  const runs = await playtest(1, 300, "", (e) => ({ won: e.won, score: e.score, lives: e.lives, gameSeconds: +(300 - e.timeLeft).toFixed(1),
    duels: e.beaten.map((b) => `${b.name} ${b.life}/100${b.tries > 1 ? ` (${b.tries} tries)` : ""}`).join(", "),
    hits: e.player.stats.hits, swings: e.player.stats.swings, bestCombo: e.player.stats.bestCombo, blocks: e.player.stats.blocks, parries: e.player.stats.parries,
    dodges: e.player.stats.dodges, counters: e.player.stats.counters, guardBreaks: e.player.stats.guardBreaks, rivalAnswers: Object.entries(e.answers).map(([k, v]) => `${k} ${v}`).join(", ") }));
  record("bot: beats all three rivals", runs.every((r) => r.won && !r.errors),
    runs.map((r) => `run ${r.run}: ${r.won ? "won" : "LOST"} in ${r.gameSeconds} s game time, ${r.lives} lives left (${r.duels})${r.botError ? `, bot error ${r.botError}` : ""}`).join("; "));
  record("bot: the duels ask for every move", runs.every((r) => r.bestCombo >= 3 && r.parries >= 1 && r.counters >= 1 && r.guardBreaks >= 1 && r.dodges >= 1 && r.blocks >= 1),
    runs.map((r) => `combo ${r.bestCombo} (at least 3), ${r.parries} parries, ${r.counters} counters, ${r.guardBreaks} guard breaks, ${r.dodges} dodges, ${r.blocks} blocks (each at least 1); the rivals answered ${r.rivalAnswers}`).join("; "));
}

if (!["platformer", "tower-defense", "match3", "catch", "dodge", "action", "run-gun", "metroidvania", "roguelite", "cinematic", "fighter"].includes(GENRE)) record("genre", false, `no genre checks for "${GENRE}" (ghost.json): add a block to tests/genre.check.mjs and a bot`);

await close();
await writeFile(path.join(OUT, "genre.json"), JSON.stringify({ checks, balance }, null, 2));
if (balance.length) {
  console.log(`\nBalance (${FOLDER}):`);
  console.table(balance);
}
const failed = checks.filter((c) => !c.ok).length;
console.log(failed ? `\n${failed} of ${checks.length} genre checks FAILED (${FOLDER})` : `\nAll ${checks.length} genre checks passed (${FOLDER})`);
process.exit(failed ? 1 : 0);
