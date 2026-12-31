// Looks at a finished video: size, length, color, empty or frozen parts, loudness, and one sheet of pictures to look at.
//   node check-video.mjs demo OUT_FOLDER                         makes a good and a bad video and checks both
//   node check-video.mjs look video.mp4 OUT_FOLDER [--seconds 14.4] [--silent]     --silent: it has no sound on purpose
// Needs ffmpeg and ffprobe. Exit 0: fine, 1: something to mend, 2: cannot run.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync } from "node:fs";
import { basename, extname, join } from "node:path";

const run = (program, args) => {
  const r = spawnSync(program, args, { maxBuffer: 1 << 29 });
  if (r.error) { console.error(`${program} is not here. Install ffmpeg.`); process.exit(2); }
  if (r.status !== 0) throw new Error(`${program}: ${r.stderr.toString().trim().split("\n").slice(-2).join(" ")}`);
  return r;
};
const SIDE = 48, BYTES = SIDE * SIDE * 3; // every frame as a small picture is enough to see "empty" and "stands still"

export function look(file, out, { seconds, silent } = {}) {
  const bad = [], note = [];
  const info = JSON.parse(run("ffprobe", ["-v", "error", "-show_streams", "-show_format", "-of", "json", file]).stdout);
  const v = info.streams.find((s) => s.codec_type === "video"), a = info.streams.find((s) => s.codec_type === "audio");
  if (!v) return { bad: ["no picture in this file"], note: ["not a video"] };
  const [x, y] = v.r_frame_rate.split("/").map(Number), fps = x / y;
  if (v.width % 2 || v.height % 2) bad.push(`size ${v.width} x ${v.height}: both numbers must be even`);
  if (extname(file) === ".mp4" && v.pix_fmt !== "yuv420p") bad.push(`colors are stored as ${v.pix_fmt}: some players show nothing or pale colors, use yuv420p`);

  const raw = run("ffmpeg", ["-v", "error", "-i", file, "-vf", `scale=${SIDE}:${SIDE}:flags=area`, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]).stdout;
  const n = Math.floor(raw.length / BYTES), length = n / fps;
  note.push(`${v.width} x ${v.height}, ${fps} frames a second, ${n} frames, ${length.toFixed(2)} s, ${a ? "with" : "no"} sound`);
  if (seconds && Math.abs(length - seconds) > 0.1) bad.push(`${length.toFixed(2)} s long, it should be ${seconds} s`);

  const empty = [], still = [false];
  for (let f = 0; f < n; f++) {
    const at = f * BYTES; let far = 0, moved = 0;
    for (let i = 0; i < BYTES; i++) {
      far = Math.max(far, Math.abs(raw[at + i] - raw[at + (i % 3)]));
      if (f) moved = Math.max(moved, Math.abs(raw[at + i] - raw[at - BYTES + i]));
    }
    empty.push(far < 12); if (f) still.push(moved < 10);
  }
  const stretch = (list) => { let best = 0, from = 0, now = 0; list.forEach((on, i) => { now = on ? now + 1 : 0; if (now > best) { best = now; from = i - now + 1; } }); return { long: best / fps, from: from / fps }; };
  if (empty[0]) bad.push("the first picture is empty: that is what a feed shows before it plays. Start with something already there");
  const e = stretch(empty), s = stretch(still);
  if (e.long > 0.5) bad.push(`one flat color for ${e.long.toFixed(1)} s from ${e.from.toFixed(1)} s on`);
  if (s.long > 3) bad.push(`nothing moves for ${s.long.toFixed(1)} s from ${s.from.toFixed(1)} s on`);
  let hold = 0; while (hold < n - 1 && still[n - 1 - hold]) hold++;
  if (hold / fps < 0.8) bad.push(`the last picture stands for ${(hold / fps).toFixed(1)} s only: nobody can read what to do next, give it 1.5 to 2.5 s`);

  if (a) {
    const text = run("ffmpeg", ["-hide_banner", "-nostats", "-i", file, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"]).stderr.toString();
    const loud = Number(text.match(/ I:\s+(-?[\d.]+|-inf)/g)?.at(-1)?.split(/\s+/).at(-1)), peak = Number(text.match(/Peak:\s+(-?[\d.]+)/)?.[1] ?? NaN);
    note.push(`loudness ${loud} LUFS, loudest point ${peak} dBFS`);
    if (!(loud > -40)) bad.push("the sound track is silent");
    else if (loud < -24) bad.push(`quiet: ${loud} LUFS. Phones and feeds expect about -14 to -18`);
    else if (loud > -11) bad.push(`too loud: ${loud} LUFS. Aim for -14 to -18`);
    if (peak > -0.5) bad.push(`it clips: loudest point ${peak} dBFS, keep 1 dB free`);
  } else if (!silent) bad.push("no sound track (add --silent if that is meant)");

  mkdirSync(out, { recursive: true });
  const sheet = join(out, `${basename(file, extname(file))}-sheet.png`), wide = v.width > v.height ? 320 : 200;
  const each = Math.max(1, Math.floor(n / 24)); // 24 pictures, spread over the whole length
  run("ffmpeg", ["-v", "error", "-y", "-i", file, "-vf", `select=not(mod(n\\,${each})),scale=${wide}:-2,tile=${wide === 320 ? "4x6" : "8x3"}:padding=6`, "-frames:v", "1", "-update", "1", sheet]);
  note.push(`look at ${sheet}: 24 pictures, one every ${(each / fps).toFixed(2)} s`);
  return { bad, note };
}

const say = (file, { bad, note }) => { console.log(`${file}\n  ${note.join("\n  ")}`); for (const b of bad) console.log(`  MEND: ${b}`); if (!bad.length) console.log("  OK"); };
const [what, one, two] = process.argv.slice(2), after = (w) => { const i = process.argv.indexOf(w); return i < 0 ? undefined : Number(process.argv[i + 1]); };
if (what === "demo" && one) {
  mkdirSync(one, { recursive: true });
  const good = join(one, "good.mp4"), wrong = join(one, "bad.mp4");
  run("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=540x960:rate=30:duration=2,tpad=stop_mode=clone:stop_duration=1.5", "-f", "lavfi", "-i", "sine=f=330:d=3.5,volume=0.9dB",
    "-pix_fmt", "yuv420p", "-shortest", good]);
  run("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xF6C22F:size=540x960:rate=30:duration=1,tpad=stop_mode=add:stop_duration=0", "-f", "lavfi", "-i", "sine=f=330:d=1,volume=-12dB",
    "-pix_fmt", "yuv444p", "-shortest", wrong]);
  const a = look(good, one, { seconds: 3.5 }), b = look(wrong, one);
  say(good, a); say(wrong, b);
  const wanted = ["stored as yuv444p", "first picture is empty", "one flat color", "quiet"];
  const missed = wanted.filter((w) => !b.bad.some((t) => t.includes(w)));
  if (a.bad.length || missed.length) { console.error(`DEMO WRONG: ${[...a.bad, ...missed.map((m) => `not found: ${m}`)].join("; ")}`); process.exit(1); }
  console.log("DEMO OK: the good one passes, four faults found in the bad one");
} else if (what === "look" && one && two) {
  if (!existsSync(one)) { console.error(`no file ${one}`); process.exit(2); }
  let r; try { r = look(one, two, { seconds: after("--seconds"), silent: process.argv.includes("--silent") }); } catch (e) { console.error(`cannot read ${one} as a video. ${e.message}`); process.exit(2); }
  say(one, r); process.exit(r.bad.length ? 1 : 0);
} else { console.error("node check-video.mjs demo OUT | look video.mp4 OUT [--seconds N] [--silent]"); process.exit(2); }
