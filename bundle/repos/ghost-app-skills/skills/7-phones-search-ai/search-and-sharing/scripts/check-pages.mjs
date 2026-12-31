// Reads HTML as a search or AI robot without scripts does, and says what is missing. Node 22, no packages.
//   node check-pages.mjs demo OUT                         a good small site and a bad one, checks both
//   node check-pages.mjs check FOLDER https://your.site   built pages in a folder (index.html, about/index.html or about.html)
//   node check-pages.mjs check http://localhost:3000 https://your.site    your own running site, follows its links, up to 300 pages
//   node check-pages.mjs make FOLDER https://your.site    writes sitemap.xml and robots.txt for the folder
// Exit 1 if there is a problem. Lines with "hint" are for a person to judge.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, statSync, existsSync } from 'node:fs'
import { join, sep } from 'node:path'
import { deflateSync, crc32 } from 'node:zlib'

// ---- small readers ----
const entity = s => s.replace(/&(amp|lt|gt|quot|#39|#x27|nbsp);/gi, (_, e) => ({ amp: '&', lt: '<', gt: '>', quot: '"', nbsp: ' ' })[e.toLowerCase()] ?? "'")
const attrs = tag => Object.fromEntries([...tag.matchAll(/([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g)].slice(1).map(m => [m[1].toLowerCase(), entity(m[2] ?? m[3] ?? m[4] ?? '')]))
const tags = (html, name) => (html.match(new RegExp(`<${name}(?=[\\s/>])(?:"[^"]*"|'[^']*'|[^>"'])*>`, 'gi')) ?? []).map(attrs)
const words = html => entity(html.replace(/<[^>]*>/g, ' ')).replace(/\s+/g, ' ').trim()
const plainPath = p => { try { return decodeURI(p) } catch { return p } }     // a broken address such as /50%-off must not stop the check
const tidy = p => { p = plainPath(p).replace(/\/index\.html$/, '/').replace(/\.html$/, ''); return p.length > 1 ? p.replace(/\/$/, '') : '/' }
function size(b) {                                                   // PNG and JPEG
  if (b.toString('latin1', 1, 4) === 'PNG') return [b.readUInt32BE(16), b.readUInt32BE(20)]
  if (b[0] === 0xff && b[1] === 0xd8) for (let i = 2; i < b.length - 9;) { if (b[i] !== 0xff) { i++; continue } if (b[i + 1] >= 0xc0 && b[i + 1] <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)]; i += 2 + b.readUInt16BE(i + 2) }
  return null
}

// ---- a site from a folder or from a running server ----
function folder(dir) {
  const all = (d, at = '') => readdirSync(d).sort().flatMap(f => statSync(join(d, f)).isDirectory() ? all(join(d, f), `${at}/${f}`) : [`${at}/${f}`])
  const files = all(dir), pages = new Map(files.filter(f => f.endsWith('.html') && !/\/(404|500|_[^/]*)\.html$/.test(f)).map(f => [tidy(f), readFileSync(join(dir, f), 'utf8')]))
  return { pages, has: p => files.includes(p) || pages.has(tidy(p)), bytes: async p => files.includes(p) ? readFileSync(join(dir, p)) : null }
}
async function running(start) {
  const origin = new URL(start).origin, pages = new Map(), seen = new Map(), todo = ['/']
  const get = async p => { if (!seen.has(p)) seen.set(p, await fetch(origin + p, { signal: AbortSignal.timeout(15_000) }).then(async r => ({ ok: r.ok, type: r.headers.get('content-type') ?? '', to: new URL(r.url).pathname, body: Buffer.from(await r.arrayBuffer()) })).catch(() => ({ ok: false, type: '' }))); return seen.get(p) }
  const map = await get('/sitemap.xml'); if (map.ok) for (const m of map.body.toString().matchAll(/<loc>\s*([^<]+?)\s*<\/loc>/g)) if (URL.canParse(entity(m[1]))) todo.push(new URL(entity(m[1])).pathname)
  while (todo.length && pages.size < 300) {
    const p = tidy(todo.shift()); if (seen.has(p)) continue
    const r = await get(p); if (!r.ok || !/html/.test(r.type) || tidy(r.to) !== p) continue
    const html = r.body.toString(); pages.set(p, html)
    for (const a of tags(html, 'a')) try { const u = new URL(a.href, origin + p); if (u.origin === origin) todo.push(u.pathname) } catch {}
  }
  for (const p of ['/robots.txt', '/sitemap.xml']) await get(p)
  return { pages, has: p => seen.get(p)?.ok || seen.get(tidy(p))?.ok, bytes: async p => { const r = await get(p); return r.ok ? r.body : null } }
}

// Which paths does robots.txt forbid for a robot? The longest rule wins, on a tie Allow.
export function forbidden(text, path, robot = '*') {
  const groups = []; let g = null, open = false
  for (const line of text.split(/\r?\n/)) {
    const m = /^\s*([a-z-]+)\s*:\s*(.*?)\s*(?:#.*)?$/i.exec(line); if (!m) continue
    const [k, v] = [m[1].toLowerCase(), m[2]]
    if (k === 'user-agent') { if (!open) groups.push(g = { who: [], rules: [] }); g.who.push(v.toLowerCase()); open = true } else if (k === 'allow' || k === 'disallow') { open = false; if (g && v) g.rules.push([k, v]) }
  }
  const mine = groups.filter(x => x.who.includes(robot.toLowerCase())), use = mine.length ? mine : groups.filter(x => x.who.includes('*'))
  const hit = use.flatMap(x => x.rules).filter(([, r]) => new RegExp('^' + r.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$')).test(path)).sort((a, b) => b[1].length - a[1].length || (a[0] === 'allow' ? -1 : 1))[0]
  return hit?.[0] === 'disallow'
}

// ---- the check ----
export async function check(site, base) {
  const bad = [], hint = [], home = new URL(base).origin, titles = new Map(), texts = new Map(), linked = new Set(['/']), hidden = new Set()
  if (!site.pages.size) return { bad: ['no page found'], hint, pages: 0 }
  for (const [path, html] of site.pages) {
    const no = t => bad.push(`${path}: ${t}`), look = t => hint.push(`${path}: ${t}`)
    const quiet = html.replace(/<!--[\s\S]*?-->/g, '').replace(/<(script|style|template|noscript|svg)\b[\s\S]*?<\/\1>/gi, ' ')
    const meta = Object.fromEntries(tags(quiet, 'meta').map(m => [(m.name ?? m.property ?? '').toLowerCase(), m.content ?? '']))
    if (/noindex/i.test(meta.robots ?? '')) { hidden.add(path); continue }
    if (!tags(quiet, 'html')[0]?.lang) no('no lang in <html>')
    if (!/width=device-width/.test(meta.viewport ?? '')) no('no viewport, bad on phones')
    const title = words(/<title[^>]*>([\s\S]*?)<\/title>/i.exec(quiet)?.[1] ?? '')
    if (!title) no('no title'); else { titles.set(title, [...titles.get(title) ?? [], path]); if (title.length > 60) look(`title has ${title.length} letters, the end may be cut`); if (title.length < 10) look(`title "${title}" says little`) }
    const about = meta.description ?? ''
    if (!about) no('no description'); else { texts.set(about, [...texts.get(about) ?? [], path]); if (about.length > 160 || about.length < 50) look(`description has ${about.length} letters, 50 to 160 is good`) }
    const body = /<body[\s\S]*/i.exec(quiet)?.[0] ?? '', heads = [...body.matchAll(/<h([1-6])\b[^>]*>([\s\S]*?)<\/h\1>/gi)].map(m => [Number(m[1]), words(m[2])])
    const ones = heads.filter(h => h[0] === 1); if (ones.length !== 1) no(`${ones.length} h1, one is right`)
    heads.forEach(([n, t], i) => { if (!t) no(`empty h${n}`); if (i && n > heads[i - 1][0] + 1) look(`h${heads[i - 1][0]} is followed by h${n} "${t}"`) })
    const count = words(body).split(' ').filter(Boolean).length; if (count < 40) no(`only ${count} words without scripts: a robot sees an empty page`)
    for (const img of tags(body, 'img')) if (!('alt' in img)) no(`picture without alt: ${(img.src ?? '').slice(0, 60)}`)
    const canon = tags(quiet, 'link').filter(l => l.rel === 'canonical'); if (canon.length !== 1) no(`${canon.length} canonical links, one is right`)
    else try { const u = new URL(canon[0].href); if (u.origin !== home) no(`canonical points to ${u.origin}`); else if (tidy(u.pathname) !== path) look(`canonical points to another page: ${u.pathname}`) } catch { no('canonical is not a full address') }
    for (const k of ['og:title', 'og:description', 'og:url', 'og:image', 'og:image:alt', 'twitter:card']) if (!meta[k]) no(`no ${k}`)
    if (meta['og:image']) try {
      const u = new URL(meta['og:image']); if (u.origin !== home) look(`share picture lies at ${u.origin}, not checked`)
      else { const b = await site.bytes(plainPath(u.pathname) + u.search) ?? await site.bytes(plainPath(u.pathname)), s = b && size(b); if (!b) no(`share picture ${u.pathname} is missing`); else if (!s) no('share picture is no PNG or JPEG'); else { if (s.join('x') !== '1200x630') no(`share picture is ${s.join('x')}, make it 1200x630`); if (b.length > 1_000_000) look(`share picture has ${(b.length / 1024).toFixed(0)} KB, some chats skip heavy ones`) } }
    } catch { no('og:image is not a full address with https') }
    const data = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)].filter(m => /application\/ld\+json/i.test(m[1]))
    for (const [, , text] of data) try { const j = JSON.parse(text); for (const x of [j].flat().flatMap(x => x['@graph'] ?? x)) if (!x['@type']) no('structured data without @type') } catch { no('structured data is not JSON') }
    if (path === '/' && !data.length) look('no structured data on the start page')
    for (const a of tags(body, 'a')) {
      if (a.href === undefined || /^javascript:/i.test(a.href) || a.href === '') { no('a link without an address: robots can not follow it'); continue }
      let u; try { u = new URL(a.href, home + path) } catch { no(`broken address ${a.href}`); continue }
      if (u.origin !== home) continue
      if (site.has(plainPath(u.pathname))) { if (tidy(u.pathname) !== path) linked.add(tidy(u.pathname)) } else no(`link to ${u.pathname}, which is not here`)
    }
  }
  for (const [what, map] of [['title', titles], ['description', texts]]) for (const [t, at] of map) if (at.length > 1) bad.push(`${at.join(', ')}: the same ${what} "${t.slice(0, 50)}"`)
  const open = [...site.pages.keys()].filter(p => !hidden.has(p)), robots = (await site.bytes('/robots.txt'))?.toString(), map = (await site.bytes('/sitemap.xml'))?.toString()
  for (const p of open) if (!linked.has(p)) hint.push(`${p}: no other page links to it`)
  if (robots === undefined) bad.push('robots.txt is missing')
  else { if (!/^\s*sitemap:\s*https?:\/\//im.test(robots)) bad.push('robots.txt does not name the sitemap'); for (const p of open) if (forbidden(robots, p)) bad.push(`${p}: robots.txt forbids it`); for (const p of hidden) if (forbidden(robots, p)) bad.push(`${p}: noindex and forbidden in robots.txt: the robot never sees the noindex`) }
  if (map === undefined) bad.push('sitemap.xml is missing')
  else {
    const locs = [...map.matchAll(/<loc>\s*([^<]+?)\s*<\/loc>/g)].map(m => entity(m[1])).filter(l => URL.canParse(l) || !bad.push(`sitemap: ${l} is not a full address`)).map(l => new URL(l)), paths = new Set(locs.map(u => tidy(u.pathname)))
    for (const u of locs) if (u.origin !== home) bad.push(`sitemap: ${u.href} is another site`); else if (!site.pages.has(tidy(u.pathname))) bad.push(`sitemap: ${u.pathname} is not here`); else if (hidden.has(tidy(u.pathname))) bad.push(`sitemap: ${u.pathname} is noindex`)
    for (const p of open) if (!paths.has(p)) bad.push(`sitemap: ${p} is not in it`)
  }
  return { bad, hint, pages: site.pages.size }
}
export function make(dir, base) {
  const { pages } = folder(dir), home = new URL(base).origin, esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
  const show = [...pages].filter(([, h]) => !/<meta[^>]+noindex/i.test(h)).map(([p]) => p)
  writeFileSync(join(dir, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${show.map(p => `  <url><loc>${esc(home + encodeURI(p))}</loc></url>`).join('\n')}\n</urlset>\n`)
  if (!existsSync(join(dir, 'robots.txt'))) writeFileSync(join(dir, 'robots.txt'), `User-agent: *\nDisallow: /api/\nAllow: /\n\nSitemap: ${home}/sitemap.xml\n`)
  return show.length
}

// ---- demo ----
function plain(file, w, h) {
  const row = Buffer.alloc(w * 3 + 1, 60); row[0] = 0
  const part = (type, d) => { const t = Buffer.concat([Buffer.from(type), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(crc32(t)); return Buffer.concat([l, t, c]) }
  const head = Buffer.alloc(13); head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 2
  writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part('IHDR', head), part('IDAT', deflateSync(Buffer.concat(Array(h).fill(row)))), part('IEND', Buffer.alloc(0))]))
}
async function demo(out) {
  const base = 'https://kiln.example', write = (dir, path, html) => { const f = join(out, dir, path === '/' ? '' : path.slice(1).split('/').join(sep), 'index.html'); mkdirSync(join(f, '..'), { recursive: true }); writeFileSync(f, html) }
  const page = (path, title, about, main, more = '') => `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>${title}</title>\n<meta name="description" content="${about}">\n<link rel="canonical" href="${base}${path}">\n<meta property="og:type" content="website">\n<meta property="og:title" content="${title}">\n<meta property="og:description" content="${about}">\n<meta property="og:url" content="${base}${path}">\n<meta property="og:image" content="${base}/share.png">\n<meta property="og:image:alt" content="A grey bowl on a wooden table">\n<meta name="twitter:card" content="summary_large_image">${more}\n</head>\n<body>\n<nav><a href="/">Start</a> <a href="/courses">Courses</a> <a href="/visit">Visit</a></nav>\n<main>\n${main}\n</main>\n</body>\n</html>\n`
  const ld = `\n<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@type': 'LocalBusiness', name: 'Kiln Street', url: base, address: { '@type': 'PostalAddress', addressLocality: 'Exampletown' }, openingHours: 'We-Su 10:00-18:00' })}</script>`
  write('good', '/', page('/', 'Kiln Street: pottery courses in Exampletown', 'Small pottery courses for beginners, six people at one table. Clay, glaze and firing are in the price.', '<h1>Make your first bowl in one evening</h1>\n<p>We show six people at a time how to throw, turn and glaze a bowl. You need no experience. Clay, tools, glaze and both firings are in the price, and you fetch your bowl three weeks later.</p>\n<h2>Next evening</h2>\n<p>Thursday at 18:30, two and a half hours. <a href="/courses">See all courses</a>.</p>', ld))
  write('good', '/courses', page('/courses', 'Pottery courses and prices | Kiln Street', 'Three courses: first bowl, a set of four cups, and an open table. Dates, prices and what you take home.', '<h1>Courses</h1>\n<h2>First bowl</h2>\n<p>One evening of two and a half hours, 48 euro. You make two bowls and choose one for the kiln. We help at each step.</p>\n<h2>Four cups</h2>\n<p>Three evenings, 120 euro. You learn to make the same shape again and again, with handles. For people who have made a bowl before.</p>'))
  write('good', '/visit', page('/visit', 'Where we are and when we are open | Kiln Street', 'Kiln Street 4 in Exampletown, open from Wednesday to Sunday. How to come by bus, by bicycle or by car.', '<h1>Visit us</h1>\n<p>Kiln Street 4, the green door in the yard. We are open from Wednesday to Sunday, 10 to 18. Bus 7 stops in front of the house, and there is room for bicycles in the yard. If you come by car, please use the car park at the station, five minutes on foot.</p>'))
  write('good', '/thanks', '<!doctype html><html lang="en"><head><title>Thank you</title><meta name="robots" content="noindex"></head><body><h1>Thank you</h1></body></html>')
  plain(join(out, 'good/share.png'), 1200, 630); make(join(out, 'good'), base)
  write('bad', '/', '<!doctype html><html><head><title>Home</title><meta property="og:image" content="/logo.png"></head><body><div id="root"></div><script src="/app.js"></script></body></html>')
  write('bad', '/shop', page('/shop', 'Home', 'Shop', '<h1>Shop</h1><h3>Bowls</h3><h1>Cups</h1><img src="/a.png"><a onclick="go()">Buy</a><a href="/gone">More</a>', '\n<script type="application/ld+json">{oops}</script>'))
  plain(join(out, 'bad/share.png'), 512, 512); writeFileSync(join(out, 'bad/robots.txt'), 'User-agent: *\nDisallow: /\n')
  const good = await check(folder(join(out, 'good')), base), poor = await check(folder(join(out, 'bad')), base), wrong = [...good.bad]
  console.log(`The bad site, ${poor.bad.length} problems:\n  ${[...poor.bad, ...poor.hint.map(h => `hint ${h}`)].join('\n  ')}\nThe good site: ${good.bad.length} problems, ${good.hint.length} hints\n`)
  for (const w of ['no lang', 'no description', 'only 0 words', 'the same title', '2 h1', 'without alt', '512x512', 'not JSON', 'without an address', '/gone', 'robots.txt forbids', 'sitemap.xml is missing', 'og:image is not a full']) if (!poor.bad.some(b => b.includes(w))) wrong.push(`the check does not see: ${w}`)
  const r = 'User-agent: *\nDisallow: /private\nAllow: /private/open\n\nUser-agent: TrainBot\nUser-agent: OtherBot\nDisallow: /\n'
  if ([forbidden(r, '/a'), forbidden(r, '/private/x'), forbidden(r, '/private/open/1'), forbidden(r, '/a', 'OtherBot')].join() !== 'false,true,false,true') wrong.push('robots rules are read wrongly')
  return wrong
}
const [what, a, b] = process.argv.slice(2)
if (!['demo', 'check', 'make'].includes(what) || !a || (what !== 'demo' && !/^https?:\/\//.test(b ?? ''))) { console.error('node check-pages.mjs demo OUT | check FOLDER_OR_URL https://your.site | make FOLDER https://your.site'); process.exit(1) }
if (what !== 'demo' && !URL.canParse(b)) { console.error(`${b} is not a full address`); process.exit(1) }
if (what !== 'demo' && !/^https?:/.test(a) && !existsSync(a)) { console.error(`there is no folder ${a}`); process.exit(1) }
if (what === 'make') console.log(`${make(a, b)} pages in the sitemap`)
else if (what === 'demo') { const w = await demo(a); console.log(w.join('\n') || `OK, both sites are in ${a}`); process.exit(w.length ? 1 : 0) }
else { const r = await check(/^https?:/.test(a) ? await running(a) : folder(a), b); console.log([...r.bad, ...r.hint.map(h => `hint ${h}`)].join('\n')); console.log(`${r.pages} pages, ${r.bad.length} problems, ${r.hint.length} hints`); process.exit(r.bad.length ? 1 : 0) }
