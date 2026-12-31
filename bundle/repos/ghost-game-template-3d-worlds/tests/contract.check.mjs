// The game loop contract, checked in a real browser for one game folder (shooter/, city/, voxel/), on a phone
// (touch) and a computer (click and keys). Every check reads window.game, not pixels.
//   npm install --no-save --no-package-lock playwright@1.58.2 axe-core@4.14.1
//   node tests/contract.check.mjs shooter
// No CDN access (a sandbox)? Install three@0.187.0 in the same command: the engine is then served from
// node_modules (only the exact pinned version).
import { mkdir, writeFile, readFile } from "node:fs/promises";
import path from "node:path";
import { start, g, press, screenIs } from "./lib.mjs";

const FOLDER = process.argv[2];
const OUT = path.join("test-results", FOLDER);
await mkdir(OUT, { recursive: true });
const checks = [];
const record = (check, ok, detail) => { checks.push({ check, ok }); console.log(`${ok ? "PASS" : "FAIL"}: ${check}: ${detail}`); };
const { open, close } = await start(FOLDER);
// A 3D game moves with a thumb stick: <folder>/ghost.json "touch": { "from": [x, y], "to": [x, y] } (fractions of the
// screen) is a drag that must move the player toward +x. Without it, a finger held at the right moves the player.
const META = JSON.parse(await readFile(path.join(FOLDER, "ghost.json"), "utf8").catch(() => "{}"));

