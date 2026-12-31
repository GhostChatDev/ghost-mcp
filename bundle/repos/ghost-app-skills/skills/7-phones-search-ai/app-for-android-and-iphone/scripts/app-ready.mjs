// Checks the texts, pictures and settings of a phone app before the stores see them, and writes the files for links into the app. Node 22.
//   node app-ready.mjs demo OUT               writes OUT/store.json with an invented app, makes and checks everything
//   node app-ready.mjs check STORE.json       says what is missing; exit 1 if something is
//   node app-ready.mjs links STORE.json OUT   writes .well-known/ for the website and the snippets for the two projects
// Limits looked up in December 2026 at the two makers' pages. Look them up again before a release.
import { readFileSync, writeFileSync, mkdirSync, existsSync, statSync } from 'node:fs'
import { join, dirname, resolve } from 'node:path'
import { deflateSync, crc32 } from 'node:zlib'

const LIMIT = { apple: { name: 30, subtitle: 30, keywords: 100, promo: 170, description: 4000 }, google: { title: 30, short: 80, full: 4000 } }
// what the app uses -> the key in the iPhone's Info.plist and the Android permission
const NEED = {
  camera: ['NSCameraUsageDescription', 'android.permission.CAMERA'],
  photos: ['NSPhotoLibraryUsageDescription', ''],                                    // Android: use the system's photo picker, no permission
  location: ['NSLocationWhenInUseUsageDescription', 'android.permission.ACCESS_COARSE_LOCATION'],
  microphone: ['NSMicrophoneUsageDescription', 'android.permission.RECORD_AUDIO'],
  notifications: ['', 'android.permission.POST_NOTIFICATIONS'],
  contacts: ['NSContactsUsageDescription', 'android.permission.READ_CONTACTS'],
}
const letters = s => [...(s ?? '')].length
function picture(file) {
  const b = readFileSync(file)
  if (b.toString('latin1', 1, 4) !== 'PNG') return { w: 0, h: 0, alpha: false }
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), alpha: b[25] === 6 || b[25] === 4, kb: statSync(file).size / 1024 }
}

