// Service worker. The two lines below are written by: node offline-app.mjs stamp PUBLIC_FOLDER   (after every build)
const VERSION = 'dev'
const FILES = ['/', '/offline.html']
const CACHE = `app-${VERSION}`
const WAIT = 3000                                    // ms: slower than this, the saved page is shown

self.addEventListener('install', e => e.waitUntil(
  // cache: 'reload' goes past the browser's own HTTP cache, else an old file can be saved under the new version
  caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' }))))))
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const name of await caches.keys()) if (name.startsWith('app-') && name !== CACHE) await caches.delete(name)
  await self.clients.claim()
})()))
self.addEventListener('message', e => {
  if (e.data === 'use-new-version') self.skipWaiting()           // only when the person taps the button
  if (e.data === 'signed-out') e.waitUntil(forgetPages())        // the next person on this phone must not see them
  if (e.data === 'version') e.ports[0]?.postMessage(VERSION)
})

const HASHED = /^\/(_next\/static|assets)\//
async function forgetPages() {
  const c = await caches.open(CACHE)
  for (const r of await c.keys()) { const path = new URL(r.url).pathname; if (!FILES.includes(path) && !HASHED.test(path)) await c.delete(r) }
}

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return   // not ours to save
  // Names with a hash in them never change their content: the saved one is right for ever.
  if (HASHED.test(url.pathname)) return e.respondWith(savedFirst(e.request))
  e.respondWith(netFirst(e, url))                                // pages and all other files: new when there is net
})
async function savedFirst(request) {
  const hit = await caches.match(request)
  if (hit) return hit
  const res = await fetch(request)
  if (res.ok) (await caches.open(CACHE)).put(request, res.clone())
  return res
}
async function netFirst(e, url) {
  const saved = async () => {
    const c = await caches.open(CACHE)
    return (await c.match(e.request, { ignoreVary: true })) ?? (e.request.mode === 'navigate' ? await c.match('/offline.html') : undefined)
  }
  const net = fetch(e.request).then(res => {
    // pages with private data are never saved, nor addresses like /reset?key=...
    const open = !/private|no-store/.test(res.headers.get('cache-control') ?? '') && !(e.request.mode === 'navigate' && url.search)
    // FILES stay as they were put in: one whole set of one version, never half new and half old
    if (res.ok && open && !res.redirected && !FILES.includes(url.pathname)) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(e.request, copy))) }
    return res
  })
  net.catch(() => {})
  const slow = new Promise(ok => setTimeout(ok, WAIT))
  const first = await Promise.race([net.catch(() => null), slow])
  if (first && first.status < 500) return first
  return (await saved()) ?? net                                  // nothing saved: wait for the net after all
}