for (const view of [{ name: "phone", size: { width: 390, height: 844 }, touch: true }, { name: "computer", size: { width: 1280, height: 800 }, touch: false }]) {
  const v = view.name;
  const { context, page, errors, ready } = await open(view);
  record(`loads (${v})`, ready && (await page.evaluate(() => window.game?.screen)) === "title",
    ready ? "window.game ready on the title screen" : `not ready: ${errors.slice(0, 2).join(" | ")}`);
  if (!ready) { await context.close(); continue; }
  const fits = await page.evaluate(() => {
    const c = document.querySelector("canvas")?.getBoundingClientRect();
    return { area: c ? c.width * c.height : 0, scroll: document.scrollingElement.scrollWidth <= innerWidth };
  });
  record(`fills the screen (${v})`, fits.area > 40000 && fits.scroll, `canvas ${Math.round(fits.area)} px², no sideways scroll: ${fits.scroll}`);

  await press(page, "Play", view.touch);
  record(`Play starts the run (${v}, ${view.touch ? "tap" : "click"})`, await screenIs(page, "playing"), `screen ${(await g(page)).screen}`);
  const p0 = (await g(page)).player;
  if (view.touch) {
    // Touch: hold a finger on the right side of the game for half a second (or drag the stick that ghost.json
    // names, and hold it there); the player moves toward +x.
    const box = await page.locator("canvas").first().boundingBox();
    const cdp = await context.newCDPSession(page);
    const pt = ([fx, fy]) => ({ x: box.x + box.width * fx, y: box.y + box.height * fy });
    const from = pt(META.touch?.from ?? [0.9, 0.8]), to = pt(META.touch?.to ?? [0.9, 0.8]);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [from] });
    for (let i = 1; i <= 5; i++) {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: from.x + (to.x - from.x) * i / 5, y: from.y + (to.y - from.y) * i / 5 }] });
      await page.waitForTimeout(16);
    }
    await page.waitForTimeout(600);
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  } else {
    await page.keyboard.down("ArrowRight");
    await page.waitForTimeout(600);
    await page.keyboard.up("ArrowRight");
  }
  const p1 = (await g(page)).player;
  record(`${view.touch ? "touch" : "keyboard"} moves the player (${v})`, p1.x > p0.x + 0.1, `x ${p0.x} -> ${p1.x}`);

  const a0 = await g(page);
  await page.waitForTimeout(700);
  const a1 = await g(page);
  // Something in the game's own state moved (time, score, enemies...), not only the frame counter.
  const state = (x) => JSON.stringify({ ...x, frames: 0, ready: 0, soundLevels: 0, sounds: 0 });
  record(`the run advances (${v})`, a1.frames > a0.frames && state(a0) !== state(a1),
    `frames ${a0.frames} -> ${a1.frames}, time ${a0.timeLeft} -> ${a1.timeLeft}`);

  await press(page, "Pause", view.touch);
  const s0 = await g(page);
  // Paused, frames keep drawing: wait for two (a software GPU on a CI machine can take a while per frame), then 300 ms.
  await page.waitForFunction((f) => window.game.frames >= f + 2, s0.frames, { timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(300);
  const s1 = await g(page);
  record(`Pause freezes the run (${v})`, s0.screen === "paused" && s0.timeLeft === s1.timeLeft && s0.player.x === s1.player.x && s1.frames > s0.frames,
    `screen ${s0.screen}; time ${s0.timeLeft} -> ${s1.timeLeft}; frames ${s0.frames} -> ${s1.frames}`);
  await press(page, "Resume", view.touch);
  record(`Resume continues (${v})`, await screenIs(page, "playing"), `screen ${(await g(page)).screen}`);
  await page.evaluate(() => { Object.defineProperty(document, "hidden", { configurable: true, get: () => true }); document.dispatchEvent(new Event("visibilitychange")); });
  record(`hidden tab pauses (${v})`, (await g(page)).screen === "paused", `screen ${(await g(page)).screen}`);
  record(`no errors (${v})`, errors.length === 0, errors.length ? errors.slice(0, 3).join(" | ") : "no uncaught or console error");
  await page.screenshot({ path: path.join(OUT, `${v}.png`) });
  await context.close();
}

// A short round (?round=3) must end on the over screen, and Play again must give a clean run; the best score is saved.
{
  const { context, page, errors, ready } = await open({ size: { width: 1280, height: 800 }, touch: false }, "?round=3");
  if (ready) {
    await page.keyboard.press("Enter");
    const started = await screenIs(page, "playing");
    const over = await screenIs(page, "over", 9000);
    const end = await g(page);
    record("the run ends (round of 3 s)", started && over, `started by Enter: ${started}; over: ${over}; score ${end.score}`);
    const saved = await page.evaluate(() => Object.keys(localStorage).some((k) => /save-v1$/.test(k)));
    record("sound plays (start and end of a run)", end.sounds >= 2 && !end.muted, `${end.sounds} effects played, muted: ${end.muted}`);
    record("best score is saved", end.score === 0 || saved, end.score ? `localStorage holds the save (best ${end.best})` : "score 0: nothing to save");
    await press(page, "Play again", false);
    const fresh = await g(page);
    record("Play again resets", fresh.screen === "playing" && fresh.score === 0 && (fresh.lives ?? 3) >= 3 && fresh.timeLeft >= 2.5,
      `screen ${fresh.screen}, score ${fresh.score}, lives ${fresh.lives}, time ${fresh.timeLeft}`);
    record("no errors (round)", errors.length === 0, errors.length ? errors.slice(0, 3).join(" | ") : "none");
  } else record("the run ends (round of 3 s)", false, "not ready");
  await context.close();
}

// Sound: every effect is audible but well short of clipping, M mutes (nothing plays), the choice survives a reload,
// and the Sound button on the title screen flips it back.
{
  const { context, page, errors, ready } = await open({ size: { width: 1280, height: 800 }, touch: false }, "?round=2");
  if (ready) {
    const levels = (await g(page)).soundLevels || {};
    const names = Object.keys(levels);
    const bad = names.filter((n) => !(levels[n].peak >= 0.05 && levels[n].peak <= 0.5 && levels[n].seconds > 0 && levels[n].seconds <= 1.5));
    record("sound levels", names.length >= 3 && !bad.length,
      `${names.map((n) => `${n} peak ${levels[n].peak} (${levels[n].seconds} s)`).join(", ")}${bad.length ? `; out of range (peak 0.05..0.5, at most 1.5 s): ${bad.join(", ")}` : ""}`);
    await page.keyboard.press("KeyM");
    const m = await g(page);
    await page.keyboard.press("Enter");
    await screenIs(page, "over", 8000);
    const after = await g(page);
    record("M mutes", m.muted && m.musicOff && after.sounds === 0 && after.screen === "over", `effects muted ${m.muted}, music off ${m.musicOff}; ${after.sounds} effects played in a muted run (screen ${after.screen})`);
    await page.reload({ waitUntil: "load" });
    await page.waitForFunction(() => window.game?.ready === true, null, { timeout: 20000 }).catch(() => {});
    const kept = (await g(page)).muted;
    const label = await page.locator('#screen-title button[data-action="sound"]').innerText().catch(() => "missing");
    await press(page, label, false).catch(() => {});
    const back = await g(page);
    record("mute is saved, and the Sound button turns it back on", kept && !back.muted && label === "Sound: off",
      `muted after reload: ${kept}; title button "${label}"; after clicking it muted: ${back.muted}`);
    await press(page, "Play", false);
    await screenIs(page, "playing");
    record("sound plays after unmuting", (await page.waitForFunction(() => window.game.sounds > 0, null, { timeout: 4000 }).then(() => true, () => false)),
      `${(await g(page)).sounds} effects played`);
    // Music: a seamless loop of the right length, quieter than the effects but audible; it really comes out of the
    // speakers while playing, drops when paused, and the Music button turns it off and back on, saved.
    const mi = (await g(page)).music;
    const fxPeak = Math.max(...Object.values(levels).map((l) => l.peak));
    record("music: a seamless loop under the effects", !!mi && Math.abs(mi.seconds - mi.wantSeconds) < 0.001 && mi.seam < 0.05 && mi.rms >= 0.01 && mi.peak <= fxPeak,
      mi ? `${mi.seconds} s (notes say ${mi.wantSeconds} s), seam ${mi.seam}, rms ${mi.rms}, peak ${mi.peak} (loudest effect ${fxPeak})` : "no music");
    // A 20 s round from here: the 2 s one above can end in the middle of these steps on a slow machine.
    await page.goto(page.url().replace("round=2", "round=20"), { waitUntil: "load" });
    await page.waitForFunction(() => window.game?.ready === true, null, { timeout: 20000 }).catch(() => {});
    await press(page, "Play", false);
    await screenIs(page, "playing");
    if ((await g(page)).musicOff) {                         // M turned it off with the effects, above: back on
      await press(page, "Pause", false); await press(page, "Music: off", false); await press(page, "Resume", false);
    }
    // The output is read 10 times over half a second (one read is 46 ms: it can fall between two notes).
    const listen = () => page.evaluate(async () => { let m = 0; for (let i = 0; i < 10; i++) { m = Math.max(m, window.game.output); await new Promise((r) => setTimeout(r, 50)); } return m; });
    await page.waitForTimeout(800);
    const live = { ...(await g(page)), output: await listen() };
    await press(page, "Pause", false);
    await page.waitForTimeout(800);
    const paused = { ...(await g(page)), output: await listen() };
    record("music: plays while playing, dips when paused", live.screen === "playing" && live.music.level > 0.15 && live.output > 0.003 && paused.music.level < live.music.level / 2,
      `playing: level ${live.music.level}, output rms ${live.output}; paused: level ${paused.music.level}, output rms ${paused.output}`);
    await press(page, "Music: on", false);
    const off = await g(page);
    await page.reload({ waitUntil: "load" });
    await page.waitForFunction(() => window.game?.ready === true, null, { timeout: 20000 }).catch(() => {});
    const offKept = (await g(page)).musicOff;
    await press(page, "Music: off", false).catch(() => {});
    record("music: the Music button turns it off and on, saved", off.musicOff && offKept && !(await g(page)).musicOff,
      `off after the button: ${off.musicOff}; still off after a reload: ${offKept}; on again after the button: ${!(await g(page)).musicOff}`);
    record("no errors (sound)", errors.length === 0, errors.length ? errors.slice(0, 3).join(" | ") : "none");
  } else record("sound levels", false, "not ready");
  await context.close();
}

await close();
await writeFile(path.join(OUT, "results.json"), JSON.stringify(checks, null, 2));
const failed = checks.filter((c) => !c.ok).length;
console.log(failed ? `\n${failed} of ${checks.length} checks FAILED (${FOLDER})` : `\nAll ${checks.length} checks passed (${FOLDER})`);
process.exit(failed ? 1 : 0);
