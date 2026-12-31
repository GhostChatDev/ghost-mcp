// Borrow Shed: neighbours lend each other tools. Made to be tested: the database and the clock come in from outside.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { lateFee, plusDays } from "./rules.mjs";

export const hash = (token) => createHash("sha256").update(token).digest("hex");
const safe = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const page = (tools) => `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Borrow Shed</title><style>body{font:16px/1.5 system-ui;margin:0 auto;max-width:640px;padding:24px 16px;color:#1d2620;background:#f6f4ee}
h1{font-size:28px;margin:0 0 16px}ul{list-style:none;margin:0;padding:0}li{display:flex;justify-content:space-between;align-items:center;gap:12px;
background:#fff;border:1px solid #d8d5ca;border-radius:12px;padding:12px 16px;margin:0 0 8px}button{font:inherit;min-height:44px;padding:0 20px;border:0;
border-radius:10px;background:#1f5a3d;color:#fff}button:disabled{background:#e4e1d6;color:#5b6058}</style>
<h1>Tools near you</h1><ul>${tools.map((t) => `<li><span>${safe(t.name)}</span><button data-tool="${t.id}"${t.taken ? " disabled" : ""}>${t.taken ? "Lent out" : "Borrow"}</button></li>`).join("")}</ul>
<p role="status"></p><script>
document.querySelector("ul").onclick = async (e) => {
  const b = e.target.closest("button"); if (!b) return;
  b.disabled = true; b.textContent = "One moment";
  const r = await fetch("/api/tools/" + b.dataset.tool + "/borrow", { method: "POST" }), said = await r.json();
  b.textContent = r.ok ? "Yours until " + said.due : "Lent out";
  document.querySelector("[role=status]").textContent = r.ok ? "" : said.error;
};</script></html>`;

export function createApp({ pool, today = () => new Date().toISOString().slice(0, 10) }) {
  const routes = [
    ["GET", /^\/api\/loans$/, async ({ me }) =>
      [200, (await pool.query("select id, tool_id, due::text, returned::text from loans where person_id = $1 order by id", [me.id])).rows]],
    ["POST", /^\/api\/tools\/(\d{1,9})\/borrow$/, async ({ me, id }) => {
      try {
        const { rows } = await pool.query(
          "insert into loans (tool_id, person_id, due) select id, $2, $3 from tools where id = $1 returning id, due::text", [id, me.id, plusDays(today(), 7)]);
        return rows[0] ? [201, rows[0]] : [404, { error: "This tool is not here any more." }];
      } catch (e) {
        if (e.code === "23505") return [409, { error: "Somebody was faster. Try another tool." }];   // the unique index said no
        throw e;
      }
    }],
    ["POST", /^\/api\/loans\/(\d{1,9})\/return$/, async ({ me, id }) => {
      const { rows } = await pool.query(
        "update loans set returned = $3 where id = $1 and person_id = $2 and returned is null returning due::text", [id, me.id, today()]);
      return rows[0] ? [200, { feeCents: lateFee(rows[0].due, today()) }] : [404, { error: "There is no such loan of yours." }];
    }],
    ["DELETE", /^\/api\/tools\/(\d{1,9})$/, async ({ me, id }) => {
      const { rowCount } = await pool.query("delete from tools where id = $1 and owner_id = $2", [id, me.id]);
      return rowCount ? [204] : [404, { error: "There is no such tool of yours." }];
    }],
  ];
  return createServer(async (req, res) => {
    const send = (status, body) => { res.writeHead(status, { "content-type": "application/json" }); res.end(body && JSON.stringify(body)); };
    try {
      // a page on another website must not press our buttons for somebody who is signed in here
      if (req.method !== "GET" && !["same-origin", "none", undefined].includes(req.headers["sec-fetch-site"])) return send(403, { error: "This came from another website." });
      const token = /(?:^|; )session=([^;]+)/.exec(req.headers.cookie ?? "")?.[1] ?? "";
      const me = (await pool.query("select id, name from people where token_hash = $1", [hash(token)])).rows[0];
      if (!me) return send(401, { error: "Please sign in first." });
      if (req.method === "GET" && req.url === "/") {
        const { rows } = await pool.query(`select t.id, t.name, l.id is not null as taken from tools t
          left join loans l on l.tool_id = t.id and l.returned is null order by t.name`);
        res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
        return res.end(page(rows));
      }
      for (const [method, path, work] of routes) {
        const hit = req.method === method && path.exec(req.url);
        if (hit) return send(...await work({ me, id: hit[1] }));
      }
      send(404, { error: "Nothing here." });
    } catch (e) {
      console.error(e);
      send(500, { error: "This did not work. It is our mistake, please try again." });
    }
  });
}
