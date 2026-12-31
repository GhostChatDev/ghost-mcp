// Sound, music, pictures and video from the code skills. Every file is new: nothing is overwritten.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { REPOS } from "./catalog.mjs";
import { job } from "./jobs.mjs";
import { fresh, inside } from "./paths.mjs";
import { obj, str } from "./skills-tools.mjs";

const math = path.join(REPOS, "ghost-coding-math-skills");
const load = (rel) => import(pathToFileURL(path.join(math, rel)).href);
const int = { type: "integer" };

async function sounds() {
  return {
    ...(await load("skills/1-sound/game-sounds/scripts/sounds.mjs")).SOUNDS,
    ...(await load("skills/1-sound/robot-and-monster-voices/scripts/voices.mjs")).VOICES,
    ...(await load("skills/1-sound/weather-and-places/scripts/places.mjs")).PLACES,
  };
}

function save(project, file, ext, data) {
  if (path.extname(String(file)).toLowerCase() !== ext) throw new Error(`file must end in ${ext}`);
  const full = fresh(project, file);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, data, { flag: "wx" });
  return full;
}

const pick = (things, name, what) => {
  if (!Object.hasOwn(things, name)) throw new Error(`${name ? `No ${what} "${name}".` : `Say which ${what}.`} There is: ${Object.keys(things).join(", ")}`);
  return things[name];
};

export function mediaTools(project) {
  return [
    { name: "make_sound", writes: true, description: "Make a sound effect, voice or background loop as a WAV. Call with no arguments to get the names.",
      inputSchema: obj({ name: str, file: str, seed: int }),
      run: async ({ name, file, seed = 1 }) => {
        const all = await sounds();
        if (!name) return Object.keys(all).join(", ");
        const st = pick(all, name, "sound")(seed);
        const { wav, facts } = await load("lib/sound.mjs");
        save(project, file || `sounds/${name}-${seed}.wav`, ".wav", wav(st));
        return `Wrote ${file || `sounds/${name}-${seed}.wav`}: ${facts(st).seconds} s. Listen to it before using it.`;
      } },
    { name: "make_music", writes: true, description: "Make a music piece as a WAV: menu, battle, explore (loops) or victory.",
      inputSchema: obj({ name: str, file: str, seed: int }, ["name"]),
      run: async ({ name, file, seed = 1 }) => {
        const { TRACKS } = await load("skills/2-music/music-from-code/scripts/music.mjs");
        const st = pick(TRACKS, name, "piece")(seed);
        const { wav, facts } = await load("lib/sound.mjs");
        const out = file || `music/${name}-${seed}.wav`;
        save(project, out, ".wav", wav(st));
        return `Wrote ${out}: ${facts(st).seconds} s.`;
      } },
    { name: "check_loudness", description: "Measure the loudness of a WAV file or a folder of them and say which are too loud or too soft.",
      inputSchema: obj({ path: str }, ["path"]),
      run: async ({ path: given }) => {
        const full = inside(project, given);
        if (!fs.existsSync(full)) throw new Error(`${given} is not there.`);
        const files = fs.statSync(full).isDirectory() ? fs.readdirSync(full).filter((f) => f.endsWith(".wav")).map((f) => inside(project, path.join(full, f))) : [full];
        if (!files.length) throw new Error(`No .wav files in ${given}.`);
        const { readWav, loudness, wanted } = await load("skills/1-sound/mixing-and-loudness/scripts/levels.mjs");
        return files.map((f) => {
          const l = loudness(readWav(f)), w = wanted(path.basename(f, ".wav"));
          return `${path.basename(f)}: ${l.toFixed(1)} LUFS, wanted ${w}: ${Math.abs(l - w) <= 2 ? "fits" : l > w ? "too loud" : "too soft"}`;
        }).join("\n");
      } },
    { name: "make_picture", writes: true, description: "Draw an SVG: icon, landscape, pattern or title-card.",
      inputSchema: obj({ name: str, file: str, seed: int, title: str }, ["name"]),
      run: async ({ name, file, seed = 1, title }) => {
        const { PICTURES } = await load("skills/3-pictures/pictures-from-code/scripts/pictures.mjs");
        const text = pick(PICTURES, name, "picture")(seed, title);
        const out = file || `pictures/${name}-${seed}.svg`;
        save(project, out, ".svg", text);
        return `Wrote ${out}. Look at it before using it.`;
      } },
    { name: "make_video", writes: true, description: "Make a short MP4 drawn by code: scene title, bars or shapes. Needs ffmpeg. audio: a WAV in the project.",
      inputSchema: obj({ scene: str, file: str, seconds: { type: "number" }, title: str, values: { type: "array", items: { type: "number" }, minItems: 1, maxItems: 12 }, audio: str, seed: int }, ["scene", "file"]),
      run: async ({ scene, file, seconds = 4, title, values, audio, seed = 1 }) => {
        const { render, SCENES } = await load("skills/4-video/video-from-code/scripts/video.mjs");
        pick(SCENES, scene, "scene");
        if (path.extname(String(file)).toLowerCase() !== ".mp4") throw new Error("file must end in .mp4");
        const out = fresh(project, file);
        const sound = audio ? inside(project, audio) : undefined;
        if (sound && !fs.existsSync(sound)) throw new Error(`${audio} is not there.`);
        fs.mkdirSync(path.dirname(out), { recursive: true });
        return job(`rendering ${file}`, async () => {
          await render(scene, out, { seconds, seed, audio: sound, ...(title ? { title: String(title).slice(0, 40) } : {}), ...(values ? { values } : {}) });
          return `Wrote ${file}: ${seconds} s. Watch it before using it.`;
        });
      } },
  ];
}
