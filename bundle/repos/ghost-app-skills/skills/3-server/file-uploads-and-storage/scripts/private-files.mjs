// Takes uploads, keeps them private, and hands them out with links that end after 5 minutes. Node 22, no packages.
//   node scripts/private-files.mjs demo OUT     sends good and bad files to itself, checks every answer, files are in OUT
//   node scripts/private-files.mjs serve OUT    leaves it running on http://127.0.0.1:8788 with a small page to try
// "ana" and "ben" stand for a real sign-in. The table of files is a list in memory: in your app it is a table in the database.
import http from "node:http";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { createHash, createHmac, randomBytes, randomUUID, timingSafeEqual } from "node:crypto";
import { look, judge, makePng } from "./check-kind.mjs";

const SHOW = new Set(["image/png", "image/jpeg", "image/webp"]); // may be shown in the browser, all others are only downloaded
class Problem extends Error { constructor(status, code, title) { super(title); Object.assign(this, { status, code, title }); } }

export function fileServer({ folder, secret = process.env.LINK_SECRET ?? randomBytes(32).toString("hex"), maxBytes = 5_000_000, quota = 50_000_000, now = Date.now }) {
  const waiting = path.join(folder, "incoming"), store = path.join(folder, "store"), table = new Map();
  for (const d of [waiting, store]) fs.mkdirSync(d, { recursive: true, mode: 0o700 });
  const placeOf = (id) => path.join(store, id.slice(0, 2), id); // only our own random name, never the person's
  const used = (who) => [...table.values()].filter((f) => f.owner === who).reduce((sum, f) => sum + f.size, 0);

  const sign = (id, until) => createHmac("sha256", secret).update(`file\n${id}\n${until}`).digest("base64url");
  function link(id, seconds = 300) { const until = Math.floor(now() / 1000) + seconds; return `/files/${id}?until=${until}&sig=${sign(id, until)}`; }
  function linkIsGood(id, until, sig) {
    const a = Buffer.from(sig ?? ""), b = Buffer.from(sign(id, until));
    return a.length === b.length && timingSafeEqual(a, b) && Number(until) * 1000 > now();
  }
  async function take(req, who, name) {
    const said = Number(req.headers["content-length"] ?? NaN), tooBig = () => new Problem(413, "too_big", `This file is too big. At most ${Math.floor(maxBytes / 1e6)} MB.`);
    if (said > maxBytes) throw tooBig(); // before a single byte is read
    const id = randomUUID(), part = path.join(waiting, id), hash = createHash("sha256"), heads = []; let size = 0, head = 0;
    const out = await fs.promises.open(part, "wx", 0o600);
    try {
      for await (const chunk of req) { // piece by piece: the file never lies in the memory as a whole
        if ((size += chunk.length) > maxBytes) throw tooBig();
        if (head < 262_144) { heads.push(chunk.subarray(0, 262_144 - head)); head += heads.at(-1).length; }
        hash.update(chunk); await out.writeFile(chunk);
      }
      await out.close();
      const found = look(Buffer.concat(heads)), got = judge(found, { name, size, maxBytes });
      if (!got.ok) throw new Problem(got.code === "too_big" ? 413 : 415, got.code, got.why);
      if (used(who) + size > quota) throw new Problem(409, "full", "Your space is full. Delete something first."); // in a database: in one transaction with the new row
      fs.mkdirSync(path.dirname(placeOf(id)), { recursive: true, mode: 0o700 }); fs.renameSync(part, placeOf(id));
      const row = { id, owner: who, name, type: found.type, width: found.width, height: found.height, size, sha256: hash.digest("hex"), made: new Date(now()).toISOString() };
      table.set(id, row); return row;
    } catch (e) { await out.close().catch(() => {}); fs.rmSync(part, { force: true }); throw e; } // also when the caller hangs up
  }
  function cleanName(text) { // only for showing and for the download, never for a path
    let t = ""; try { t = decodeURIComponent(text ?? ""); } catch { /* no name then */ }
    t = t.normalize("NFC").replace(/[\p{C}/\\:*?"<>|]/gu, "").replace(/^\.+/, "").trim(); // cut by whole signs: half of an emoji would break every later answer
    return [...t].slice(-120).join("") || "file";
  }
  /** Files nobody finished, and files without a row, older than a day. Run it once a day. */
  function sweep(olderMs = 86_400_000) {
    let gone = 0;
    for (const dir of [waiting, store]) for (const f of fs.readdirSync(dir, { recursive: true, withFileTypes: true })) {
      const p = path.join(f.parentPath, f.name); if (f.isFile() && !table.has(f.name) && now() - fs.statSync(p).mtimeMs >= olderMs) { fs.rmSync(p); gone++; }
    }
    return gone;
  }
  const server = http.createServer({ requestTimeout: 120_000 }, async (req, res) => {
    const json = (status, body, type = "application/json") => { res.writeHead(status, { "content-type": type, "cache-control": "no-store", "x-content-type-options": "nosniff", ...(!req.complete && { connection: "close" }) }); res.end(JSON.stringify(body)); };
    try {
      const url = new URL(`http://x${req.url}`), one = /^\/(v1\/)?files\/([0-9a-f-]{36})(\/link)?$/.exec(url.pathname);
      if (req.method === "GET" && url.pathname === "/") { res.writeHead(200, { "content-type": "text/html; charset=utf-8" }); return res.end(PAGE); }
      if (req.method === "GET" && one && !one[1] && !one[3]) { // the link itself is the permission
        if (!linkIsGood(one[2], url.searchParams.get("until"), url.searchParams.get("sig"))) throw new Problem(403, "link_over", "This link is over. Open the file in the app again.");
        const f = table.get(one[2]); if (!f) throw new Problem(404, "gone", "This file is not here any more.");
        const way = SHOW.has(f.type) && url.searchParams.get("save") !== "1" ? "inline" : "attachment";
        res.writeHead(200, { "content-type": f.type, "content-length": f.size, "x-content-type-options": "nosniff", "content-security-policy": "default-src 'none'; sandbox", "cache-control": "private, max-age=300",
          "content-disposition": `${way}; filename="${f.name.replace(/[^\x20-\x7e]|"/g, "_")}"; filename*=UTF-8''${encodeURIComponent(f.name).replace(/['()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`)}` });
        return fs.createReadStream(placeOf(f.id)).on("error", () => res.destroy()).pipe(res);
      }
      const who = /^Bearer (ana|ben)$/.exec(req.headers.authorization ?? "")?.[1]; if (!who) throw new Problem(401, "sign_in", "Sign in first.");
      if (req.method === "POST" && url.pathname === "/v1/files") { const f = await take(req, who, cleanName(url.searchParams.get("name"))); return json(201, { ...f, link: link(f.id) }); }
      const f = one?.[1] ? table.get(one[2]) : null; if (!f || f.owner !== who) throw new Problem(404, "not_found", "There is no such file.");
      if (req.method === "GET" && one[3]) return json(200, { link: link(f.id), seconds: 300 });
      if (req.method === "DELETE" && !one[3]) { table.delete(f.id); fs.rmSync(placeOf(f.id), { force: true }); return json(200, { ok: true }); } // first the row, then the file: sweep() finds what is left
      throw new Problem(405, "wrong_method", "This does not work here.");
    } catch (e) {
      if (res.destroyed) return; // nobody is there any more
      const p = e instanceof Problem ? e : new Problem(500, "our_fault", "Something broke on our side. Try again in a minute."); if (p !== e) console.error(e);
      json(p.status, { type: `/problems/${p.code}`, title: p.title, status: p.status, code: p.code }, "application/problem+json");
    }
  });
  return { server, link, sweep, table, waiting, store };
}

const PAGE = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Add a picture</title>
<style>body{font:17px/1.5 system-ui,sans-serif;margin:0;background:#f3f6f4;color:#17251d}main{max-width:34rem;margin:0 auto;padding:2rem 1rem}h1{font-size:1.6rem;margin:0 0 .25rem}
label{display:block;margin:1.25rem 0;padding:2rem 1rem;border:2px dashed #5b7a69;border-radius:14px;background:#fff;text-align:center;cursor:pointer}label:focus-within,label.over{outline:3px solid #146b43;border-style:solid}
input{position:absolute;opacity:0;width:1px;height:1px}b{color:#146b43}li{display:grid;grid-template-columns:72px minmax(0,1fr) auto;gap:.25rem .9rem;align-items:center;background:#fff;border-radius:12px;padding:.75rem;margin:.6rem 0}ul{padding:0;list-style:none}
.pic{width:72px;height:72px;border-radius:8px;object-fit:cover;background:#dfe8e2}.t{overflow-wrap:anywhere}small{display:block;color:#4a5b51}.bad small{color:#a3201a}progress{width:100%;accent-color:#146b43}button{font:inherit;min-height:44px;padding:0 .9rem;border:1px solid #8ba397;border-radius:10px;background:#fff}</style>
<main><h1>Add a picture</h1><small>PNG, JPEG or WebP, up to 5 MB each. Only you can see them.</small>
<label id="drop"><input type="file" id="f" accept="image/png,image/jpeg,image/webp" multiple><b>Choose pictures</b> or drop them here</label><ul id="l" aria-live="polite"></ul></main>
<script>const f=document.querySelector("#f"),l=document.querySelector("#l"),d=document.querySelector("#drop"),auth="Bearer ana";
function send(file){const li=document.createElement("li"),pic=document.createElement("img"),t=document.createElement("div"),s=document.createElement("small"),p=document.createElement("progress"),b=document.createElement("button");let id;
pic.className="pic";pic.alt="";t.className="t";t.textContent=file.name;s.textContent="Sending";p.max=1;p.value=0;b.type="button";b.textContent="Stop";t.append(s,p);li.append(pic,t,b);l.prepend(li);
const x=new XMLHttpRequest();x.open("POST","/v1/files?name="+encodeURIComponent(file.name));x.setRequestHeader("authorization",auth);x.setRequestHeader("content-type","application/octet-stream");
x.upload.onprogress=e=>{p.value=e.loaded/e.total};const bad=w=>{li.className="bad";s.textContent=w;p.remove();b.textContent="Remove"};
x.onload=()=>{let a={};try{a=JSON.parse(x.response)}catch{}if(x.status!==201)return bad(a.title||"This did not work. Try again.");id=a.id;pic.src=a.link;pic.alt=file.name;s.textContent=a.width+" x "+a.height+", "+Math.max(1,Math.round(a.size/1000))+" KB";p.remove();b.textContent="Delete"};
x.onerror=()=>bad("The connection broke. Choose the file again.");b.onclick=async()=>{if(x.readyState!==4)x.abort();if(id){if(!confirm("Delete "+file.name+" for good?"))return;const r=await fetch("/v1/files/"+id,{method:"DELETE",headers:{authorization:auth}});if(!r.ok)return bad("Could not delete it. Try again.")}li.remove()};
if(file.size>5e6)bad("This file is too big. At most 5 MB.");else x.send(file)}
f.onchange=()=>{[...f.files].forEach(send);f.value=""};d.ondragover=e=>{e.preventDefault();d.className="over"};d.ondragleave=()=>d.className="";d.ondrop=e=>{e.preventDefault();d.className="";[...e.dataTransfer.files].forEach(send)}</script></html>`;

async function demo(folder) {
  fs.rmSync(path.join(folder, "files"), { recursive: true, force: true }); let time = Date.now(); const bad = [];
  const { server, sweep, waiting, table, store } = fileServer({ folder: path.join(folder, "files"), maxBytes: 100_000, quota: 30_000, now: () => time });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok)); const port = server.address().port, base = `http://127.0.0.1:${port}`;
  const ask = (method, to, who = "ana", body) => fetch(base + to, { method, body, headers: who ? { authorization: `Bearer ${who}` } : {} });
  const check = (what, ok) => { console.log(`${ok ? "ok " : "BAD"} ${what}`); if (!ok) bad.push(what); };
  const png = makePng(90, 60), sent = await ask("POST", `/v1/files?name=${encodeURIComponent("../../Été \"sun\".png")}`, "ana", png), f = await sent.json();
  check("a picture is taken, with its real kind and size", sent.status === 201 && f.type === "image/png" && f.width === 90 && f.size === png.length);
  check("it lies under our own name, not the person's", !f.name.includes("/") && fs.existsSync(path.join(store, f.id.slice(0, 2), f.id)));
  const got = await fetch(base + f.link), same = Buffer.from(await got.arrayBuffer()).equals(png);
  check("the link gives back the same bytes, with safe headers", got.status === 200 && same && got.headers.get("x-content-type-options") === "nosniff" && got.headers.get("content-security-policy").includes("sandbox"));
  check("a changed link is refused", (await fetch(base + f.link.replace(/until=\d/, "until=9"))).status === 403 && (await fetch(`${base}/files/${f.id}`)).status === 403);
  check("ben gets no link and cannot delete", (await ask("GET", `/v1/files/${f.id}/link`, "ben")).status === 404 && (await ask("DELETE", `/v1/files/${f.id}`, "ben")).status === 404);
  const long = await (await ask("POST", `/v1/files?name=${encodeURIComponent(`${"\u{1F600}".repeat(130)}a.png`)}`, "ana", png)).json(); check("a long name of emoji can still be opened", [...long.name].length === 120 && (await fetch(base + long.link)).status === 200);
  time += 301_000; check("after 5 minutes the link is over", (await fetch(base + f.link)).status === 403);
  const lie = await ask("POST", "/v1/files?name=cat.png", "ana", "<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>");
  check("an SVG that says it is a PNG is refused", lie.status === 415 && (await lie.json()).code === "not_allowed");
  check("too big is refused", (await ask("POST", "/v1/files?name=a.png", "ana", Buffer.alloc(100_001))).status === 413);
  const raw = (text, end) => new Promise((ok) => { const s = net.connect(port, "127.0.0.1", () => { s.write(text); if (end) setTimeout(() => s.destroy(), 80); }); let t = ""; s.on("data", (d) => (t += d)); s.on("error", () => {}); s.on("close", () => ok(t)); s.setTimeout(3000, () => s.destroy()); });
  const head = "POST /v1/files?name=a.png HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer ana\r\n";
  check("too big without a stated size too", /^HTTP\/1\.1 413/.test(await raw(`${head}Transfer-Encoding: chunked\r\n\r\n186A1\r\n${"x".repeat(100_001)}\r\n`)));
  await raw(`${head}Content-Length: 5000\r\n\r\nonly a part`, true); await new Promise((ok) => setTimeout(ok, 100));
  check("nothing half is left behind", fs.readdirSync(waiting).length === 0);
  let last; for (let i = 0; i < 12; i++) last = await ask("POST", "/v1/files?name=a.png", "ana", Buffer.concat([makePng(8, 8), Buffer.alloc(4000)]));
  check("each person has only so much space", last.status === 409 && table.size > 1);
  const gone = await ask("DELETE", `/v1/files/${f.id}`); check("deleted: row and file are gone", gone.ok && !table.has(f.id) && !fs.existsSync(path.join(store, f.id.slice(0, 2), f.id)));
  fs.writeFileSync(path.join(waiting, "left-over"), "x"); time += 90_000_000; const before = table.size; check("the daily sweep takes only what belongs to nobody", sweep() === 1 && fs.readdirSync(store, { recursive: true, withFileTypes: true }).filter((x) => x.isFile()).length === before && before > 0);
  server.close(); server.closeAllConnections(); console.log(bad.length ? `${bad.length} wrong` : `OK, files in ${folder}`); process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  const [what, folder] = process.argv.slice(2);
  if (what === "demo" && folder) await demo(folder);
  else if (what === "serve" && folder) fileServer({ folder }).server.listen(8788, "127.0.0.1", () => console.log("http://127.0.0.1:8788"));
  else { console.error("node private-files.mjs demo OUT | serve OUT"); process.exitCode = 2; }
}
