// Pictures as SVG text, from a seed: an app icon, a landscape backdrop, a seamless pattern and a title card.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { random } from "../../../../lib/sound.mjs";

const n = (v) => Math.round(v * 10) / 10;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const colours = (r) => { const h = Math.floor(r() * 360); const c = (dh, s, l) => `hsl(${(h + dh) % 360} ${s}% ${l}%)`; return { deep: c(0, 45, 14), mid: c(20, 45, 32), light: c(40, 60, 68), accent: c(180, 80, 62), paper: c(40, 40, 94) }; };
const svg = (w, h, body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">${body}</svg>\n`;

export const PICTURES = {
  icon: (seed) => {
    const r = random(seed), c = colours(r), sides = 3 + Math.floor(r() * 4), turn = r() * Math.PI;
    const ring = (radius) => Array.from({ length: sides }, (_, i) => { const a = turn + (i * 2 * Math.PI) / sides; return `${n(256 + radius * Math.cos(a))},${n(256 + radius * Math.sin(a))}`; }).join(" ");
    return svg(512, 512, `<rect width="512" height="512" rx="112" fill="${c.deep}"/><polygon points="${ring(180)}" fill="${c.light}"/><polygon points="${ring(105)}" fill="${c.mid}"/><circle cx="256" cy="256" r="${n(30 + r() * 20)}" fill="${c.accent}"/>`);
  },
  landscape: (seed) => {
    const r = random(seed), c = colours(r);
    const hills = (base, tall, fill, step) => { let d = `M0 720L0 ${n(base)}`; for (let x = step; x <= 1280 + step; x += step) d += `Q${n(x - step / 2)} ${n(base - r() * tall)} ${n(x)} ${n(base + (r() - 0.5) * 40)}`; return `<path d="${d}L1280 720Z" fill="${fill}"/>`; };
    const stars = Array.from({ length: 60 }, () => `<circle cx="${n(r() * 1280)}" cy="${n(r() * 330)}" r="${n(0.6 + r() * 1.6)}" fill="${c.paper}"/>`).join("");
    return svg(1280, 720, `<rect width="1280" height="720" fill="${c.deep}"/>${stars}<circle cx="${n(200 + r() * 880)}" cy="${n(130 + r() * 90)}" r="${n(50 + r() * 30)}" fill="${c.accent}"/>${hills(470, 220, c.mid, 320)}${hills(560, 150, c.light, 210)}${hills(650, 90, c.deep, 130)}`);
  },
  pattern: (seed) => {
    const r = random(seed), c = colours(r);
    const marks = Array.from({ length: 18 }, () => { const x = r() * 256, y = r() * 256, s = 6 + r() * 22, fill = r() < 0.5 ? c.mid : c.accent;
      // drawn again across each edge, so tiles meet without a seam
      return [-256, 0, 256].flatMap((dx) => [-256, 0, 256].map((dy) => `<circle cx="${n(x + dx)}" cy="${n(y + dy)}" r="${n(s)}" fill="${fill}"/>`)).join(""); }).join("");
    return svg(256, 256, `<rect width="256" height="256" fill="${c.deep}"/>${marks}`);
  },
  "title-card": (seed, title = "Your Title") => {
    const r = random(seed), c = colours(r), size = Math.min(130, Math.floor(1700 / Math.max(8, title.length)));
    const rays = Array.from({ length: 14 }, (_, i) => `<path d="M640 900L${n(-300 + i * 140)} -20L${n(-230 + i * 140)} -20Z" fill="${c.mid}" opacity="0.35"/>`).join("");
    return svg(1280, 720, `<rect width="1280" height="720" fill="${c.deep}"/>${rays}<rect x="540" y="470" width="200" height="12" rx="6" fill="${c.accent}"/><text x="640" y="400" text-anchor="middle" font-family="system-ui, sans-serif" font-weight="800" font-size="${size}" fill="${c.paper}">${esc(title)}</text>`);
  },
};

if (process.argv[1] && pathToFileURL(fs.realpathSync(process.argv[1])).href === import.meta.url) {
  const [what = "list", name, file, seed = "1", title] = process.argv.slice(2);
  if (what === "list") console.log(Object.keys(PICTURES).join("\n"));
  else if (what === "make" && PICTURES[name] && file) { fs.writeFileSync(file, PICTURES[name](Number(seed), title)); console.log(`${file} written`); }
  else if (what === "all") { fs.mkdirSync(name ?? "out", { recursive: true }); for (const [k, f] of Object.entries(PICTURES)) fs.writeFileSync(path.join(name ?? "out", `${k}.svg`), f(1)); }
  else if (what === "check") {
    const bad = [];
    for (const [k, f] of Object.entries(PICTURES)) {
      const a = f(1);
      if (a !== f(1)) bad.push(`${k}: not the same twice`);
      if (a === f(2)) bad.push(`${k}: the seed changes nothing`);
      if (!a.startsWith("<svg ") || !a.trimEnd().endsWith("</svg>") || /NaN|undefined|Infinity/.test(a)) bad.push(`${k}: broken`);
    }
    if (PICTURES["title-card"](1, "<script>").includes("<script>")) bad.push("title-card: the title is not escaped");
    console.log(bad.join("\n") || `OK: ${Object.keys(PICTURES).length} pictures`);
    process.exit(bad.length ? 1 : 0);
  } else { console.log("list, make <name> <file.svg> [seed] [title], all <folder> or check"); process.exit(1); }
}
