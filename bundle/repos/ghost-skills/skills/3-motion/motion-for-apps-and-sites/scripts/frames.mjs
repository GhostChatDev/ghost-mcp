// Pictures of a page's motion at exact times, on one sheet, and a check of what is being animated.
//   node frames.mjs demo OUT_FOLDER                                   the seed app: every move, less motion, and a bad page that must be caught
//   node frames.mjs tap PAGE.html OUT.png --tap '#open' [options]     what happens in the 400 ms after a tap
//   node frames.mjs press PAGE.html OUT.png --tap '#save'             finger down and held
//   node frames.mjs load PAGE.html OUT.png                            the first moments of a page
// Options: --before '#menu,#item2' (tapped first)  --at 0,60,120,200,300,400  --size 390x844  --calm (person asked for less motion)  --wait 500 (ms of real time first)
// It stops the clock of all CSS and Web Animations and sets it by hand, so a slow machine shows the same moments.
// Motion made with requestAnimationFrame or a canvas is not seen: give such a page its own clock.
// Needs Node 22 and playwright with its Chromium. Global playwright: NODE_PATH=$(npm root -g) node frames.mjs ...
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const stop = why => { console.log('WRONG: ' + why); process.exit(1) }
process.on('uncaughtException', e => stop(String(e.message).split('\n')[0]))      // one clear line, not a page of code
let chromium
try { ({ chromium } = createRequire(import.meta.url)('playwright')) } catch { stop('playwright not found. Installed globally: NODE_PATH="$(npm root -g)" in front. Else in a folder of its own: npm i playwright && npx playwright install chromium') }
const [job, ...rest] = process.argv.slice(2), files = [], opt = {}
for (let i = 0; i < rest.length; i++) rest[i] === '--calm' ? opt.calm = true : rest[i].startsWith('--') ? opt[rest[i].slice(2)] = rest[++i] : files.push(rest[i])
if (!['demo', 'tap', 'press', 'load'].includes(job) || files.length < (job === 'demo' ? 1 : 2) || (['tap', 'press'].includes(job) && !opt.tap)) { console.log('Use: node frames.mjs demo OUT_FOLDER | tap PAGE OUT.png --tap SELECTOR | press ... | load PAGE OUT.png (see the top of the file)'); process.exit(2) }
const web = page => /^https?:/.test(page)
if (job !== 'demo' && !web(files[0]) && !existsSync(files[0])) stop('not found: ' + files[0])

async function open(browser, page, { size = '390x844', calm } = {}) {
  const [width, height] = size.split('x').map(Number)
  const tab = await browser.newPage({ viewport: { width, height }, reducedMotion: calm ? 'reduce' : 'no-preference' })
  tab.on('pageerror', e => { console.log('WRONG page error:', e.message); process.exitCode = 1 })
  await tab.goto(web(page) ? page : pathToFileURL(resolve(page)).href)
  return tab
}
// Lets everything that is running come to its end.
const settle = tab => tab.evaluate(async () => {
  for (let i = 0; i < 6; i++) {
    for (const a of document.getAnimations()) if (a.effect.getComputedTiming().endTime !== Infinity) a.finish()
    await new Promise(r => setTimeout(r, 20))
  }
})
// Does something, stops the clock at once, takes a picture at each time, and tells what moves.
async function film(tab, act, times, wait = 0) {
  await tab.evaluate(() => { window.__old = new Set(document.getAnimations().filter(a => a.playState !== 'running')) })
  await act()
  if (wait) await tab.waitForTimeout(wait)
  const moves = await tab.evaluate(async () => {
    await null
    window.__now = document.getAnimations().filter(a => !window.__old.has(a))
    for (const a of window.__now) a.pause()
    await Promise.all(window.__now.map(a => a.ready))
    return window.__now.map(a => {
      const e = a.effect, t = e.getComputedTiming(), keys = e.getKeyframes(), n = e.target
      const props = [...new Set(keys.flatMap(k => Object.keys(k)))].filter(p => !['offset', 'computedOffset', 'easing', 'composite'].includes(p))
      const changed = props.filter(p => new Set(keys.map(k => k[p])).size > 1)
      return { who: n.id ? '#' + n.id : n.tagName.toLowerCase() + (n.classList[0] ? '.' + n.classList[0] : ''), props: changed, delay: t.delay, time: t.duration, loops: t.endTime === Infinity, even: t.easing === 'linear' && keys.every(k => k.easing === 'linear') }
    })
  })
  const shots = []
  for (const t of times) {
    await tab.evaluate(t => { for (const a of window.__now) a.currentTime = t; return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))) }, t)
    shots.push({ t, pic: await tab.screenshot({ type: 'jpeg', quality: 90 }) })
  }
  await tab.evaluate(() => { for (const a of window.__now) a.play() })
  return { shots, moves }
}
const LAYOUT = /^(width|height|top|left|right|bottom|inset|margin|padding|font|line|gap|flex|grid|border.*Width|max|min)/
function judge(name, moves, calm) {
  const wrong = []
  if (!moves.length) wrong.push('nothing moves')
  for (const m of moves) {
    const costly = m.props.filter(p => LAYOUT.test(p)), flies = m.props.some(p => /^(transform|translate|scale|rotate)$/.test(p))
    if (costly.length) wrong.push(`${m.who} animates ${costly.join(', ')}: the page is laid out again for each picture, use transform`)
    if (!m.loops && m.delay + m.time > 700) wrong.push(`${m.who} needs ${m.delay + m.time} ms, 700 is the most`)
    if (!m.loops && m.even && flies && m.time > 100) wrong.push(`${m.who} moves at one even speed, give it a curve`)
    if (calm && flies && !m.loops) wrong.push(`${m.who} still flies although less motion was asked for`)
  }
  const last = Math.max(0, ...moves.filter(m => !m.loops).map(m => m.delay + m.time))
  console.log(wrong.length ? `WRONG ${name}: ${[...new Set(wrong)].join('; ')}` : `ok    ${name}: ${moves.length} thing(s) move, done after ${last} ms, only ${[...new Set(moves.flatMap(m => m.props))].join(', ') || 'nothing'}`)
  return !wrong.length
}
// All pictures on one sheet: a row for each move, the time over each picture.
async function sheet(browser, rows, out, cell = 200) {
  const most = Math.max(...rows.map(r => r.shots.length)), tab = await browser.newPage({ viewport: { width: most * (cell + 8) + 8, height: 200 } })
  await tab.setContent(`<body style="margin:8px;background:#fff;font:14px sans-serif">${rows.map(r => `<div style="margin:4px 0"><b>${r.name}</b></div><div style="display:flex;gap:8px;margin-bottom:10px">${r.shots.map(s => `<div>${s.t} ms<img style="display:block;width:${cell}px;outline:1px solid #ccc" src="data:image/jpeg;base64,${s.pic.toString('base64')}"></div>`).join('')}</div>`).join('')}`)
  await tab.evaluate(() => Promise.all([...document.images].map(i => i.decode())))
  await tab.screenshot({ path: out, fullPage: true }); await tab.close()
  console.log(out)
}
const need = async (tab, q) => { if (!await tab.locator(q).count()) stop(`nothing on the page is called ${q}`) }
const click = (tab, q) => async () => { await need(tab, q); await tab.evaluate(q => document.querySelector(q).click(), q) }
const hold = (tab, q) => async () => { await need(tab, q); const b = await tab.locator(q).boundingBox(); await tab.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await tab.mouse.down() }

