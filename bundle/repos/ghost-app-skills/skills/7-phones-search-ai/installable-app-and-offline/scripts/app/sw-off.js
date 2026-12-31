// The way back. If a service worker ever does harm, serve THIS file as /sw.js: phones fetch it by themselves,
// it empties the saved files, takes itself away and loads the open pages anew. Leave it there for some months.
// Take the register(...) line out of the page too.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', e => e.waitUntil((async () => {
  const names = await caches.keys()
  for (const name of names) await caches.delete(name)
  await self.registration.unregister()
  if (!names.length) return                    // already clean: loading again would go round for ever if the page registers it once more
  for (const page of await self.clients.matchAll({ type: 'window' })) page.navigate(page.url)
})()))