export function check(file) {
  const s = JSON.parse(readFileSync(file, 'utf8')), at = p => resolve(dirname(file), p), bad = [], say = (ok, text) => { if (!ok) bad.push(text) }
  // the id is for ever: it can't be changed after the first upload
  say(/^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*){1,}$/.test(s.id ?? ''), 'id: small letters and dots, two parts or more, like com.yourdomain.app')
  say(!/^com\.example\b/.test(s.id ?? '') || s.demo, 'id: com.example is not accepted by the stores')
  say(/^\d+\.\d+\.\d+$/.test(s.version ?? ''), 'version: like 1.0.0')
  say(Number.isInteger(s.build) && s.build > 0, 'build: a whole number, one higher at each upload')
  for (const [store, limits] of Object.entries(LIMIT)) for (const [k, max] of Object.entries(limits)) {
    const n = letters(s[store]?.[k])
    if (!n && k !== 'promo') bad.push(`${store}.${k}: empty`); else say(n <= max, `${store}.${k}: ${n} letters, ${max} are allowed`)
  }
  for (const t of [s.apple?.name, s.google?.title]) say(!/\b(best|no\.? ?1|#1|free|new|sale)\b/i.test(t ?? ''), `name "${t}": no ranking, price or "new" in a name`)
  const words = (s.apple?.keywords ?? '').toLowerCase().split(',').map(w => w.trim()), inName = `${s.apple?.name} ${s.apple?.subtitle}`.toLowerCase().split(/\W+/)
  for (const w of words) if (inName.includes(w)) bad.push(`apple.keywords: "${w}" is already in the name or subtitle, use the letters for another word`)
  for (const k of ['privacy', 'support', 'deleteAccount']) if (k !== 'deleteAccount' || s.accounts) say(/^https:\/\/[^/]+\.[^/]+/.test(s.pages?.[k] ?? ''), `pages.${k}: an https address that opens without signing in`)
  if (s.accounts) say(s.review?.account, 'review.account: say how the reviewer signs in (keep the password in the store\'s own form, not in this file)')
  if (s.review?.password) bad.push('review.password: take it out, a password does not belong in a file of the project')
  if (s.sells === 'digital') say(s.inAppPurchase, 'sells digital things: plan the stores\' own purchase, or read the exceptions for each country first')
  if (s.sells === 'physical') say(!s.inAppPurchase, 'physical goods and services are not sold with the stores\' purchase: use a normal payment service')
  for (const [what, why] of Object.entries(s.uses ?? {})) {
    say(what in NEED, `uses.${what}: not known here, look up its permission`)
    say(letters(why) >= 25 && !/^(this|the) app needs/i.test(why), `uses.${what}: say what for, in one sentence with an example ("${why}" says nothing)`)
  }
  const pic = (k, w, h, alpha, kb) => {
    const f = s.pictures?.[k]; if (!f || !existsSync(at(f))) return bad.push(`pictures.${k}: missing (${w}x${h})`)
    const p = picture(at(f)); say(p.w === w && p.h === h, `pictures.${k}: ${p.w}x${p.h}, must be ${w}x${h} PNG`)
    if (!alpha) say(!p.alpha, `pictures.${k}: no see-through parts allowed`); if (kb) say(p.kb <= kb, `pictures.${k}: ${p.kb?.toFixed(0)} KB, at most ${kb}`)
  }
  pic('appleIcon', 1024, 1024, false); pic('googleIcon', 512, 512, true, 1024); pic('googleFeature', 1024, 500, false)
  if (s.links) {
    say(/^[a-z0-9.-]+\.[a-z]{2,}$/.test(s.links.host ?? ''), 'links.host: only the name of the site, like leaf.example')
    say(/^[A-Z0-9]{10}$/.test(s.links.appleTeam ?? ''), 'links.appleTeam: the 10 letters and digits of the team')
    const prints = s.links.fingerprints ?? []; say(prints.length > 0, 'links.fingerprints: none')
    for (const f of prints) say(/^([0-9A-F]{2}:){31}[0-9A-F]{2}$/.test(f), `links.fingerprints: "${f.slice(0, 12)}..." is no SHA-256 (32 pairs with colons)`)
    for (const p of s.links.paths ?? []) say(p.startsWith('/'), `links.paths: ${p} must begin with /`)
    say((s.links.paths ?? []).length > 0, 'links.paths: none')
  }
  return bad
}

export function links(file, out) {
  const s = JSON.parse(readFileSync(file, 'utf8')), l = s.links, w = join(out, '.well-known'); mkdirSync(w, { recursive: true })
  const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;')
  writeFileSync(join(w, 'assetlinks.json'), JSON.stringify([{ relation: ['delegate_permission/common.handle_all_urls'], target: { namespace: 'android_app', package_name: s.id, sha256_cert_fingerprints: l.fingerprints } }], null, 2))
  writeFileSync(join(w, 'apple-app-site-association'), JSON.stringify({ applinks: { details: [{ appIDs: [`${l.appleTeam}.${s.id}`], components: l.paths.map(p => ({ '/': p })) }] } }, null, 2))   // no .json at the end
  const data = l.paths.map(p => `    <data android:scheme="https" android:host="${l.host}" ${p.endsWith('*') ? 'android:pathPrefix' : 'android:path'}="${esc(p.replace(/\*$/, ''))}" />`).join('\n')
  writeFileSync(join(out, 'android-manifest-part.xml'), `<!-- inside <activity> of the main screen -->\n<intent-filter android:autoVerify="true">\n    <action android:name="android.intent.action.VIEW" />\n    <category android:name="android.intent.category.DEFAULT" />\n    <category android:name="android.intent.category.BROWSABLE" />\n${data}\n</intent-filter>\n<!-- beside <application> -->\n${Object.keys(s.uses ?? {}).map(u => NEED[u]?.[1]).filter(Boolean).map(p => `<uses-permission android:name="${p}" />`).join('\n')}\n`)
  writeFileSync(join(out, 'iphone-info-part.xml'), `<!-- Info.plist: why the app asks -->\n${Object.entries(s.uses ?? {}).filter(([u]) => NEED[u]?.[0]).map(([u, why]) => `<key>${NEED[u][0]}</key>\n<string>${esc(why)}</string>`).join('\n')}\n<!-- entitlements: Associated Domains -->\n<key>com.apple.developer.associated-domains</key>\n<array><string>applinks:${l.host}</string></array>\n`)
}

function plain(file, w, h, alpha, [r, g, b]) {                         // a one-colour PNG, only for the demo
  const n = alpha ? 4 : 3, row = Buffer.alloc(w * n + 1); for (let x = 0; x < w; x++) row.set(alpha ? [r, g, b, 255] : [r, g, b], 1 + x * n)
  const part = (type, d) => { const t = Buffer.concat([Buffer.from(type), d]), l = Buffer.alloc(4), c = Buffer.alloc(4); l.writeUInt32BE(d.length); c.writeUInt32BE(crc32(t)); return Buffer.concat([l, t, c]) }
  const head = Buffer.alloc(13); head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = alpha ? 6 : 2
  writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part('IHDR', head), part('IDAT', deflateSync(Buffer.concat(Array(h).fill(row)))), part('IEND', Buffer.alloc(0))]))
}
function demo(out) {
  mkdirSync(out, { recursive: true }); const file = join(out, 'store.json'), green = [31, 92, 67]
  plain(join(out, 'apple-1024.png'), 1024, 1024, false, green); plain(join(out, 'google-512.png'), 512, 512, true, green); plain(join(out, 'feature.png'), 1024, 500, false, green)
  const s = {
    demo: true, id: 'com.example.leaflog', version: '1.0.0', build: 1, accounts: true, sells: 'digital', inAppPurchase: true,
    apple: { name: 'Leaf Log', subtitle: 'Notes for your plants', keywords: 'garden,diary,watering,greenhouse,seeds,tomato,balcony', promo: 'Now with pictures.', description: 'Write down what you see on your plants, also without internet.' },
    google: { title: 'Leaf Log', short: 'Notes and pictures of your plants, also without internet.', full: 'Write down what you see on your plants, also without internet.' },
    pages: { privacy: 'https://leaf.example/privacy', support: 'https://leaf.example/help', deleteAccount: 'https://leaf.example/delete-account' },
    review: { account: 'reviewer@leaf.example, the password is in the store form' },
    uses: { camera: 'Take a picture of a leaf and add it to your note.', notifications: 'Reminds you on the days when a plant needs water.' },
    pictures: { appleIcon: 'apple-1024.png', googleIcon: 'google-512.png', googleFeature: 'feature.png' },
    links: { host: 'leaf.example', appleTeam: 'ABCDE12345', paths: ['/plants/*', '/invite/*'], fingerprints: [Array.from({ length: 32 }, (_, i) => (i * 7 + 16).toString(16).padStart(2, '0').toUpperCase()).join(':')] },
  }
  writeFileSync(file, JSON.stringify(s, null, 2)); links(file, join(out, 'links')); const bad = check(file)
  const wrong = { ...s, demo: false, build: 0, uses: { camera: 'This app needs the camera' }, google: { ...s.google, title: 'Leaf Log: the best free plant diary' }, pictures: { ...s.pictures, appleIcon: 'google-512.png' }, links: { ...s.links, fingerprints: ['abc'] }, review: {} }
  const f2 = join(out, 'store-wrong.json'); writeFileSync(f2, JSON.stringify(wrong, null, 2)); const found = check(f2)
  console.log(`A bad one, what the check says (${found.length}):\n  ${found.join('\n  ')}`)
  for (const w of ['com.example', 'build', 'uses.camera', 'letters, 30', 'no ranking', '512x512, must be 1024', 'see-through', 'SHA-256', 'review.account']) if (!found.some(f => f.includes(w))) bad.push(`the check does not see: ${w}`)
  const a = JSON.parse(readFileSync(join(out, 'links/.well-known/apple-app-site-association'), 'utf8')); if (a.applinks.details[0].appIDs[0] !== 'ABCDE12345.com.example.leaflog') bad.push('wrong app id in the iPhone file')
  return bad
}
const [what, a, b] = process.argv.slice(2)
if (!['demo', 'check', 'links'].includes(what) || !a || (what === 'links' && !b)) { console.error('node app-ready.mjs demo OUT | check STORE.json | links STORE.json OUT'); process.exit(1) }
let bad
try {
  bad = what === 'demo' ? demo(a) : check(a)
  if (what === 'links' && !bad.length) { if (!JSON.parse(readFileSync(a, 'utf8')).links) throw new Error('store.json has no "links" part'); links(a, b) }
} catch (e) { console.error(`cannot do it with ${a}: ${e.message}`); process.exit(1) }
console.log(bad.join('\n') || `OK${what === 'check' ? '' : `, files in ${what === 'demo' ? a : b}`}`); process.exit(bad.length ? 1 : 0)
