// Makes an installable web app that also works without net, and checks one. Node 22, no packages.
//   node offline-app.mjs demo OUT            small app "Leaf Log" in OUT/public, then checks files and server
//   node offline-app.mjs icons OUT [#1f5c43] placeholder icons (a tick on a colour) in the sizes phones need
//   node offline-app.mjs stamp PUBLIC [FILE] writes version and file list into PUBLIC/sw.js (after every build).
//                                            FILE is mixed into the version, for example .next/BUILD_ID in Next.js
//   node offline-app.mjs check PUBLIC        manifest, icon sizes, service worker, page head; exit 1 if something is wrong
//   node offline-app.mjs serve PUBLIC [4310] serves it with a small notes API (for trying, not for the open net)
import { readFileSync, writeFileSync, mkdirSync, cpSync, existsSync, readdirSync, realpathSync, statSync } from 'node:fs'
import { join, dirname, resolve, extname, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { createServer } from 'node:http'
import { deflateSync, crc32 } from 'node:zlib'
const here = dirname(fileURLToPath(import.meta.url))

// ---- icons ----
function png(size, pixel, alpha = true) {
  const n = alpha ? 4 : 3, raw = Buffer.alloc((size * n + 1) * size)
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let sum = [0, 0, 0, 0]                                             // 3 x 3 samples a pixel: smooth edges
    for (let i = 0; i < 9; i++) { const [r, g, b, a] = pixel((x + (i % 3 + .5) / 3) / size, (y + (Math.floor(i / 3) + .5) / 3) / size); sum = [sum[0] + r * a, sum[1] + g * a, sum[2] + b * a, sum[3] + a] }
    const at = y * (size * n + 1) + 1 + x * n, a = sum[3] || 1
    raw[at] = sum[0] / a; raw[at + 1] = sum[1] / a; raw[at + 2] = sum[2] / a; if (alpha) raw[at + 3] = sum[3] / 9 * 255
  }
  const part = (type, data) => { const b = Buffer.concat([Buffer.from(type), data]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(data.length); c.writeUInt32BE(crc32(b)); return Buffer.concat([l, b, c]) }
  const head = Buffer.alloc(13); head.writeUInt32BE(size); head.writeUInt32BE(size, 4); head[8] = 8; head[9] = alpha ? 6 : 2
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part('IHDR', head), part('IDAT', deflateSync(raw)), part('IEND', Buffer.alloc(0))])
}
export function icons(out, colour = '#1f5c43') {
  if (!/^#[0-9a-f]{6}$/i.test(colour)) throw new Error(`a colour looks like #1f5c43, not ${colour}`)
  mkdirSync(out, { recursive: true })
  const c = [1, 3, 5].map(i => parseInt(colour.slice(i, i + 2), 16))
  const far = (x, y, ax, ay, bx, by) => { const t = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))); return Math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) }
  const draw = (scale, round) => (x, y) => {
    if (round) { const dx = Math.max(.22 - x, x - .78, 0), dy = Math.max(.22 - y, y - .78, 0); if (Math.hypot(dx, dy) > .22) return [0, 0, 0, 0] }
    const u = (x - .5) / scale + .5, v = (y - .5) / scale + .5
    return Math.min(far(u, v, .27, .53, .44, .69), far(u, v, .44, .69, .75, .34)) < .062 ? [255, 253, 246, 1] : [...c, 1]
  }
  writeFileSync(join(out, 'icon-192.png'), png(192, draw(1, true)))
  writeFileSync(join(out, 'icon-512.png'), png(512, draw(1, true)))
  writeFileSync(join(out, 'maskable-512.png'), png(512, draw(.78, false)))      // Android cuts a shape out: keep the mark in the middle 80 %
  writeFileSync(join(out, 'apple-180.png'), png(180, draw(.9, false), false))   // iPhone rounds it by itself and shows see-through parts black
}
const sizeOf = file => { const b = readFileSync(file); return b.toString('latin1', 1, 4) === 'PNG' ? { w: b.readUInt32BE(16), h: b.readUInt32BE(20), alpha: b[25] === 6 || b[25] === 4 } : null }

