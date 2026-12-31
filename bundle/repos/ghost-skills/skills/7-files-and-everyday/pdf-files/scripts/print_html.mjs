/* Print an HTML page to a PDF with tags for screen readers, bookmarks and page numbers.
   Needs Node 22 and the package playwright with its browser (if it is installed for the whole
   machine, put NODE_PATH=$(npm root -g) in front).

     node scripts/print_html.mjs demo OUT_FOLDER             prints references/print-page.html and checks it
     node scripts/print_html.mjs page.html out.pdf [language]    your own page; paper size comes from its @page rule

   The page may use pictures and letters that lie beside it. Requests to the internet are refused,
   so that the PDF looks the same tomorrow: put pictures and fonts next to the page. */
import { createRequire } from 'node:module'
import { existsSync, mkdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

let chromium
try { ({ chromium } = createRequire(import.meta.url)('playwright')) } catch {
  console.error('playwright is not found. Try NODE_PATH=$(npm root -g), or print from any browser: Print, Save as PDF, headers off, background on.')
  process.exit(1)
}

const FOOT = { en: ['Page', 'of'], de: ['Seite', 'von'], fr: ['Page', 'sur'], es: ['Página', 'de'], it: ['Pagina', 'di'], nl: ['Pagina', 'van'], pt: ['Página', 'de'], pl: ['Strona', 'z'] }

/** Width between the margins in pixels, from the @page rule; without one A4 with 22 mm. */
function paperWidth(html) {
  const rule = (html.match(/@page\s*\{([^}]*)\}/) || [])[1] || ''
  const mm = (x) => parseFloat(x) * ({ mm: 1, cm: 10, in: 25.4, pt: 0.3528, px: 0.2646 }[x.replace(/[\d.]/g, '')] ?? 1)
  const words = (rule.match(/(?:^|;)\s*size:\s*([^;]+)/) || [, 'A4'])[1].trim().toLowerCase().split(/\s+/)
  const known = { a3: [297, 420], a4: [210, 297], a5: [148, 210], a6: [105, 148], letter: [216, 279], legal: [216, 356] }
  let size = words.map((w) => known[w]).find(Boolean) || words.filter((w) => /^[\d.]+(mm|cm|in|pt|px)$/.test(w)).map(mm)
  if (words.includes('landscape')) size = [size[1], size[0]]
  const edge = ((rule.match(/margin:\s*([^;]+)/) || [, '22mm'])[1].trim().split(/\s+/)).map(mm)
  const wide = (size[0] || 210) - (edge[1] ?? edge[0]) - (edge[3] ?? edge[1] ?? edge[0])
  return Math.floor((wide > 20 ? wide : 166) / 25.4 * 96)
}

async function print(from, to, language = 'en') {
  const browser = await chromium.launch()
  const faults = []
  try {
    const page = await browser.newPage()
    await page.route(/^https?:/, (route) => { faults.push(`not loaded, it is on the internet: ${route.request().url()}`); return route.abort() })
    page.on('requestfailed', (r) => r.url().startsWith('file:') && faults.push(`file is missing: ${r.url()}`))
    await page.goto(pathToFileURL(resolve(from)).href, { waitUntil: 'load' })
    await page.emulateMedia({ media: 'print' })
    // as wide as the paper between its margins: measure there what sticks out
    await page.setViewportSize({ width: paperWidth(readFileSync(from, 'utf8')), height: 900 })
    faults.push(...await page.evaluate(async (language) => {
      await document.fonts.ready
      const bad = []
      if (!document.documentElement.lang) { document.documentElement.lang = language; bad.push(`the page names no language, "${language}" was used`) }
      if (!document.title) bad.push('the page has no <title>: the PDF has no name')
      const width = document.documentElement.clientWidth
      for (const el of document.querySelectorAll('body *')) {
        if (el.getBoundingClientRect().right > width + 1) bad.push(`wider than the paper: <${el.localName}> ${el.textContent.trim().slice(0, 40)}`)
        if (el.localName === 'img' && !el.hasAttribute('alt')) bad.push(`picture without words for blind readers: ${el.getAttribute('src')}`)
        if (el.localName === 'table' && !el.querySelector('th')) bad.push('a table has no <th>: its head will not come back on the next page')
      }
      return bad
    }, language))
    const [pageWord, of] = FOOT[(await page.evaluate(() => document.documentElement.lang)).slice(0, 2).toLowerCase()] || ['', '/']
    const small = 'font:8.5pt Liberation Sans,Arial,sans-serif;color:#566163;width:100%;margin:0 22mm;display:flex;justify-content:space-between;gap:8mm'
    await page.pdf({
      path: to, preferCSSPageSize: true, printBackground: true, tagged: true, outline: true, displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: `<div style="${small}"><span class="title" style="overflow:hidden;white-space:nowrap;text-overflow:ellipsis"></span><span style="white-space:nowrap">${pageWord} <span class="pageNumber"></span> ${of} <span class="totalPages"></span></span></div>`,
    })
  } finally { await browser.close() }
  const pdf = readFileSync(to).toString('latin1')
  if (!pdf.startsWith('%PDF')) faults.push('this is no PDF')
  if (!/\/StructTreeRoot/.test(pdf)) faults.push('no tags for screen readers')
  if (!/\/Outlines/.test(pdf)) faults.push('no bookmarks: does the page have headings?')
  const pages = (pdf.match(/\/Type\s*\/Page\b/g) || []).length
  console.log(`${to}: ${pages} pages, ${Math.round(statSync(to).size / 1024)} KB, faults: ${faults.length ? '\n  ' + faults.join('\n  ') : 'none'}`)
  return { faults, pages }
}

const [first, second, language] = process.argv.slice(2)
if (first === 'demo' && second) {
  mkdirSync(second, { recursive: true })
  const { faults, pages } = await print(join(dirname(fileURLToPath(import.meta.url)), '../references/print-page.html'), join(second, 'garden.pdf'))
  process.exit(faults.length || pages !== 2 ? 1 : 0)
} else if (first && second && existsSync(first)) {
  process.exit((await print(first, second, language)).faults.length ? 1 : 0)
} else {
  if (first && second) console.error(`STOP  there is no file ${first}`)
  else console.error(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('*/')[0])
  process.exit(1)
}