const browser = await chromium.launch()
try {
  if (job !== 'demo') {
    const tab = await open(browser, files[0], opt), at = (opt.at || '0,60,120,200,300,400').split(',').map(Number)
    if (job !== 'load') { await settle(tab); for (const q of (opt.before || '').split(',').filter(Boolean)) { await click(tab, q)(); await settle(tab) } }
    const { shots, moves } = await film(tab, job === 'load' ? async () => {} : job === 'press' ? hold(tab, opt.tap) : click(tab, opt.tap), at, +(opt.wait || 0))
    if (!judge(`${job} ${opt.tap || ''}`, moves, opt.calm)) process.exitCode = 1
    await sheet(browser, [{ name: `${job} ${opt.tap || ''}`, shots }], files[1])
  } else {
    const page = join(dirname(fileURLToPath(import.meta.url)), 'app-motion.html'), out = files[0], rows = []; let good = true
    mkdirSync(out, { recursive: true })
    const add = (name, { shots, moves }, calm) => { good = judge(name, moves, calm) && good; rows.push({ name, shots }) }
    for (const calm of [false, true]) {
      const tab = await open(browser, page, { calm }), c = calm ? ', less motion' : ''
      await tab.evaluate(() => { window.answer = () => new Promise(r => { window.release = r }) })
      add('list comes in' + c, await film(tab, async () => {}, [0, 80, 160, 240, 320, 440]), calm); await settle(tab)
      if (!calm) { add('finger down on a row', await film(tab, hold(tab, '#row1'), [0, 30, 60, 90])); await tab.mouse.move(5, 5); await tab.mouse.up(); await settle(tab) }
      add('row opens' + c, await film(tab, click(tab, '#row1'), [0, 40, 90, 160, 240, 420]), calm); await settle(tab)
      add('sheet comes up' + c, await film(tab, click(tab, '#ask'), [0, 40, 90, 160, 260, 380]), calm); await settle(tab)
      if (!calm) {
        add('switch', await film(tab, click(tab, '#fetch'), [0, 40, 80, 120, 150, 180])); await settle(tab)
        add('waiting for an answer', await film(tab, click(tab, '#send'), [0, 90, 180, 300, 500, 700], 420)); await settle(tab)
        add('answer is there', await film(tab, () => tab.evaluate(() => window.release()), [0, 60, 120, 180, 230, 280])); await settle(tab)
        add('sheet goes', await film(tab, click(tab, '#shade'), [0, 60, 120, 160, 200, 220])); await settle(tab)
        add('back to the list', await film(tab, click(tab, '#back'), [0, 40, 80, 120, 180, 280]))
      }
      await sheet(browser, rows.splice(0), join(out, calm ? 'less-motion.png' : 'moves.png'))
      await tab.close()
    }
    writeFileSync(join(out, 'bad.html'), '<!doctype html><style>div{width:200px;height:60px;overflow:hidden;background:#c44;transition:height .9s linear}.on{height:400px}</style><div onclick="this.className=\'on\'">a box that pushes the page around</div>')
    const tab = await open(browser, join(out, 'bad.html')), { moves } = await film(tab, click(tab, 'div'), [0])
    if (judge('bad page (must be WRONG)', moves)) good = false
    process.exitCode ||= good ? 0 : 1
    console.log(process.exitCode ? 'NOT GOOD' : 'all good, and the bad page was caught')
  }
} finally { await browser.close() }
