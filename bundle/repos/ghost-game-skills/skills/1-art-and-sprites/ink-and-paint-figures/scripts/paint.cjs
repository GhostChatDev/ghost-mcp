// node paint.cjs ninja|frog|my-figure.js OUT.png [--wide 1920] [--see-through]
// Draws a figure file with the brush kit in a browser without a window (Playwright's Chromium) and saves the picture.
// A figure file sets  window.draw = ctx => {...}  and  window.size = [width, height]  in its own units.
const fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright') } catch { console.error('Playwright is missing: npm i playwright, then npx playwright install chromium'); process.exit(2) }
(async () => {
  const a = process.argv.slice(2), at = a.indexOf('--wide'), wide = at >= 0 ? +a[at + 1] : 1920, clear = a.includes('--see-through');
  const [what, out] = a; if (!what || !out || !(wide >= 64 && wide <= 4096)) { console.error('node paint.cjs ninja|frog|my-figure.js OUT.png [--wide 64..4096] [--see-through]'); process.exit(2) }
  const own = { ninja: ['ninja.js', 'scene.js'], frog: ['frog.js'] }[what];
  const files = ['brush.js', ...(own || [])].map(f => path.join(__dirname, f)); if (!own) files.push(path.resolve(what));
  for (const f of files) if (!fs.existsSync(f)) { console.error('not here: ' + f); process.exit(2) }
  const browser = await pw.chromium.launch(), page = await browser.newPage(); let bad = '';
  page.on('pageerror', e => { bad += e.message + '\n' });
  await page.setContent('<body></body>'); for (const f of files) await page.addScriptTag({ path: f });
  const url = await page.evaluate(([wide, clear, whole]) => {
    if (whole) { window.size = [1920, 1080]; window.draw = c => scene(c) }
    if (!window.draw) return ''; const [w, h] = window.size, k = wide / w, big = 2; // drawn twice as large, then made smaller: soft clean edges
    LAYER.S = Math.min(4, Math.max(2, Math.ceil(k * big)));
    const o = cv(Math.round(wide * big), Math.round(h * k * big)), c = o.getContext('2d'); c.scale(k * big, k * big);
    if (!clear && window.backdrop) { c.fillStyle = window.backdrop; c.fillRect(0, 0, w, h) }
    window.draw(c); const s = cv(Math.round(wide), Math.round(h * k)), d = s.getContext('2d'); d.imageSmoothingQuality = 'high'; d.drawImage(o, 0, 0, s.width, s.height); return s.toDataURL('image/png')
  }, [wide, clear, what === 'ninja']).catch(e => { bad += e.message; return '' });
  await browser.close(); if (bad || !url) { console.error(bad || 'the file sets no window.draw'); process.exit(1) }
  fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64')); console.log('saved ' + out);
})();
