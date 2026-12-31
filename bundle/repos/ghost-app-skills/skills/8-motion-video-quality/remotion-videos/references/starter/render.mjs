// Pictures and videos from code, without the studio:
//   node render.mjs still                 out/cover.png
//   node render.mjs one [Composition]     out/<Composition>.mp4
//   node render.mjs all                   one video for every entry of customers.json, out/<id>.mp4
// Exit 0: made, 1: one or more were wrong, 2: cannot start. Needs Node 22.18 or newer, which reads src/data.ts as it is.
// BROWSER=/path/to/chrome-headless-shell uses a browser that is there. Without it Remotion downloads one.
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { bundle } from "@remotion/bundler";
import { openBrowser, renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import { recapSchema } from "./src/data.ts";

const [what = "one", id = "WeekRecap"] = process.argv.slice(2);
const browserExecutable = process.env.BROWSER ?? null;
const cores = Number(process.env.CORES ?? 2);           // each one is a browser tab: about 300 MB of memory
const stop = (words) => { console.error(words); process.exit(2); };
if (!["still", "one", "all"].includes(what)) stop("node render.mjs still | one [Composition] | all");
if (!existsSync("public/music.wav")) stop("First: node make-sound.mjs");
if (browserExecutable && !existsSync(browserExecutable)) stop(`BROWSER: no file ${browserExecutable}`);

// All customers are looked at before the slow part. One bad entry does not stop the others.
const jobs = []; let failed = 0;
if (what === "all") {
  let list;
  try { list = JSON.parse(readFileSync("customers.json", "utf8")); } catch (error) { stop(`customers.json: ${error.message}`); }
  if (!Array.isArray(list)) stop("customers.json: a list [ ... ] is wanted");
  for (const [i, { id: customer, ...rest }] of list.map((entry) => entry ?? {}).entries()) {
    const name = typeof customer === "string" && /^[a-z0-9-]{1,40}$/.test(customer) ? customer : null;
    const data = recapSchema.safeParse({ ...rest, voice: null, captions: [] });
    const faults = [!name && "id: only a-z, 0-9 and - , 40 at most", jobs.some((j) => j.name === name) && `id: ${name} is there twice`,
      ...(data.error?.issues ?? []).map((x) => `${x.path.join(".")}: ${x.message}`)].filter(Boolean);
    if (faults.length) { failed++; console.error(`entry ${i + 1}${name ? ` (${name})` : ""} is left out. ${faults.join("; ")}`); } else jobs.push({ name, data: data.data });
  }
  if (!jobs.length) { console.error("nothing to render"); process.exit(1); }
}
mkdirSync("out", { recursive: true });

const serveUrl = await bundle({ entryPoint: "./src/index.ts" });   // once, not once per video
const browser = await openBrowser("chrome", { browserExecutable });
const base = { serveUrl, browserExecutable, puppeteerInstance: browser, logLevel: "error" };

async function video(name, inputProps, file) {
  const composition = await selectComposition({ ...base, id: name, inputProps }); // checks the data and works out the length
  const began = Date.now();
  await renderMedia({ ...base, composition, inputProps, codec: "h264", crf: 18, colorSpace: "bt709", audioCodec: "aac", concurrency: cores, outputLocation: file });
  console.log(`${file}  ${composition.durationInFrames} frames in ${((Date.now() - began) / 1000).toFixed(1)} s`);
}

try {
  if (what === "still") {
    const composition = await selectComposition({ ...base, id });
    await renderStill({ ...base, composition, frame: 48, output: "out/cover.png" });
    console.log("out/cover.png");
  } else if (what === "one") await video(id, {}, `out/${id}.mp4`);
  else for (const { name, data } of jobs) {
    try { await video("WeekRecap", data, `out/${name}.mp4`); } catch (error) { failed++; console.error(`${name}: ${error.message}`); }
  }
} catch (error) { failed++; console.error(error.message.split("\n")[0]); }
finally { await browser.close({ silent: false }); }
process.exit(failed ? 1 : 0);
