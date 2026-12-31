// A room where the server decides: players only send what they want to do. For Colyseus 0.18.
//   npm install colyseus @colyseus/schema express          node field.mjs            starts it on port 2567
// Kept safe: speed, walls, score and names are the server's. A lost connection has 20 seconds to come back to the same player.
import { Room, defineServer, defineRoom } from "colyseus";
import { schema, t } from "@colyseus/schema";

export const Player = schema({ name: t.string(), x: t.number(), y: t.number(), score: t.uint16(), here: t.boolean() });
export const Field = schema({ players: t.map(Player), coinX: t.number(), coinY: t.number() }); // 0.18 wants t.string(), not "string" as in older guides;
export const WIDE = 800, HIGH = 450, SPEED = 180;
const one = (v) => (Number.isFinite(v) ? Math.max(-1, Math.min(1, v)) : 0); // whatever a client sends becomes -1..1

export class FieldRoom extends Room {
  maxClients = 8;
  patchRate = 50; // the state goes out 20 times a second, clients draw in between
  wishes = new Map();
  onCreate() {
    this.state = new Field(); this.coin();
    this.onMessage("go", (client, m) => { this.wishes.set(client.sessionId, { x: one(m?.x), y: one(m?.y) }); }); // a wish, never a place
    this.setSimulationInterval((ms) => this.step(Math.min(ms, 100) / 1000), 1000 / 30);
  }
  onJoin(client, options) { this.state.players.set(client.sessionId, new Player().assign({ name: String(options?.name ?? "").replace(/[^\p{L}\p{N} _-]/gu, "").slice(0, 12) || "guest", x: WIDE / 2, y: HIGH / 2, score: 0, here: true })); }
  onDrop(client) { const p = this.state.players.get(client.sessionId); if (p) p.here = false; this.wishes.delete(client.sessionId); this.allowReconnection(client, 20); } // the line broke
  onReconnect(client) { const p = this.state.players.get(client.sessionId); if (p) p.here = true; }
  onLeave(client) { this.state.players.delete(client.sessionId); this.wishes.delete(client.sessionId); } // went away, or did not come back in time
  coin() { this.state.coinX = 40 + Math.random() * (WIDE - 80); this.state.coinY = 40 + Math.random() * (HIGH - 80); }
  step(dt) {
    for (const [id, w] of this.wishes) {
      const p = this.state.players.get(id); if (!p) continue; const long = Math.max(1, Math.hypot(w.x, w.y)); // two keys are not faster than one
      p.x = Math.max(12, Math.min(WIDE - 12, p.x + (w.x / long) * SPEED * dt)); p.y = Math.max(12, Math.min(HIGH - 12, p.y + (w.y / long) * SPEED * dt));
      if (Math.hypot(p.x - this.state.coinX, p.y - this.state.coinY) < 22) { p.score++; this.coin(); }
    }
  }
}
export const server = defineServer({ rooms: { field: defineRoom(FieldRoom) }, greet: false });

/** For the client: draws others 100 ms late, between two known places, so they glide instead of jumping. add(x, y) at every change, at() at every frame. */
export function glide(late = 100, clock = () => performance.now()) {
  const known = []; return { add(x, y) { const now = clock(), last = known.at(-1); if (last && now - last.t > 120) known.push({ t: now - 50, x: last.x, y: last.y }); /* he stood still: he starts from there, not from long ago */ known.push({ t: now, x, y }); while (known.length > 20) known.shift(); }, at() { const t = clock() - late, i = known.findIndex((k) => k.t > t); if (i < 1) return known.at(i === 0 ? 0 : -1); const [a, b] = [known[i - 1], known[i]], s = (t - a.t) / (b.t - a.t); return { x: a.x + (b.x - a.x) * s, y: a.y + (b.y - a.y) * s }; } };
}
if (process.argv[1]?.endsWith("field.mjs")) { const port = Number(process.env.PORT || 2567); await server.listen(port); console.log(`The field is open on port ${port}`); }
