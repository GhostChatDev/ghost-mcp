// A simple playtest bot for match3/: every half second (a quick human), take the first swap that makes a match
// (window.game.hint), walk the cursor to it with the arrows, press Space, then the arrow toward its neighbour.
export default function bot(game, key, mem) {
  if (!game.idle) return;
  if ((mem.wait = (mem.wait ?? 30) - 1) > 0) return;
  const h = game.hint, p = game.player, s = game.selected;
  if (!h) return;
  if (s && (s.c !== h.a.c || s.r !== h.a.r)) { key.tap("Space"); return; }         // drop a wrong pick (cursor is on it)
  if (s) { key.tap(h.b.c > h.a.c ? "ArrowRight" : "ArrowDown"); mem.wait = 30; return; } // hint.b is right of or below hint.a
  if (p.x < h.a.c) key.tap("ArrowRight");
  else if (p.x > h.a.c) key.tap("ArrowLeft");
  else if (p.y < h.a.r) key.tap("ArrowDown");
  else if (p.y > h.a.r) key.tap("ArrowUp");
  else key.tap("Space");
}