// ---- version and file list for the service worker ----
const all = (dir, base = dir) => readdirSync(dir).sort().flatMap(f => { const p = join(dir, f); return statSync(p).isDirectory() ? all(p, base) : ['/' + p.slice(base.length + 1).split(sep).join('/')] })
export function stamp(dir, buildFile) {
  const files = all(dir).filter(f => !/^\/sw(-off)?\.js$|\.map$|^\/\.|\/share\.png$/.test(f))
  const hash = createHash('sha256').update(buildFile ? readFileSync(buildFile) : ''); for (const f of files) hash.update(f).update(readFileSync(join(dir, f)))
  const sw = join(dir, 'sw.js'), old = readFileSync(sw, 'utf8'); hash.update(old.replace(/^const (VERSION|FILES) = .*$/gm, ''))
  const version = hash.digest('hex').slice(0, 10)
  const list = files.map(f => f.replace(/(^|\/)index\.html$/, '$1')).map(f => f.length > 1 ? f.replace(/\/$/, '') : f)
  writeFileSync(sw, old.replace(/^const VERSION = .*$/m, `const VERSION = '${version}'`).replace(/^const FILES = .*$/m, `const FILES = ${JSON.stringify(list)}`))
  return { version, files: list, bytes: files.reduce((n, f) => n + statSync(join(dir, f)).size, 0) }
}

// ---- check ----
export function check(dir) {
  const bad = [], read = f => existsSync(join(dir, f)) ? readFileSync(join(dir, f), 'utf8') : (bad.push(`${f} is missing`), '')
  const page = read('index.html'), sw = read('sw.js'); let m = {}
  try { m = JSON.parse(read('manifest.webmanifest') || '{}') } catch (e) { bad.push(`manifest: ${e.message}`) }
  for (const k of ['id', 'name', 'short_name', 'start_url', 'scope', 'display', 'theme_color', 'background_color', 'icons']) if (!m[k]) bad.push(`manifest: no ${k}`)
  if ((m.short_name ?? '').length > 12) bad.push('manifest: short_name over 12 letters is cut under the icon')
  if (!['standalone', 'minimal-ui', 'fullscreen'].includes(m.display)) bad.push('manifest: display does not make an app')
  const want = [['any', 192], ['any', 512], ['maskable', 512]]
  for (const [purpose, px] of want) if (!(m.icons ?? []).some(i => (i.purpose ?? 'any') === purpose && i.sizes === `${px}x${px}`)) bad.push(`manifest: no ${purpose} icon of ${px}`)
  for (const i of m.icons ?? []) { const f = join(dir, i.src), s = existsSync(f) && sizeOf(f); if (!s) bad.push(`${i.src} is missing or no PNG`); else if (`${s.w}x${s.h}` !== i.sizes) bad.push(`${i.src} is ${s.w}x${s.h}, the manifest says ${i.sizes}`) }
  const apple = /rel="apple-touch-icon"[^>]*href="([^"]+)"/.exec(page)?.[1]
  if (!apple) bad.push('index.html: no apple-touch-icon'); else if (!existsSync(join(dir, apple))) bad.push(`${apple} is missing`); else if (sizeOf(join(dir, apple))?.alpha) bad.push('apple icon has see-through parts: black on an iPhone')
  if (!/rel="manifest"/.test(page)) bad.push('index.html: no link to the manifest')
  if (!/viewport-fit=cover/.test(page)) bad.push('index.html: viewport without viewport-fit=cover')
  if (/const VERSION = 'dev'/.test(sw)) bad.push('sw.js: not stamped, run stamp after the build')
  const install = sw.slice(sw.indexOf("'install'"), sw.indexOf("'activate'")); if (/skipWaiting/.test(install)) bad.push('sw.js: skipWaiting in install changes files under an open page')
  if (!/caches\.delete/.test(sw)) bad.push('sw.js: old saved files are never deleted')
  try { for (const f of JSON.parse(/^const FILES = (.*)$/m.exec(sw)?.[1]?.replaceAll("'", '"') ?? '[]')) if (![f, f + '/index.html', f + '.html'].some(n => existsSync(join(dir, n)) && statSync(join(dir, n)).isFile())) bad.push(`sw.js: saves ${f}, which is not here: the install will fail`) } catch { bad.push('sw.js: file list cannot be read') }
  return bad
}

