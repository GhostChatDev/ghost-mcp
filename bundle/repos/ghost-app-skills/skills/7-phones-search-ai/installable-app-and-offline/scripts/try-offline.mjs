// Tries the app in a real Chromium: no net, sending later, a new version, pictures at 390 and 1280.
//   node try-offline.mjs demo OUT
// Needs Playwright (npm i -D playwright, in the project or global). If it lies elsewhere: PLAYWRIGHT_FROM=/folder/with/node_modules/
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { make, stamp, serve } from './offline-app.mjs'
const [what, out] = process.argv.slice(2)
if (what !== 'demo' || !out) { console.error('node try-offline.mjs demo OUT'); process.exit(1) }
let chromium
for (const from of [process.env.PLAYWRIGHT_FROM, process.cwd() + '/', () => execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim() + '/']) {
  try { if (from) ({ chromium } = createRequire(typeof from === 'function' ? from() : from)('playwright')); if (chromium) break } catch {}
}
if (!chromium) { console.error('Playwright is not here, so nothing was tried. Install it in the project first.'); process.exit(1) }

const { pub } = make(out), saved = new Map(), bad = []
let server = await serve(pub, 0, saved); const port = server.address().port, at = `http://localhost:${port}/`
const is = (ok, name) => { console.log(`${ok ? 'ok  ' : 'BAD '} ${name}`); if (!ok) bad.push(name) }
const stopNet = async () => { server.closeAllConnections(); await new Promise(ok => server.close(ok)) }   // a server that is gone: harder than the "offline" switch
const browser = await chromium.launch()
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: 'allow' })
const page = await context.newPage(); const errors = []; page.on('pageerror', e => errors.push(e.message))
const shot = name => page.screenshot({ path: join(out, name) })
const note = async text => { await page.fill('#text', text); await page.click('#form button') }
const net = text => page.waitForFunction(t => document.getElementById('net').textContent === t, text, { timeout: 8000 })
try {
  await page.goto(at); await page.evaluate(() => navigator.serviceWorker.ready)
  await page.waitForFunction(() => !!navigator.serviceWorker.controller)
  await note('Tomato, row 2: first flower'); await page.waitForSelector('li:not(.waiting)'); is(saved.size === 1, 'a note with net arrives at the server')
  await shot('1-online-390.png')

  await stopNet(); await context.setOffline(true)
  await page.reload(); is(await page.locator('li').count() === 1, 'without net: the app opens and shows the last notes')
  await note('Basil: two yellow leaves'); await note('Beans: 14 cm high'); await page.locator('li.waiting').nth(1).waitFor()
  is(await page.locator('li.waiting').count() === 2, 'without net: two notes wait on the phone')
  await shot('2-offline-390.png')
  await page.reload(); is(await page.locator('li.waiting').count() === 2, 'they are still there after opening the app again')
  await page.goto(at + 'never-seen'); is((await page.title()).startsWith('No internet'), 'a page never seen: our own page, not the browser\'s')
  await shot('3-no-page-390.png'); await page.goto(at)

  server = await serve(pub, port, saved); await context.setOffline(false)
  await net('All saved'); is(saved.size === 3 && await page.locator('li.waiting').count() === 0, 'net is back: both are sent, once')
  is([...saved.values()].map(n => n.text).join().endsWith('Basil: two yellow leaves,Beans: 14 cm high'), 'in the order they were written')

  const [sent, left] = await page.evaluate(async () => { const o = await import('/outbox.js'); await o.add('/api/notes', { text: 'from Ada' }, 'ada'); const r = await o.send('ben'); const n = (await o.waiting()).length; await o.clear(); return [r.sent, n] })
  is(sent === 0 && left === 1 && saved.size === 3, 'another person on this phone: what Ada wrote does not go out in Ben\'s name')
  is(await page.evaluate(async () => {
    const c = await caches.open((await caches.keys())[0]); await c.put('/my-page', new Response('mine')); navigator.serviceWorker.controller.postMessage('signed-out')
    for (let i = 0; i < 50 && await c.match('/my-page'); i++) await new Promise(ok => setTimeout(ok, 50))
    return !await c.match('/my-page') && !!await c.match('/')
  }), 'after signing out saved pages are gone, the app itself stays')

  server.slow = 9000; const t = Date.now(); await page.reload({ waitUntil: 'commit' }); await page.getByText('What do you see?').waitFor()
  is(Date.now() - t < 5000, `very slow net: the saved page is there after ${((Date.now() - t) / 1000).toFixed(1)} s, not after 9`); server.slow = 0
  await page.waitForLoadState('load')

  await page.waitForFunction(() => document.getElementById('version').textContent !== 'dev')
  const before = await page.locator('#version').textContent()
  writeFileSync(join(pub, 'index.html'), readFileSync(join(pub, 'index.html'), 'utf8').replace('What do you see?', 'What do you see today?')); stamp(pub)
  await page.evaluate(async () => (await navigator.serviceWorker.getRegistration()).update())
  await page.waitForSelector('#update:not([hidden])'); is(await page.getByText('What do you see?').count() === 1, 'a new version does not change the open page by itself')
  await shot('4-new-version-390.png')
  await Promise.all([page.waitForEvent('load'), page.click('#update-now')])
  await page.waitForFunction(v => !['dev', v].includes(document.getElementById('version').textContent), before)
  is(await page.getByText('What do you see today?').count() === 1, 'one tap: the new version is there')
  is((await page.evaluate(() => caches.keys())).length === 1, 'the old version\'s files are deleted')

  await page.setViewportSize({ width: 1280, height: 800 }); await shot('5-online-1280.png')
  writeFileSync(join(pub, 'sw.js'), readFileSync(join(pub, 'sw-off.js')))
  const phone = await browser.newContext({ viewport: { width: 390, height: 844 }, userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 Version/18.5 Safari/604.1' })
  const p2 = await phone.newPage(); await p2.goto(at); await p2.waitForSelector('li'); const early = await p2.locator('#install').isVisible()
  await p2.fill('#text', 'Mint: cut back'); await p2.click('#form button'); await p2.locator('#install').waitFor()
  is(!early && await p2.getByText('tap Share').count() === 1, 'the hint to install comes after the first note, with the iPhone\'s own way')
  await p2.screenshot({ path: join(out, '6-install-hint-390.png') }); await phone.close()

  let loads = 0; page.on('load', () => loads++)
  await page.evaluate(() => { navigator.serviceWorker.getRegistration().then(r => r.update()) }); await page.waitForTimeout(2500)
  is(loads >= 1 && loads <= 2, `sw-off.js: the page loads anew and does not go round for ever (${loads})`)
  is(await page.evaluate(async () => (await navigator.serviceWorker.getRegistrations()).length + (await caches.keys()).length) === 0, 'sw-off.js takes everything away')
} catch (e) { bad.push(e.message); console.log('BAD ', e.message.split('\n')[0]) }
is(errors.length === 0, `no errors in the page ${errors.join(' | ')}`)
await browser.close(); server.closeAllConnections?.(); server.close()
make(out); console.log(bad.length ? `${bad.length} wrong` : `OK, pictures in ${out}`); process.exit(bad.length ? 1 : 0)
