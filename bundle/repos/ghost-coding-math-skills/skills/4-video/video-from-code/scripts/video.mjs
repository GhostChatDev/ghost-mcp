// Short videos drawn pixel by pixel: a title, moving bars, or floating shapes. ffmpeg turns the frames into an MP4.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import { once } from "node:events";
import { pathToFileURL } from "node:url";
import { random } from "../../../../lib/sound.mjs";

export const W = 640, H = 360, FPS = 30;
// a 5 x 7 letter set: each row is five bits
const FONT = { A: "0E11111F111111", B: "1E11111E11111E", C: "0E11101010110E", D: "1E11111111111E", E: "1F10101E10101F", F: "1F10101E101010", G: "0E11101711110F", H: "1111111F111111", I: "0E04040404040E", J: "0702020202120C", K: "11121418141211", L: "1010101010101F", M: "111B1515111111", N: "11111915131111", O: "0E11111111110E", P: "1E11111E101010", Q: "0E11111115120D", R: "1E11111E141211", S: "0F10100E01011E", T: "1F040404040404", U: "1111111111110E", V: "11111111110A04", W: "1111111515150A", X: "11110A040A1111", Y: "11110A04040404", Z: "1F01020408101F",
  0: "0E11131519110E", 1: "040C040404040E", 2: "0E11010204081F", 3: "1F02040201110E", 4: "02060A121F0202", 5: "1F101E0101110E", 6: "0608101E11110E", 7: "1F010204080808", 8: "0E11110E11110E", 9: "0E11110F01020C", "!": "04040404040004", "?": "0E110102040004", ".": "00000000000004", "-": "0000001F000000", " ": "00000000000000" };

function canvas() {
  const data = Buffer.alloc(W * H * 3);
  const rect = (x, y, w, h, [r, g, b]) => { for (let j = Math.max(0, y | 0); j < Math.min(H, (y + h) | 0); j++) for (let i = Math.max(0, x | 0); i < Math.min(W, (x + w) | 0); i++) { const k = (j * W + i) * 3; data[k] = r; data[k + 1] = g; data[k + 2] = b; } };
  const disc = (cx, cy, rad, col) => { for (let y = -rad; y <= rad; y++) { const half = Math.floor(Math.sqrt(rad * rad - y * y)); rect(cx - half, cy + y, half * 2 + 1, 1, col); } };
  const text = (words, cx, y, size, col) => { const s = String(words).toUpperCase(); let x = Math.round(cx - (s.length * 6 - 1) * size / 2); for (const c of s) { const g = FONT[c] || FONT["?"]; for (let row = 0; row < 7; row++) { const bits = parseInt(g.slice(row * 2, row * 2 + 2), 16); for (let col5 = 0; col5 < 5; col5++) if (bits & (16 >> col5)) rect(x + col5 * size, y + row * size, size, size, col); } x += 6 * size; } };
  return { data, rect, disc, text };
}
const ease = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
const BACK = [18, 22, 38], PAPER = [240, 236, 226], ACCENT = [255, 176, 64], COOL = [80, 180, 220];