// ---- a small server for trying ----
export function serve(dir, port = 4310, notes = new Map()) {
  dir = resolve(dir)
  const type = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.webmanifest': 'application/manifest+json' }
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, 'http://x').pathname
    const json = (code, body) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'private, no-store' }); res.end(JSON.stringify(body)) }
    if (path === '/api/notes' && req.method === 'GET') return json(200, [...notes.values()].reverse())
    if (path === '/api/notes' && req.method === 'POST') {              // a real one first checks who asks
      let text = ''; for await (const c of req) if ((text += c).length > 10_000) return json(413, { error: 'Too long' })
      let n; try { n = JSON.parse(text) } catch { return json(400, { error: 'Not JSON' }) }
      if (!/^[0-9a-f-]{36}$/.test(n?.id) || typeof n.text !== 'string' || !n.text.trim()) return json(400, { error: 'A note needs an id and some text' })
      const old = notes.get(n.id); if (!old) notes.set(n.id, { id: n.id, text: n.text.slice(0, 500), made: Date.now() })
      return json(old ? 200 : 201, notes.get(n.id))                    // the same id again: same answer, no second note
    }
    if (server.slow) await new Promise(ok => setTimeout(ok, server.slow))   // for trying a bad net
    let file = ''; try { file = resolve(dir, '.' + decodeURIComponent(path) + (path.endsWith('/') ? 'index.html' : '')) } catch {}      // a broken address is "not here"
    if (!file.startsWith(dir + sep) || !existsSync(file) || !statSync(file).isFile()) { res.writeHead(404, { 'content-type': 'text/html' }); return res.end('<h1>Not here</h1>') }
    // no-cache = "ask the server each time". A sw.js kept for a day or a year is the classic way to an old app.
    const cache = path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache'
    res.writeHead(200, { 'content-type': type[extname(file)] ?? 'application/octet-stream', 'cache-control': cache }); res.end(readFileSync(file))
  })
  return new Promise((ok, no) => server.once('error', no).listen(port, '127.0.0.1', () => ok(server)))
}

export function make(out) {
  const pub = join(out, 'public'); cpSync(join(here, 'app'), pub, { recursive: true }); icons(join(pub, 'icons'))
  const icon = (f, px, purpose) => ({ src: `/icons/${f}-${px}.png`, sizes: `${px}x${px}`, type: 'image/png', purpose })
  writeFileSync(join(pub, 'manifest.webmanifest'), JSON.stringify({ id: '/', name: 'Leaf Log', short_name: 'Leaf Log', description: 'Notes about your plants, also without internet.',
    lang: 'en', start_url: '/', scope: '/', display: 'standalone', theme_color: '#1f5c43', background_color: '#f6f4ec', icons: [icon('icon', 192, 'any'), icon('icon', 512, 'any'), icon('maskable', 512, 'maskable')] }, null, 2))
  return { pub, ...stamp(pub) }
}
async function demo(out) {
  const { pub, version, files, bytes } = make(out); const bad = check(pub)
  const first = version; if (stamp(pub).version !== first) bad.push('the version changes although nothing changed')
  const css = join(pub, 'app.css'), was = readFileSync(css); writeFileSync(css, was + '/* new */'); if (stamp(pub).version === first) bad.push('a changed file gives no new version'); writeFileSync(css, was); stamp(pub)
  writeFileSync(join(pub, 'icons/icon-192.png'), png(100, () => [0, 0, 0, 1])); if (!check(pub).some(b => b.includes('100x100'))) bad.push('the check does not see a wrong icon'); icons(join(pub, 'icons'))
  const server = await serve(pub, 0), at = `http://127.0.0.1:${server.address().port}`, id = crypto.randomUUID()
  const post = body => fetch(at + '/api/notes', { method: 'POST', body: JSON.stringify(body) }).then(r => r.status)
  const codes = [await post({ id, text: 'First flower' }), await post({ id, text: 'First flower' }), await post({ id: 'x', text: '' })].join(' ')
  if (codes !== '201 200 400') bad.push(`the API answered ${codes}`)
  if ((await (await fetch(at + '/api/notes')).json()).length !== 1) bad.push('sending twice saved twice')
  if ((await fetch(at + '/sw.js')).headers.get('cache-control') !== 'no-cache') bad.push('sw.js may be kept by the browser')
  server.close(); console.log(`version ${version}, ${files.length} files saved on the phone, ${(bytes / 1024).toFixed(0)} KB\nOpen it: node offline-app.mjs serve ${pub}`)
  return bad
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [what, dir, more] = process.argv.slice(2)
  if (!what || !dir) { console.error('node offline-app.mjs demo|icons|stamp|check|serve FOLDER'); process.exit(1) }
  try {
    if (what === 'icons') icons(dir, more)
    else if (what === 'stamp') console.log(stamp(dir, more))
    else if (what === 'serve') { const s = await serve(dir, Number(more ?? 4310)); console.log(`http://localhost:${s.address().port}`) }
    else if (what === 'demo' || what === 'check') { const bad = what === 'demo' ? await demo(dir) : check(dir); console.log(bad.join('\n') || 'OK'); process.exit(bad.length ? 1 : 0) }
    else throw new Error('demo, icons, stamp, check or serve?')
  } catch (e) { console.error(e.message); process.exit(1) }
}
