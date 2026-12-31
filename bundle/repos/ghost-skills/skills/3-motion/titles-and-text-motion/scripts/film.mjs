// Films a page that has a clock, picture by picture. The page must offer window.film = { length, fps, width, height, seek(t), check?() }.
//   node film.mjs demo OUT_FOLDER                     titles.html: a small video, a sheet of pictures, a tall picture, all checks
//   node film.mjs film PAGE.html OUT.mp4 [options]    the real video
//   node film.mjs sheet PAGE.html OUT.png [options]   16 pictures of the whole length on one sheet, and the checks of the demo
// Options: --size 1080x1920  --fps 30  --scale 0.5  --from 2  --to 5  --sound voice.wav  --clear (see-through: OUT.mov, to lay over a video)
// Needs Node 22, playwright with its Chromium, and ffmpeg. Global playwright: NODE_PATH=$(npm root -g) node film.mjs ...
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const stop = why => { console.log('WRONG: ' + why); process.exit(1) }
process.on('uncaughtException', e => stop(String(e.message).split('\n')[0]))      // one clear line, not a page of code
let chromium
try { ({ chromium } = createRequire(import.meta.url)('playwright')) } catch { stop('playwright not found. Installed globally: NODE_PATH="$(npm root -g)" in front. Else in a folder of its own: npm i playwright && npx playwright install chromium') }
const [job, ...rest] = process.argv.slice(2), files = [], opt = {}
for (let i = 0; i < rest.length; i++) rest[i] === '--clear' ? opt.clear = true : rest[i].startsWith('--') ? opt[rest[i].slice(2)] = rest[++i] : files.push(rest[i])
if (!['demo', 'film', 'sheet'].includes(job) || files.length < (job === 'demo' ? 1 : 2)) { console.log('Use: node film.mjs demo OUT_FOLDER | film PAGE OUT.mp4 | sheet PAGE OUT.png (see the top of the file)'); process.exit(2) }
for (const f of [job === 'demo' ? null : files[0], opt.sound]) if (f && !existsSync(f)) stop('not found: ' + f)
if (opt.size && !/^\d{3,4}x\d{3,4}$/.test(opt.size)) stop('write --size 1080x1920')

async function open(browser, page, { size = '1920x1080', scale = 1, clear } = {}) {
  const [width, height] = size.split('x').map(Number)
  const tab = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: +scale })
  tab.on('pageerror', e => { console.log('WRONG page error:', e.message); process.exitCode = 1 })
  await tab.goto(`${pathToFileURL(resolve(page))}?film=1&size=${size}${clear ? '&clear=1' : ''}`)
  if (!await tab.evaluate(() => !!window.film?.seek)) stop(`${page} has no window.film with seek(t), see the top of titles.html`)
  await tab.evaluate(() => window.film.ready)
  return tab
}
async function picture(tab, t, clear) {
  await tab.evaluate(t => { window.film.seek(t) }, t)       // braces: nothing big is handed back
  return tab.screenshot(clear ? { type: 'png', omitBackground: true } : { type: 'jpeg', quality: 95 })
}
// Feeds pictures to ffmpeg one by one. No picture is lost, however slow the machine is.
async function intoFfmpeg(args, pictures) {
  const p = spawn('ffmpeg', ['-y', '-v', 'error', ...args], { stdio: ['pipe', 'inherit', 'inherit'] }), end = once(p, 'close')
  let n = 0
  for await (const pic of pictures) { n++; if (!p.stdin.write(pic)) await once(p.stdin, 'drain') }
  p.stdin.end()
  if ((await end)[0]) throw new Error('ffmpeg failed')
  return n
}
async function film(browser, page, out, o) {
  const tab = await open(browser, page, o), info = await tab.evaluate(() => ({ length: film.length, fps: film.fps }))
  const fps = +(o.fps || info.fps), from = +(o.from || 0), n = Math.round((+(o.to || info.length) - from) * fps)
  async function* all() { for (let i = 0; i < n; i++) yield picture(tab, from + i / fps, o.clear) }
  const code = o.clear ? ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le'] : ['-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
  if (!(n > 0)) stop('nothing to film: look at --from, --to and --fps')
  await intoFfmpeg(['-f', 'image2pipe', '-framerate', String(fps), '-c:v', o.clear ? 'png' : 'mjpeg', '-i', '-', ...(o.sound ? ['-i', o.sound, '-af', 'apad', '-c:a', 'aac', '-shortest'] : []), ...code, '-r', String(fps), out], all())
  await tab.close()
  console.log(`${out}: ${n} pictures, ${(n / fps).toFixed(2)} s`)
}
async function sheet(browser, page, out, o, times) {
  const tab = await open(browser, page, o), length = await tab.evaluate(() => film.length)
  times ||= Array.from({ length: 16 }, (_, i) => (i + .5) * length / 16)
  const wide = 4, cell = o.size && +o.size.split('x')[1] > +o.size.split('x')[0] ? 240 : 480
  async function* all() { for (const t of times) yield picture(tab, t) }
  await intoFfmpeg(['-f', 'image2pipe', '-framerate', '1', '-c:v', 'mjpeg', '-i', '-', '-vf', `scale=${cell}:-2,tile=${wide}x${Math.ceil(times.length / wide)}:padding=6:color=white`, '-frames:v', '1', out], all())
  await tab.close()
  console.log(`${out}: pictures at ${times.map(t => t.toFixed(2)).join(' ')} s`)
}
async function test(browser, page, o) {
  const tab = await open(browser, page, o); let good = true
  for (const c of await tab.evaluate(() => film.check?.() || [])) {
    good &&= c.ok
    console.log(`${c.ok ? 'ok   ' : 'WRONG'} "${c.text}" stands ${c.have} s, needs ${c.need} s; free edges left right top bottom ${c.edges.join(' ')}`)
  }
  const mid = await tab.evaluate(() => film.length * .25), a = await picture(tab, mid); await picture(tab, mid * 3)
  const same = a.equals(await picture(tab, mid)); good &&= same
  console.log(`${same ? 'ok   ' : 'WRONG'} the same second gives the same picture, whatever was shown before`)
  await tab.close()
  return good
}

const browser = await chromium.launch()
try {
  if (job === 'film') await film(browser, files[0], files[1], opt)
  else if (job === 'sheet') { await sheet(browser, files[0], files[1], opt); if (!await test(browser, files[0], opt)) process.exitCode = 1 }
  else {
    const page = join(dirname(fileURLToPath(import.meta.url)), 'titles.html'), out = files[0]
    mkdirSync(out, { recursive: true })
    const wide = await test(browser, page, {}), tall = await test(browser, page, { size: '1080x1920' })
    await sheet(browser, page, join(out, 'titles-sheet.png'), { scale: .5 }, [.8, 1.1, 1.4, 1.9, 3, 5.6, 6.25, 6.45, 8, 9.6, 10.45, 11.3, 11.8, 12.3, 12.85, 13.4])
    await sheet(browser, page, join(out, 'titles-tall-sheet.png'), { size: '1080x1920', scale: .4 }, [1.2, 3, 8, 13.4])
    await film(browser, page, join(out, 'titles-small.mp4'), { scale: .5, fps: 15 })
    const t = await open(browser, page, { scale: 1 }); writeFileSync(join(out, 'title-full-size.jpg'), await picture(t, 2.6))
    if (!wide || !tall) process.exitCode = 1
  }
} finally { await browser.close() }
