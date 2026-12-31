// Make a video from a JSON of scenes: page -> pictures -> mp4, with captions and voice.
//   node film.mjs demo OUT_FOLDER                 a whole 12 second example with sound, then checks it
//   node film.mjs video.json OUT_FOLDER           your video (voice and sound files lie next to video.json)
//   node film.mjs video.json OUT_FOLDER --at 1.5,4,9    only these seconds, as PNG, to look at while you build
//   node film.mjs any-page.html OUT_FOLDER        any page with window.seek(t) and window.FILM={seconds,fps,size:[w,h]}
// Needs: Node 20+, the package playwright with its Chromium, ffmpeg and ffprobe.
// Playwright installed globally: NODE_PATH="$(npm root -g)" node film.mjs ...
// Makes in OUT_FOLDER: video.html (plays alone), video.mp4, captions.srt, sheet.png (12 pictures of it).
import { createRequire } from 'node:module';
import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const stop = why => { console.error('WRONG: ' + why); process.exit(1); };
process.on('uncaughtException', e => stop(String(e.message).split('\n')[0]));      // one clear line, not a page of code
const run = (cmd, args) => {
  const r = spawnSync(cmd, args, { encoding: 'utf8' });
  if (r.error) stop(`${cmd} is not here (${r.error.code})`);
  if (r.status) stop(`${cmd}: ${r.stderr.trim().split('\n').slice(-3).join(' | ')}`);
  return r.stdout;
};
const lengthOf = f => Number(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]));

const [job, outArg, flag, list] = process.argv.slice(2);
if (!job || !outArg) stop('use: node film.mjs demo|video.json|page.html OUT_FOLDER [--at 1,2.5]');
const out = resolve(outArg); mkdirSync(out, { recursive: true });

// 1. the data. A scene with a voice file lasts as long as the voice, plus a breath (0.35 s, or "pause").
let page, sounds = [];
if (job.endsWith('.html')) { page = resolve(job); if (!existsSync(page)) stop('not found: ' + page); }
else {
  const file = job === 'demo' ? join(HERE, '..', 'references', 'noise-cancelling.json') : resolve(job);
  if (!existsSync(file)) stop('not found: ' + file);
  let v; try { v = JSON.parse(readFileSync(file, 'utf8')); } catch (e) { stop(`${job} is no proper JSON: ${e.message}`); }
  if (!v.scenes?.length || v.scenes.some(s => !s.say && !s.voice && !s.seconds)) stop('the file needs "scenes", each with "say", "voice" or "seconds"');
  v.size ??= [1280, 720]; v.fps ??= 30;
  const beside = job === 'demo' ? out : dirname(file);
  if (job === 'demo') writeFileSync(join(out, v.sound), hum(12, 8));
  let t = 0;
  for (const s of v.scenes) {
    if (s.voice) {
      s.spoken = lengthOf(join(beside, s.voice)); s.voiceAt ??= .15;
      s.seconds = Math.round((s.voiceAt + s.spoken + (s.pause ?? .35)) * v.fps) / v.fps;   // whole pictures only
      sounds.push({ file: join(beside, s.voice), at: t + s.voiceAt, volume: 1 });
    }
    s.seconds ??= Math.round(Math.max(2, (s.say || '').split(/\s+/).length / 145 * 60) * v.fps) / v.fps;  // no voice yet: 145 words a minute
    t += s.seconds;
  }
  if (v.sound) sounds.push({ file: join(beside, v.sound), at: 0, volume: v.soundVolume ?? .3 });
  page = join(out, 'video.html');
  const json = JSON.stringify(v).replace(/</g, '\\u003c');
  writeFileSync(page, readFileSync(join(HERE, 'player.html'), 'utf8')
    .replace(/(<script type="application\/json" id="data">).*?(<\/script>)/s, (_, a, b) => a + json + b));
}

// 2. the browser
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch {
  stop('playwright not found. In a folder of its own: npm i playwright && npx playwright install chromium. Installed globally: NODE_PATH="$(npm root -g)"');
}
// without this flag Chromium redraws only the changed part, and soft edges can differ by one step of grey
const browser = await chromium.launch({ args: ['--disable-partial-raster'] });
async function open() {
  const p = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => stop('the page says: ' + e.message));
  await p.goto(pathToFileURL(page) + '#film'); await p.evaluate(() => document.fonts.ready.then(() => 1));
  const film = await p.evaluate(() => window.FILM); if (!film) stop('the page has no window.FILM');
  await p.setViewportSize({ width: film.size[0], height: film.size[1] });
  const cdp = await p.context().newCDPSession(p);
  return { film, spill: () => p.evaluate(() => window.spill?.() ?? []),
    shot: async t => { await p.evaluate(t => { window.seek(t); }, t); return Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true })).data, 'base64'); },
    apart: (a, b) => p.evaluate(async two => {           // largest difference of two pictures, 0 to 255
      const [x, y] = await Promise.all(two.map(async s => {
        const m = new Image(); m.src = 'data:image/png;base64,' + s; await m.decode();
        const c = new OffscreenCanvas(m.width, m.height).getContext('2d'); c.drawImage(m, 0, 0); return c.getImageData(0, 0, m.width, m.height).data;
      }));
      return x.reduce((most, v, i) => Math.max(most, Math.abs(v - y[i])), 0);
    }, [a.toString('base64'), b.toString('base64')]) };
}
const { film, shot, spill } = await open(), { seconds, fps, size: [w, h] } = film, count = Math.round(seconds * fps);

