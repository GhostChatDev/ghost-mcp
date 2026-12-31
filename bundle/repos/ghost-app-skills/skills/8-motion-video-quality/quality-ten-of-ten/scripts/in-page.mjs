// The part of look.mjs that runs inside the page and measures. It changes nothing but the scroll position.
// Gives back a list of { kind, text, box }: box is where it stands on the whole page, for the picture with red frames.

export function measure({ width }) {
  const faults = [], byEye = new Set();
  const visible = (e) => { const b = e.getBoundingClientRect(), s = getComputedStyle(e); return b.width > 1 && b.height > 1 && s.visibility === "visible" && !e.closest("[inert],[aria-hidden=true]") && e.checkVisibility({ opacityProperty: true }); };
  const box = (e) => { const b = e.getBoundingClientRect(); return { x: b.x + scrollX, y: b.y + scrollY, w: b.width, h: b.height }; };
  const short = (t, n = 40) => { t = t.replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n) + "..." : t; };
  const call = (e) => { const t = e.tagName.toLowerCase(), c = typeof e.className === "string" && e.className.trim().split(/\s+/)[0], words = short(e.innerText || "", 30); return `<${t}${e.id ? "#" + e.id : c ? "." + c : ""}>${words ? ` "${words}"` : ""}`; };
  const say = (kind, text, e) => faults.push({ kind, text, box: e ? box(e) : null });

  // ---- past the edge
  const wide = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if (wide > 1) {
    const out = [...document.body.querySelectorAll("*")].filter((e) => {
      if (!visible(e) || e.getBoundingClientRect().right <= document.documentElement.clientWidth + 1) return false;
      for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (getComputedStyle(p).overflowX !== "visible") return false;
      return true;
    });
    const first = out.filter((e) => !out.includes(e.parentElement)).slice(0, 3);
    say("past the edge", `the page is ${wide} pixels wider than the screen and slides sideways${first.length ? ": " + first.map(call).join(", ") : ""}`, first[0]);
  }
  for (const e of document.body.querySelectorAll("*")) {
    const s = getComputedStyle(e), own = [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim());
    if (own && ["hidden", "clip"].includes(s.overflowX) && s.textOverflow !== "ellipsis" && e.scrollWidth > e.clientWidth + 2 && visible(e)) say("text cut off", call(e), e);
  }

  // ---- everything that can be pressed or filled in
  const nameOf = (e) => {
    const by = (e.getAttribute("aria-labelledby") || "").split(/\s+/).map((i) => i && document.getElementById(i)?.textContent).filter(Boolean).join(" ");
    const labels = [...(e.labels || [])].map((l) => l.textContent).join(" "), pictures = [...e.querySelectorAll("img[alt],svg title,[aria-label]")].map((i) => i.getAttribute("alt") || i.getAttribute("aria-label") || i.textContent).join(" ");
    const button = e.matches("input[type=submit],input[type=button],input[type=reset]") ? e.value || (e.type === "submit" ? "send" : "") : e.matches("input[type=image]") ? e.alt : "";
    return [e.getAttribute("aria-label"), by, labels, button, e.matches("input,select,textarea") ? "" : e.textContent + " " + pictures, e.title].find((t) => t && t.trim()) || "";
  };
  const back = [scrollX, scrollY];
  const parts = [...document.querySelectorAll("a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=checkbox],[role=switch],[role=tab]")];
  for (const e of parts) {
    const target = e.labels?.length && e.matches("[type=checkbox],[type=radio]") ? e.labels[0] : e;
    if (!visible(target)) continue;
    if (!nameOf(e).trim()) say("no label", `${call(e)}${e.placeholder ? ` has only the gray hint "${short(e.placeholder, 24)}"` : " has no name for people who cannot see it"}`, e);
    if (e.disabled || getComputedStyle(e).pointerEvents === "none") continue;
    target.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
    const b = target.getBoundingClientRect(), cx = b.x + b.width / 2, cy = b.y + b.height / 2;
    const mine = (x, y) => { const hit = document.elementFromPoint(Math.min(innerWidth - 1, Math.max(0, x)), y); return hit && (target.contains(hit) || hit.closest("label")?.control === e); };
    if (cx >= 0 && cx < innerWidth && cy >= 0 && cy < innerHeight && getComputedStyle(e).display !== "inline") {
      const hit = document.elementFromPoint(cx, cy);
      if (hit && !mine(cx, cy) && !hit.contains(e)) say("covered", `${call(e)}: ${call(hit)} lies on top of it`, e);
    }
    const inText = e.matches("a") && getComputedStyle(e).display === "inline" && e.closest("p,li,dd,td,blockquote,figcaption,small")?.innerText.trim().length > e.innerText.trim().length + 12;
    if (width >= 1024 || inText || (b.width >= 43.5 && b.height >= 43.5)) continue; // a link inside a sentence may be low
    const reach = [[0, -21], [0, 21], [-21, 0], [21, 0]].every(([x, y]) => (x ? b.width >= 43.5 : b.height >= 43.5) || mine(cx + x, cy + y)); // made bigger with ::before?
    if (!reach) say("small tap", `${call(target)} is ${Math.round(b.width)} x ${Math.round(b.height)}`, target);
  }
  scrollTo({ left: back[0], top: back[1], behavior: "instant" });
  if (width < 600) for (const e of document.querySelectorAll("input:not([type=checkbox],[type=radio],[type=hidden],[type=submit],[type=button],[type=range],[type=file]),select,textarea"))
    if (visible(e) && parseFloat(getComputedStyle(e).fontSize) < 16) say("small text", `${call(e)} has ${getComputedStyle(e).fontSize} letters: iPhones zoom in when it is pressed (16 needed)`, e);

  // ---- pale text. The canvas turns every way to write a color (oklch, lab, names) into numbers
  const pen = Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true }), known = new Map();
  const numbers = (c) => { if (!known.has(c)) { pen.clearRect(0, 0, 1, 1); pen.fillStyle = c; pen.fillRect(0, 0, 1, 1); const d = pen.getImageData(0, 0, 1, 1).data; known.set(c, [d[0], d[1], d[2], d[3] / 255]); } return known.get(c); };
  const over = (top, under) => [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3]));
  const light = (c) => { const [r, g, b] = c.map((v) => ((v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)); return .2126 * r + .7152 * g + .0722 * b; };
  const pale = (e, color, words) => {
    const s = getComputedStyle(e), size = parseFloat(s.fontSize), layers = []; let see = 1;
    for (let p = e; p; p = p.parentElement) see *= Number(getComputedStyle(p).opacity);
    for (let p = e; p; p = p.parentElement) {
      const t = getComputedStyle(p); if (t.backgroundImage !== "none") return byEye.add(short(words, 24));
      const c = numbers(t.backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] === 1) break;
    }
    const ground = layers.reverse().reduce((under, c) => over(c, under), [255, 255, 255]), ink = numbers(color), a = light(over([ink[0], ink[1], ink[2], ink[3] * see], ground)), b = light(ground);
    const contrast = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), need = size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700) ? 3 : 4.5;
    if (contrast < need - .005) say("pale text", `"${short(words, 30)}" has contrast ${contrast.toFixed(1)}, needs ${need}`, e);
  };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), seen = new Set();
  for (let n; (n = walk.nextNode());) {
    const e = n.parentElement, words = n.data.trim();
    if (!words || seen.has(e) || e.closest("script,style,noscript,svg,option,:disabled,[aria-disabled=true]") || !visible(e)) continue;
    seen.add(e); const s = getComputedStyle(e);
    if (parseFloat(s.fontSize) < 12) say("small text", `"${short(words, 30)}" has ${s.fontSize} letters`, e);
    if (!s.webkitBackgroundClip.includes("text")) pale(e, s.color, words);
  }
  for (const e of document.querySelectorAll("input[placeholder],textarea[placeholder]")) if (visible(e) && !e.value) pale(e, getComputedStyle(e, "::placeholder").color, e.placeholder);

  // ---- the page itself
  for (const i of document.images) {
    if (!i.hasAttribute("alt")) say("no label", `picture without alt: ${short(i.getAttribute("src") || "", 50)} (alt="" if it is only decoration)`, i);
    if (i.complete && !i.naturalWidth && i.getAttribute("src")) say("broken", `picture does not load: ${short(i.getAttribute("src"), 60)}`, i);
  }
  if (!document.documentElement.lang) say("page", "<html> has no lang: it is read aloud with the wrong voice");
  if (!document.title.trim()) say("page", "no title: the tab shows the address");
  if (!document.querySelector("meta[name=viewport]")) say("page", "no viewport line: phones show the page tiny");
  if (!document.querySelector("link[rel~=icon]")) say("page", "no icon for the tab (link rel=icon)");
  const h1 = [...document.querySelectorAll("h1")].filter(visible).length; if (h1 !== 1) say("page", `${h1} main headings (h1), one is wanted`);
  const links = [...document.querySelectorAll("a[href]")].filter(visible).map((a) => ({ raw: a.getAttribute("href"), full: a.href, words: short(a.innerText || a.getAttribute("aria-label") || "", 30) }));
  const lost = links.filter((l) => l.raw === "#" || /^javascript:/i.test(l.raw) || (l.raw.length > 1 && l.raw[0] === "#" && l.raw.toLowerCase() !== "#top" && !document.getElementById(decodeURIComponent(l.raw.slice(1))))).map((l) => `"${l.words}" goes to ${l.raw}`);
  return { faults, links, lost, byEye: [...byEye] };
}
