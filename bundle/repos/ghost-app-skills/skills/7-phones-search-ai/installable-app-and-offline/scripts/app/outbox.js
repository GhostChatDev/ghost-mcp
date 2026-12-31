// The outbox: what the person made without net waits here (IndexedDB) and is sent later, in order, once.
// Each item carries an id made on the phone. The server keeps that id unique, so sending twice saves once.
const open = () => new Promise((ok, no) => {
  const r = indexedDB.open('leaf-log', 1)
  r.onupgradeneeded = () => r.result.createObjectStore('outbox', { keyPath: 'id' })
  r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error)
})
async function store(mode, job) {
  const db = await open()
  try {
    return await new Promise((ok, no) => {
      const t = db.transaction('outbox', mode); const r = job(t.objectStore('outbox'))
      t.oncomplete = () => ok(r?.result); t.onerror = t.onabort = () => no(t.error)   // full disk ends here: tell the person
    })
  } finally { db.close() }
}
export const waiting = async () => (await store('readonly', s => s.getAll())).sort((a, b) => a.made - b.made)
export const remove = id => store('readwrite', s => s.delete(id))
export const clear = () => store('readwrite', s => s.clear())                          // call it when the person signs out
// "who" is the id of the signed-in person. Without it, what Ada wrote would go out in Ben's name when he signs in on her phone.
export async function add(url, body, who = '') {
  const item = { id: crypto.randomUUID(), who, url, body, made: Date.now(), refused: '' }
  await store('readwrite', s => s.put(item))
  return item
}
// Sends everything that waits. One tab at a time (navigator.locks). Answer: how many were sent, and why it stopped.
export const send = (who = '') => navigator.locks.request('outbox', async () => {
  let sent = 0
  for (const item of await waiting()) {
    if (item.refused || item.who !== who) continue                                     // the person decides about these; the others are not this person's
    let res
    try {
      res = await fetch(item.url, { method: 'POST', body: JSON.stringify({ ...item.body, id: item.id }),
        headers: { 'content-type': 'application/json' }, signal: AbortSignal.timeout(10_000) })
    } catch { return { sent, stopped: 'no net' } }                                     // keep it, try later
    if (res.ok) { await remove(item.id); sent++; continue }
    if (res.status === 401) return { sent, stopped: 'sign in' }                        // keep it, ask to sign in
    if (res.status === 408 || res.status === 429 || res.status >= 500) return { sent, stopped: 'server' }
    const why = (await res.json().catch(() => ({}))).error ?? `The server said ${res.status}`
    await store('readwrite', s => s.put({ ...item, refused: why }))                    // never thrown away in silence
  }
  return { sent, stopped: '' }
})