if (flag === '--at') {
  if (!/^[\d.]+(,[\d.]+)*$/.test(list || '')) stop('write --at 1.5,4,9');
  for (const t of list.split(',').map(Number)) { const f = join(out, `at-${t.toFixed(2)}.png`); writeFileSync(f, await shot(t)); console.log(f); }
  await browser.close(); process.exit(0);
}

// 3. film every picture and hand it straight to ffmpeg (no thousands of files)
const mp4 = join(out, 'video.mp4');
const args = ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-framerate', String(fps), '-i', '-'];
for (const s of sounds) args.push('-i', s.file);
if (sounds.length) {
  const each = sounds.map((s, i) => `[${i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${s.volume},adelay=${Math.round(s.at * 1000)}:all=1[a${i}]`);
  args.push('-filter_complex', each.join(';') + ';' + sounds.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${sounds.length}:normalize=0,alimiter=limit=0.9:level=0,apad,atrim=0:${seconds}[a]`, '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '160k');
}
args.push('-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', mp4);
const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
ff.on('error', () => stop('ffmpeg is not here'));
ff.stdin.on('error', () => {});                       // ffmpeg stopped early: its own message and exit code tell why
const warned = new Set(), done = new Promise(ok => ff.on('close', ok)), hash = b => createHash('sha1').update(b).digest('hex'), first = [], kept = new Map();
for (let i = 0; i < count; i++) {
  const png = await shot(i / fps); first.push(hash(png)); if ((count - 1 - i) % 11 === 0) kept.set(i, png);
  if (i % (fps >> 1) === 0) for (const w of await spill()) if (!warned.has(w)) { warned.add(w); console.log(`LOOK: at ${(i / fps).toFixed(1)} s ${w}`); }
  if (!ff.stdin.write(png)) await Promise.race([new Promise(ok => ff.stdin.once('drain', ok)), done]);
}
ff.stdin.end(); if (await done) stop('ffmpeg could not make the video');

// 4. captions for the place where the video is shown
const clock = s => new Date(Math.round(s * 1000)).toISOString().slice(11, 23).replace('.', ',');
if (film.captions?.length) writeFileSync(join(out, 'captions.srt'), film.captions.map((c, i) => `${i + 1}\n${clock(c.a)} --> ${clock(c.b)}\n${c.text}\n`).join('\n'));

run('ffmpeg', ['-y', '-v', 'error', '-i', mp4, '-vf', `select='not(mod(n\\,${Math.max(1, Math.ceil(count / 12))}))',scale=${w > h ? 480 : 300}:-2,tile=${w > h ? '3x4' : '6x2'}:padding=6`, '-frames:v', '1', join(out, 'sheet.png')]);

// 5. checks. A second, fresh page is filmed backwards: any picture that needs the real time or the picture before it differs.
const again = await open(); const other = [];
for (const [i, png] of [...kept].reverse()) {
  const b = await again.shot(i / fps);
  if (hash(b) !== first[i] && await again.apart(png, b) > 2) other.push((i / fps).toFixed(2));   // 2 of 255: nobody can see it
}
await browser.close();
const info = JSON.parse(run('ffprobe', ['-v', 'error', '-count_packets', '-show_entries', 'stream=codec_type,width,height,nb_read_packets:format=duration', '-of', 'json', mp4]));
const pic = info.streams.find(s => s.codec_type === 'video');
if (pic.width !== w || pic.height !== h) stop(`size ${pic.width}x${pic.height}, wanted ${w}x${h}`);
if (Math.abs(info.format.duration - seconds) > 1.5 / fps + .03) stop(`length ${info.format.duration}, wanted ${seconds}`);
if (Number(pic.nb_read_packets) !== count) stop(`${pic.nb_read_packets} pictures, wanted ${count}`);
if (sounds.length && !info.streams.some(s => s.codec_type === 'audio')) stop('no sound in the video');
if (other.length) stop(`the pictures at ${other.reverse().join(', ')} s differ in the second run: something uses the real time, chance, or the picture before`);
if (new Set(first).size < 3) stop('nothing moves');
console.log(`GOOD: ${mp4}  ${w}x${h}, ${seconds.toFixed(2)} s, ${count} pictures, ${sounds.length} sound(s); ${kept.size} pictures filmed again backwards, all the same.\nLook at ${join(out, 'sheet.png')}`);

function hum(seconds, quietAt) {                       // the example's own sound: an engine, then the headphones work
  const rate = 24000, n = rate * seconds, b = Buffer.alloc(44 + n * 2); let seed = 7, low = 0;
  b.write('RIFF'); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24); b.writeUInt32LE(rate * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) {
    const t = i / rate, p = 2 * Math.PI * t; seed = (seed * 16807) % 2147483647; low += ((seed / 1073741823.5 - 1) - low) * .06;
    const loud = Math.min(1, t * 2, (seconds - t) * 4) * (1 - .95 / (1 + Math.exp(-(t - quietAt - 1.9) * 5)));
    b.writeInt16LE(Math.round(20000 * loud * (.4 * Math.sin(p * 88) + .25 * Math.sin(p * 176 + 1) + .12 * Math.sin(p * 264) + .8 * low)), 44 + i * 2);
  }
  return b;
}
