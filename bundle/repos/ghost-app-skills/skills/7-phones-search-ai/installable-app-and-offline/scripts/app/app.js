import * as outbox from '/outbox.js'
const $ = id => document.getElementById(id)
const SAVED = 'leaf-log-notes'                       // last known list, so that the page is full without net

// ---- notes ----
let notes = JSON.parse(localStorage.getItem(SAVED) ?? '[]')
async function draw(problem = '') {
  const queue = await outbox.waiting()
  const rows = [...queue.map(q => ({ text: q.body.text, made: q.made, state: q.refused ? 'refused' : 'waiting', why: q.refused })).reverse(), ...notes]
  $('list').replaceChildren(...rows.map(n => {
    const li = document.createElement('li'), p = document.createElement('div'), s = document.createElement('small')
    p.textContent = n.text; li.className = n.state ?? ''
    s.textContent = n.state === 'waiting' ? 'Waiting to be sent' : n.state === 'refused' ? `Not saved: ${n.why}` : new Date(n.made).toLocaleString()
    li.append(p, s); return li
  }))
  $('empty').hidden = rows.length > 0
  const n = queue.filter(q => !q.refused).length
  $('net').textContent = [problem, n && `${n} waiting`].filter(Boolean).join(', ') || 'All saved'
}
async function sync() {
  const { stopped } = await outbox.send()
  let problem = { 'sign in': 'Sign in to send', 'no net': 'No internet', server: 'Server busy, trying again' }[stopped]
  try {
    const res = await fetch('/api/notes')
    if (res.ok) { notes = await res.json(); localStorage.setItem(SAVED, JSON.stringify(notes.slice(0, 200))) }
  } catch { problem ??= 'No internet' }
  await draw(problem)
}
$('form').addEventListener('submit', async e => {
  e.preventDefault()
  const text = $('text').value.trim(); if (!text) return
  e.target.reset()                                                    // before the first await: else it wipes what is typed next
  // First save on the phone, then send: the same way with and without net.
  try { await outbox.add('/api/notes', { text }) } catch { $('text').value = text; return draw('Not saved: the phone is full') }
  await draw(); await sync(); hint()
})
addEventListener('online', sync)
document.addEventListener('visibilitychange', () => { if (!document.hidden) sync() })
setInterval(() => { if (!document.hidden) sync() }, 30_000)            // "online" is not sent when only the server was away
draw().then(sync)

// ---- the service worker, and a new version ----
if ('serviceWorker' in navigator) {
  const had = !!navigator.serviceWorker.controller                     // false on the very first visit: nothing to update
  const reg = await navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' })
  const show = () => { if (reg.waiting && navigator.serviceWorker.controller) $('update').hidden = false }
  show()
  reg.addEventListener('updatefound', () => reg.installing?.addEventListener('statechange', show))
  $('update-now').addEventListener('click', () => reg.waiting?.postMessage('use-new-version'))
  let once = false
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (had && !once) { once = true; location.reload() } })
  const look = () => { if (!document.hidden) reg.update().catch(() => {}) }
  document.addEventListener('visibilitychange', look); setInterval(look, 60 * 60_000)   // an app on a phone stays open for days
  navigator.serviceWorker.ready.then(r => { const c = new MessageChannel(); c.port1.onmessage = e => { $('version').textContent = e.data }; r.active.postMessage('version', [c.port2]) })
}

// ---- the hint to install: after the first saved note, never on arrival ----
let ask = null
const installed = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true
const iphone = /iPhone|iPad/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
addEventListener('beforeinstallprompt', e => { e.preventDefault(); ask = e })   // Chromium browsers only
addEventListener('appinstalled', () => { $('install').hidden = true })
function hint() {
  const later = Number(localStorage.getItem('install-later') ?? 0)
  if (installed || Date.now() < later || !(ask || iphone)) return
  if (!ask) { $('install-text').textContent = 'To keep Leaf Log on your home screen: tap Share, then "Add to Home Screen".'; $('install-yes').hidden = true }
  $('install').hidden = false
}
$('install-yes').addEventListener('click', async () => { await ask?.prompt(); ask = null; $('install').hidden = true })
$('install-no').addEventListener('click', () => { localStorage.setItem('install-later', Date.now() + 30 * 86_400_000); $('install').hidden = true })
