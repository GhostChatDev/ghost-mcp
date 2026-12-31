// A video from one HTML file, without Remotion: the page is put to a time, photographed, put to the next time.
//   node film-page.mjs demo OUT_FOLDER
//   node film-page.mjs film page.html video.mp4 [--seconds 6] [--size 1080x1920] [--fps 30] [--sound music.wav]
// The page can use CSS animations, element.animate(), or its own window.show(seconds) that draws that moment. No setTimeout, no Date,
// no Math.random without a fixed start: a frame must look the same every time. window.SECONDS in the page is used without --seconds.
// Needs ffmpeg and playwright (npm i -D playwright, then npx playwright install chromium). Exit 0: made, 1: wrong, 2: cannot run.
import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

function playwright() { // in the project, beside this file, or installed for the whole machine
  const places = [() => join(process.cwd(), "x.js"), () => import.meta.url, () => join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "x.js")];
  for (const place of places) try { return createRequire(place())("playwright"); } catch { /* next place */ }
  console.error("playwright is not here: npm i -D playwright"); process.exit(2);
}

export async function film(html, file, { seconds, width = 1080, height = 1920, fps = 30, sound } = {}) {
  const browser = await playwright().chromium.launch(), errors = [];
  try {
    const page = await browser.newPage({ viewport: { width, height } });
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(pathToFileURL(resolve(html)).href, { waitUntil: "load" });
    await page.evaluate(() => document.fonts.ready);
    seconds ??= await page.evaluate(() => window.SECONDS);
    if (!(seconds > 0)) throw new Error("say how long: --seconds, or window.SECONDS = 6 in the page");
    const frames = Math.round(seconds * fps);
    // the sound fades out in the last 0.4 s: a hard cut clicks. A little quieter, because aac makes sharp sounds up to 3 dB louder
    const maker = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", String(fps), "-i", "-", ...(sound ? ["-i", resolve(sound)] : []),
      "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
      ...(sound ? ["-af", `volume=0.8,afade=t=out:st=${Math.max(0, seconds - 0.4)}:d=0.4`, "-c:a", "aac", "-b:a", "192k", "-t", String(seconds)] : []), "-movflags", "+faststart", resolve(file)], { stdio: ["pipe", "ignore", "inherit"] });
    const finished = once(maker, "close");
    for (let f = 0; f < frames; f++) {
      await page.evaluate((t) => {
        for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }
        window.show?.(t);
        return new Promise((done) => requestAnimationFrame(() => done())); // one paint, so the photograph shows this moment
      }, f / fps);
      if (!maker.stdin.write(await page.screenshot({ type: "jpeg", quality: 95 }))) await once(maker.stdin, "drain");
    }
    maker.stdin.end();
    const [code] = await finished;
    if (code !== 0) throw new Error(`ffmpeg ended with ${code}`);
    if (errors.length) throw new Error(`error in the page: ${errors[0]}`);
    return { frames, seconds };
  } finally { await browser.close(); }
}

// The demo: a dry bed gets its water. CSS moves the letters, show() draws the water.
const DEMO = `<!doctype html><meta charset="utf-8"><title>Dry bed</title>
<style>
  * { margin: 0; box-sizing: border-box }
  body { width: 720px; height: 720px; overflow: hidden; background: #D8AE7C; color: #21140D; font: 800 92px/1 "Inter Display", Inter, "Arial Black", sans-serif; letter-spacing: -.04em }
  .line { position: absolute; left: 48px; overflow: hidden; padding-bottom: 16px }
  .line span { display: block; animation: up .55s cubic-bezier(.16, 1, .3, 1) both }
  @keyframes up { from { transform: translateY(115%) } }
  svg { position: absolute; inset: 0 } .wet { color: #fff }
</style>
<svg width="720" height="720"><path id="water" fill="#1C63C9"/></svg>
<div class="line" style="top:56px">Thursday</div>
<div class="line" style="top:150px"><span style="animation-delay:.1s">was dry.</span></div>
<div class="line wet" style="top:560px"><span style="animation-delay:1.35s">Take it?</span></div>
<script>
  window.SECONDS = 3;
  const ease = (x) => (x = Math.min(1, Math.max(0, x)), x < .5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2);
  window.show = (t) => {
    const top = 740 - 300 * ease((t - .7) / .8), swell = 16 * Math.max(0, 1 - Math.max(0, t - 1.2) / .9);
    let d = "M0 720";
    for (let x = 0; x <= 720; x += 20) d += " L" + x + " " + (top + swell * Math.sin(x / 90 + t * 7)).toFixed(2);
    document.getElementById("water").setAttribute("d", d + " L720 720 Z");
  };
</script>`;

const args = process.argv.slice(2), after = (w) => { const i = args.indexOf(w); return i < 0 ? undefined : args[i + 1]; };
try {
  if (args[0] === "demo" && args[1]) {
    mkdirSync(args[1], { recursive: true });
    const html = join(args[1], "dry-bed.html"), file = join(args[1], "dry-bed.mp4");
    writeFileSync(html, DEMO);
    const made = await film(html, file, { width: 720, height: 720 });
    const got = JSON.parse(execFileSync("ffprobe", ["-v", "error", "-count_frames", "-show_entries", "stream=nb_read_frames,width,height,pix_fmt", "-of", "json", file])).streams[0];
    const middle = (t) => execFileSync("ffmpeg", ["-v", "error", "-ss", String(t), "-i", file, "-frames:v", "1", "-vf", "crop=100:60:600:640,scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]);
    const before = middle(0.3), later = middle(2.5); // the lower right corner is earth first, water later
    if (Number(got.nb_read_frames) !== made.frames || got.width !== 720 || got.pix_fmt !== "yuv420p") throw new Error(`the file is not what was asked for: ${JSON.stringify(got)}`);
    if (!(before[0] > 180 && later[0] < 70 && later[2] > 160)) throw new Error(`the water did not come: ${[...before]} then ${[...later]}`);
    console.log(`DEMO OK: ${file}, ${made.frames} frames, ${made.seconds} s`);
  } else if (args[0] === "film" && args[2]) {
    if (!existsSync(args[1])) { console.error(`no file ${args[1]}`); process.exit(2); }
    const [width, height] = (after("--size") ?? "1080x1920").split("x").map(Number);
    if (!(width > 0 && height > 0) || width % 2 || height % 2) { console.error("--size needs two even numbers, for example 1080x1920"); process.exit(2); }
    const fps = Number(after("--fps") ?? 30), seconds = after("--seconds") && Number(after("--seconds")), sound = after("--sound"), folder = dirname(resolve(args[2]));
    const wrong = !(fps > 0 && fps <= 120) ? "--fps needs a number, for example 30" : args.includes("--seconds") && !(seconds > 0) ? "--seconds needs a number, for example 6"
      : sound && !existsSync(sound) ? `no file ${sound}` : !existsSync(folder) ? `no folder ${folder}` : "";
    if (wrong) { console.error(wrong); process.exit(2); }
    const made = await film(args[1], args[2], { seconds, width, height, fps, sound });
    console.log(`${args[2]}: ${made.frames} frames, ${made.seconds} s`);
  } else { console.error("node film-page.mjs demo OUT | film page.html video.mp4 [--seconds N] [--size 1080x1920] [--fps 30] [--sound file.wav]"); process.exit(2); }
} catch (e) { console.error(e.message.split("\n")[0]); process.exit(1); }
