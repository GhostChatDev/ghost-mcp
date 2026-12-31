// Two real clients play in the real room: node scripts/two_players.mjs   (npm install colyseus @colyseus/schema @colyseus/sdk express)
import { server, glide, SPEED } from "./field.mjs"; import { Client, Callbacks } from "@colyseus/sdk";
const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }, wait = (ms) => new Promise((r) => setTimeout(r, ms)), until = async (f, what) => { for (let i = 0; i < 100; i++) { if (f()) return; await wait(50); } is(false, `waited 5 seconds for: ${what}`); };
const port = 20000 + Math.floor(Math.random() * 20000); await server.listen(port); const open = () => new Client(`http://127.0.0.1:${port}`);
const ada = await open().joinOrCreate("field", { name: "Ada<script>" }), bo = await open().joinOrCreate("field", { name: "Bo", score: 99, x: 5 }); is(ada.roomId === bo.roomId, "both are in one room");
await until(() => ada.state.players?.size === 2 && bo.state.players?.size === 2, "both see two players"); const seen = (room, who) => room.state.players.get(who.sessionId);
is(seen(bo, ada).name === "Adascript" && seen(ada, bo).score === 0 && seen(ada, bo).x === 400, "names are cleaned, nobody brings his own score or place");
const came = [], moved = []; Callbacks.get(bo).onAdd("players", (p, id) => { came.push(id); Callbacks.get(bo).onChange(p, () => moved.push(p.x)); }); is(came.length === 2, "the client is told who is there");
const x0 = seen(bo, ada).x, t = Date.now(); ada.send("go", { x: 1e9, y: 0, score: 50 }); await wait(700); ada.send("go", { x: 0, y: 0 }); await wait(200); const went = seen(bo, ada).x - x0, most = (SPEED * (Date.now() - t)) / 1000;
is(went > 60 && went <= most + 5, `Bo sees Ada run, and no faster than allowed: ${went.toFixed(0)} of at most ${most.toFixed(0)}`);
for (const bad of [null, "x", { x: "5", y: NaN }, { x: {}, y: [] }]) bo.send("go", bad); await wait(200); is(Number.isFinite(seen(ada, bo).x) && seen(ada, bo).x === 400, "nonsense moves nobody");
bo.reconnection.minUptime = 0; bo.connection.close(4010); await until(() => seen(ada, bo)?.here === false, "Ada sees that Bo is away"); await until(() => seen(ada, bo)?.here === true, "Bo is back as the same player");
await bo.leave(); await until(() => ada.state.players.size === 1, "Bo went home"); let now = 0; is(moved.length > 5, "and every move"); const g = glide(100, () => now); g.add(0, 0); now = 100; g.add(10, 0); now = 150; is(Math.abs(g.at().x - 5) < 1e-9, "others glide between two known places"); now = 5000; g.add(19, 0); is(g.at().x === 10, `who rested starts softly: ${g.at().x}`);
console.log("PASS: two clients, one truth; speed, score and names are the server's, nonsense is ignored, a lost line comes back"); process.exit(0);
