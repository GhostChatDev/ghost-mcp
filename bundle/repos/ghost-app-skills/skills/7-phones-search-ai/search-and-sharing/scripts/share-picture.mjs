// Makes the picture that chats and social pages show for a link: 1200 x 630 PNG. Node 22 and an installed Chrome or Chromium.
//   node share-picture.mjs demo OUT
//   node share-picture.mjs make OUT.png "Title" "Name of the site" ["#1f3a5f"] ["#f4efe6"]     (background, letters)
// Chrome is somewhere else? CHROME=/path/to/chrome node share-picture.mjs ...
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

function chrome() {
  const known = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe']
  for (const p of (process.env.PATH ?? '').split(process.platform === 'win32' ? ';' : ':')) for (const n of ['google-chrome', 'chromium', 'chromium-browser', 'chrome']) known.push(join(p, n))
  const hit = known.find(p => p && existsSync(p)); if (!hit) throw new Error('No Chrome found. Set CHROME=/path/to/chrome'); return hit
}
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
function light(hex) { const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(c => c <= .03928 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }
export function contrast(a, b) { const [x, y] = [light(a), light(b)].sort((p, q) => q - p); return (x + .05) / (y + .05) }

export function make(file, title, site, back = '#1f3a5f', ink = '#f4efe6') {
  for (const c of [back, ink]) if (!/^#[0-9a-f]{6}$/i.test(c)) throw new Error(`${c} is no colour like #1f3a5f`)
  if (contrast(back, ink) < 4.5) throw new Error(`letters and background are too alike (${contrast(back, ink).toFixed(1)}, at least 4.5)`)
  file = resolve(file); mkdirSync(dirname(file), { recursive: true }); const tmp = mkdtempSync(join(dirname(file), '.share-'))
  // The title gets smaller until it fits; people see this picture about 5 cm wide, so 56 px is the smallest size.
  writeFileSync(join(tmp, 'card.html'), `<!doctype html><meta charset="utf-8"><style>
    html,body{margin:0;overflow:hidden} main{box-sizing:border-box;width:1200px;height:630px;padding:72px 80px;background:${back};color:${ink};font-family:Georgia,"Times New Roman",serif;display:flex;flex-direction:column;justify-content:space-between}
    h1{margin:0;font-size:120px;line-height:1.08;font-weight:600;letter-spacing:-.02em;text-wrap:balance;overflow-wrap:break-word} p{margin:0;font:600 36px system-ui,sans-serif;border-top:4px solid ${ink};padding-top:24px}
    </style><main><h1>${esc(title)}</h1><p>${esc(site)}</p></main><script>
    const h=document.querySelector('h1');let s=120;const over=()=>h.scrollHeight>390||h.scrollWidth>1040;while(over()&&s>40)h.style.fontSize=(s-=2)+'px';document.documentElement.dataset.size=over()?0:s</script>`)
  const run = (...a) => execFileSync(chrome(), ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1200,630', `--user-data-dir=${join(tmp, 'profile')}`, ...(process.getuid?.() === 0 ? ['--no-sandbox'] : []), ...a, pathToFileURL(join(tmp, 'card.html')).href], { encoding: 'utf8', timeout: 30_000, stdio: ['ignore', 'pipe', 'ignore'] })
  try {
    const px = Number(/data-size="(\d+)"/.exec(run('--dump-dom'))?.[1] ?? 0)
    if (px < 56) throw new Error('The title is too long to be read in a small preview: use fewer words')
    run(`--screenshot=${file}`); const b = readFileSync(file)
    if (b.readUInt32BE(16) !== 1200 || b.readUInt32BE(20) !== 630) throw new Error(`The picture is ${b.readUInt32BE(16)}x${b.readUInt32BE(20)}`)
    return { px, kb: Math.round(b.length / 1024) }
  } finally { rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }) }
}
const [what, a, title, site, back, ink] = process.argv.slice(2)
if (what === 'make' && a && title && site) {
  try { const r = make(a, title, site, back, ink); console.log(`OK ${a}, title ${r.px} px, ${r.kb} KB`) } catch (e) { console.error(e.message.split('\n')[0]); process.exit(1) }
} else if (what === 'demo' && a) {
  const bad = [], tries = [['short.png', 'Make your first bowl in one evening', undefined], ['long.png', 'Three evenings, four cups with handles: a course for people who have made a bowl before', '#5a2a1e']]
  for (const [f, t, c] of tries) { const r = make(join(a, f), t, 'Kiln Street', c); console.log(`${f}: title ${r.px} px, ${r.kb} KB`); if (r.kb < 5) bad.push(`${f} looks empty`) }
  for (const [name, job] of [['a title of 60 words', () => make(join(a, 'no.png'), 'word '.repeat(60), 'x')], ['grey on grey', () => make(join(a, 'no.png'), 'Hello', 'x', '#777777', '#888888')]]) { let ok = false; try { job() } catch { ok = true } if (!ok) bad.push(`${name} was let through`) }
  console.log(bad.join('\n') || `OK, look at ${a}`); process.exit(bad.length ? 1 : 0)
} else { console.error('node share-picture.mjs demo OUT | make OUT.png "Title" "Site" [#back] [#letters]'); process.exit(1) }
