// In your project: import pg from "pg"; export const { Pool } = pg;     and delete everything below.
// This is a small stand-in with the same calls (new Pool, query(text, values), end), so that the example runs without installing.
// It speaks PostgreSQL's own language to the real server. It knows no passwords and no TLS: for tests on this computer only.
import { connect } from "node:net";

const text = (s) => Buffer.from(s + "\0"), n16 = (n) => { const b = Buffer.alloc(2); b.writeInt16BE(n); return b; };
const n32 = (n) => { const b = Buffer.alloc(4); b.writeInt32BE(n); return b; };
const msg = (kind, ...parts) => { const body = Buffer.concat(parts); return Buffer.concat([Buffer.from(kind), n32(body.length + 4), body]); };
const read = { 16: (v) => v === "t", 21: Number, 23: Number, 114: JSON.parse, 3802: JSON.parse };          // bool, int2, int4, json, jsonb

class Client {
  constructor(url) {
    const u = new URL(url), waiting = []; let rest = Buffer.alloc(0), now = null;
    this.busy = Promise.resolve();
    this.socket = connect(Number(u.port || 5432), u.hostname);
    this.fail = (e) => { now?.no(e); now = null; };
    this.socket.on("error", this.fail).on("close", () => this.fail(new Error("the connection to PostgreSQL was closed")));
    this.ask = (bytes) => new Promise((yes, no) => { now = { yes, no, rows: [], cols: [], count: 0, error: null }; this.socket.write(bytes); });
    this.socket.on("data", (more) => {
      rest = Buffer.concat([rest, more]);
      while (rest.length >= 5 && rest.length > rest.readInt32BE(1)) {
        const kind = String.fromCharCode(rest[0]), end = rest.readInt32BE(1) + 1, b = rest.subarray(5, end); rest = rest.subarray(end);
        if (now) this.hear(kind, b, now);
        if (kind === "Z" && now) { const n = now; now = null; n.error ? n.no(n.error) : n.yes({ rows: n.rows, rowCount: n.count }); }
      }
    });
    const start = Buffer.concat([n32(196608), text("user"), text(u.username), text("database"), text(u.pathname.slice(1)), Buffer.from("\0")]);
    this.ready = this.ask(Buffer.concat([n32(start.length + 4), start]));
    this.ready.catch(() => {});
  }
  hear(kind, b, now) {
    if (kind === "T") for (let i = 2, n = b.readInt16BE(0); n > 0; n--) {
      const e = b.indexOf(0, i); now.cols.push([b.toString("utf8", i, e), b.readInt32BE(e + 7)]); i = e + 19;
    } else if (kind === "D") {
      const row = {}; let i = 2;
      for (const [name, type] of now.cols) {
        const size = b.readInt32BE(i); i += 4;
        const v = size < 0 ? null : b.toString("utf8", i, i += size);
        row[name] = v === null ? null : (read[type] ?? String)(v);
      }
      now.rows.push(row);
    } else if (kind === "C") now.count = Number(b.toString("utf8", 0, b.length - 1).split(" ").pop()) || 0;
    else if (kind === "E") {
      const f = Object.fromEntries(b.toString("utf8").split("\0").filter(Boolean).map((x) => [x[0], x.slice(1)]));
      now.error = Object.assign(new Error(f.M), { code: f.C, detail: f.D, constraint: f.n });
    } else if (kind === "R" && b.readInt32BE(0) !== 0) this.socket.destroy(new Error("this stand-in knows no passwords: use the package pg"));
  }
  query(sql, values = []) {
    const params = values.map((v) => { if (v == null) return n32(-1); const b = Buffer.from(String(v)); return Buffer.concat([n32(b.length), b]); });
    const bytes = Buffer.concat([msg("P", text(""), text(sql), n16(0)), msg("B", text(""), text(""), n16(0), n16(params.length), ...params, n16(0)),
      msg("D", Buffer.from("P\0")), msg("E", text(""), n32(0)), msg("S")]);
    const answer = this.busy.then(() => this.ready).then(() => this.ask(bytes));
    this.busy = answer.catch(() => {});
    return answer;
  }
}

export class Pool {
  constructor({ connectionString, max = 5 }) { this.url = connectionString; this.max = max; this.all = []; this.next = 0; }
  query(sql, values) {
    if (this.all.length < this.max) this.all.push(new Client(this.url));
    return this.all[this.next++ % this.all.length].query(sql, values);
  }
  async end() { for (const c of this.all) { await c.busy; c.socket.end(msg("X")); } this.all = []; }
}