export const SCENES = {
  title: (t, { title = "YOUR TITLE", seed = 1 }) => {
    const c = canvas(), r = random(seed); c.rect(0, 0, W, H, BACK);
    for (let i = 0; i < 40; i++) { const x = r() * W, y = r() * H, v = 8 + r() * 30; c.disc(Math.round((x + t * v) % W), Math.round(y), 1 + Math.floor(r() * 3), COOL); }
    const size = Math.max(2, Math.min(10, Math.floor((W - 60) / (String(title).length * 6)))), rise = 1 - ease(t / 0.8);
    c.text(title, W / 2, Math.round(H / 2 - size * 4 + rise * 200), size, PAPER);
    const bar = 220 * ease((t - 0.6) / 0.8); c.rect(W / 2 - bar / 2, H / 2 + size * 5 + 8, bar, 6, ACCENT);
    return c.data;
  },
  bars: (t, { values = [3, 7, 5, 9], title = "RESULTS" }) => {
    const c = canvas(); c.rect(0, 0, W, H, BACK); c.text(title, W / 2, 24, 4, PAPER);
    const top = Math.max(1, ...values), wide = Math.floor(520 / values.length);
    values.forEach((v, i) => { const h = Math.round(220 * (v / top) * ease((t - i * 0.15) / 0.9)); const x = 60 + i * wide; c.rect(x + 8, 320 - h, wide - 16, h, i % 2 ? COOL : ACCENT); if (h > 20) c.text(String(v), x + wide / 2, 320 - h - 22, 2, PAPER); });
    c.rect(52, 320, 536, 3, PAPER);
    return c.data;
  },
  shapes: (t, { seed = 1 }) => {
    const c = canvas(), r = random(seed); c.rect(0, 0, W, H, BACK);
    for (let i = 0; i < 24; i++) { const x = r() * W, y = r() * H, rad = 6 + Math.floor(r() * 34), a = r() * 6.3, col = r() < 0.5 ? ACCENT : COOL; c.disc(Math.round(x + Math.sin((t / 4) * Math.PI * 2 + a) * 30), Math.round(y + Math.cos((t / 4) * Math.PI * 2 + a) * 18), rad, col); }
    return c.data;
  },
};

export async function render(scene, file, { seconds = 4, audio, ffmpeg = "ffmpeg", ...options } = {}) {
  const draw = SCENES[scene];
  if (!draw) throw new Error(`No scene ${scene}. There is: ${Object.keys(SCENES).join(", ")}`);
  if (!(seconds > 0 && seconds <= 60)) throw new Error("seconds must be between 0 and 60");
  if (spawnSync(ffmpeg, ["-version"]).status !== 0) throw new Error("ffmpeg is needed for a video file. It is free: ffmpeg.org");
  const args = ["-loglevel", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", `${W}x${H}`, "-r", String(FPS), "-i", "-",
    ...(audio ? ["-i", audio] : []), "-t", String(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p", ...(audio ? ["-c:a", "aac"] : []), "-movflags", "+faststart", file];
  const child = spawn(ffmpeg, args, { stdio: ["pipe", "ignore", "pipe"] });
  let said = ""; child.stderr.on("data", (d) => (said += d));
  child.stdin.on("error", () => {});
  const closed = once(child, "close");
  const frames = Math.round(seconds * FPS);
  for (let i = 0; i < frames && child.exitCode === null; i++) if (!child.stdin.write(draw(i / FPS, options))) await Promise.race([once(child.stdin, "drain"), closed]);
  child.stdin.end();
  const [code] = await closed;
  if (code !== 0) throw new Error(`ffmpeg failed: ${said.slice(-400)}`);
  return { frames, seconds, file };
}

if (process.argv[1] && pathToFileURL(fs.realpathSync(process.argv[1])).href === import.meta.url) {
  const [what = "list", scene, file, seconds = "4", title] = process.argv.slice(2);
  if (what === "list") console.log(Object.keys(SCENES).join("\n"));
  else if (what === "make" && scene && file) render(scene, file, { seconds: Number(seconds), ...(title ? { title } : {}) }).then((r) => console.log(`${r.file}: ${r.frames} frames`), (e) => { console.error(e.message); process.exit(1); });
  else if (what === "check") {
    const bad = [];
    for (const [k, draw] of Object.entries(SCENES)) {
      const a = draw(0.5, {});
      if (!a.equals(draw(0.5, {}))) bad.push(`${k}: not the same twice`);
      if (a.equals(draw(3, {}))) bad.push(`${k}: nothing moves`);
      if (new Set(a).size < 3) bad.push(`${k}: blank`);
    }
    console.log(bad.join("\n") || `OK: ${Object.keys(SCENES).length} scenes`);
    process.exit(bad.length ? 1 : 0);
  } else { console.log("list, make <scene> <file.mp4> [seconds] [title] or check"); process.exit(1); }
}
