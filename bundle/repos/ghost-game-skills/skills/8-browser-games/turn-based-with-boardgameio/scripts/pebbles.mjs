// A whole turn game in boardgame.io's shape: rules as plain functions, a hidden bag, illegal moves refused, an end.   node scripts/pebbles.mjs  tests it.
// Two players take 1 to 3 pebbles from one of three heaps; who takes the last one wins. Swap in your own rules and keep the tests.
//   import { Client } from "boardgame.io/client";  const c = Client({ game: Pebbles }); c.start(); c.moves.take(0, 2);
// boardgame.io 0.50 is the last version (2022) and works. The library is only needed to play, not to test the rules.
const INVALID_MOVE = "INVALID_MOVE"; // the same word as import { INVALID_MOVE } from "boardgame.io/core"

export const Pebbles = {
  name: "pebbles", minPlayers: 2, maxPlayers: 2,
  // Chance only through `random`: with the server's dice nobody can roll again, and undo and replays stay the same
  setup: ({ random }) => ({ heaps: [3, 5, 7], bag: random.Shuffle(["owl", "fox", "hare"]), found: { 0: [], 1: [] } }),
  turn: { minMoves: 1, maxMoves: 1 },
  moves: { take: { client: false, move: ({ G, playerID }, heap, many) => { // client: false = only the server plays it: a player's copy has no bag to draw from
    if (!Number.isInteger(heap) || !Number.isInteger(many) || many < 1 || many > 3 || !(G.heaps[heap] >= many)) return INVALID_MOVE; G.heaps[heap] -= many; if (G.heaps[heap] === 0) G.found[playerID].push(G.bag.pop()); } } }, // an emptied heap hides a charm
  endIf: ({ G, ctx }) => (G.heaps.every((n) => n === 0) ? { winner: ctx.currentPlayer } : undefined),
  playerView: ({ G }) => ({ ...G, bag: Array.isArray(G.bag) ? G.bag.length : G.bag }), // it runs on the server and once more on the client
  // players see how many are left, never which
  ai: { enumerate: (G) => G.heaps.flatMap((n, heap) => [1, 2, 3].filter((k) => k <= n).map((k) => ({ move: "take", args: [heap, k] }))) },
};

/** Plays the rules without the library: enough for tests. A move changes a copy, an illegal one nothing. */
export function table(game, dice = Math.random) {
  const random = { Shuffle: (l) => { const a = [...l]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(dice() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; } };
  let G = game.setup({ random }); const ctx = { currentPlayer: "0", turn: 1, gameover: undefined };
  return { ctx, get G() { return G; }, see: (playerID) => game.playerView({ G, ctx, playerID }),
    move(playerID, name, ...args) { if (ctx.gameover || playerID !== ctx.currentPlayer) return false; const next = structuredClone(G); if ((game.moves[name].move ?? game.moves[name])({ G: next, ctx, playerID, random }, ...args) === INVALID_MOVE) return false; G = next; ctx.gameover = game.endIf({ G, ctx }); if (!ctx.gameover) { ctx.currentPlayer = ctx.currentPlayer === "0" ? "1" : "0"; ctx.turn++; } return true; } };
}

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("pebbles.mjs")) {
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } }, t = table(Pebbles), before = JSON.stringify(t.G);
  for (const [who, heap, n, why] of [["1", 0, 1, "not his turn"], ["0", 0, 4, "too many"], ["0", 0, 0, "none"], ["0", 9, 1, "no such heap"], ["0", 0, 1.5, "half a pebble"], ["0", 1, "2", "a word instead of a number"], ["0", "length", 3, "the length of the list as a heap: that emptied the table and won"]]) is(!t.move(who, "take", heap, n) && JSON.stringify(t.G) === before, `refused and nothing changed: ${why}`);
  is(t.move("0", "take", 0, 3) && t.G.found[0].length === 1 && t.see("1").bag === 2 && !JSON.stringify(t.see("1").bag).includes("o"), "takes, finds, and the bag stays hidden");
  let games = 0; for (let g = 0; g < 300; g++) { const p = table(Pebbles); while (!p.ctx.gameover) { const all = Pebbles.ai.enumerate(p.G), m = all[Math.floor(Math.random() * all.length)]; is(p.move(p.ctx.currentPlayer, m.move, ...m.args), "a listed move is allowed"); is(p.ctx.turn < 16, "every game ends"); } games++; is(!p.move("0", "take", 0, 1), "nothing after the end"); }
  let lib = "the library is not installed here: npm install boardgame.io, then this also plays through it";
  const mod = await import("boardgame.io/dist/cjs/client.js").catch(() => null);
  if (mod) { const { Client } = mod.default ?? mod, c = Client({ game: Pebbles, debug: false }); c.start(); c.moves.take(0, 9); is(c.getState().G.heaps[0] === 3, "the library refuses too"); c.moves.take(0, 3); is(c.getState().ctx.currentPlayer === "1" && c.getState().G.bag === 2, "and plays on"); while (!c.getState().ctx.gameover) { const m = Pebbles.ai.enumerate(c.getState().G)[0]; c.moves[m.move](...m.args); } 
    const { Local } = await import("boardgame.io/dist/cjs/multiplayer.js").then((m) => m.default ?? m), seat = (playerID) => { const s = Client({ game: Pebbles, multiplayer: Local(), playerID, debug: false }); s.start(); return s; }, ada = seat("0"), bo = seat("1"); // as online: a server and two players
    ada.moves.take(0, 3); is(bo.getState().G.heaps[0] === 0 && bo.getState().G.bag === 2 && !JSON.stringify(bo.getState().G.bag).includes("["), "online the other sees the move and only how many are left"); ada.moves.take(1, 1); is(bo.getState().G.heaps[1] === 5, "online nobody moves twice"); lib = "played through boardgame.io too, alone and as two players"; }
  console.log(`PASS: seven illegal moves refused, ${games} games end, nothing hidden is shown; ${lib}`);
}
