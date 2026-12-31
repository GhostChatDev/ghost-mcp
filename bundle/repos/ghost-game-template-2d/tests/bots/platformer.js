// A simple playtest bot for platformer/: hold right, jump at walls, gaps, spikes and walkers. It plays through real
// key events (tests/lib.mjs runs it every frame), so a level it cannot finish has a jump a player cannot make either
// (or one that needs more than holding right: then teach the bot, and say so in the level notes).
export default function bot(game, key, mem) {
  const T = game.tile, m = game.map, p = game.player;
  const solid = (c, r) => c < 0 || c >= m[0].length || m[r]?.[c] === "#";
  const r = Math.floor((p.y - 1) / T);                   // the row the feet are in
  const a = Math.floor((p.x + 11 + 18) / T);             // the column just ahead of the front edge
  key("ArrowRight", true);
  if (p.onGround && !mem.rising) {
    const wall = solid(a, r) || solid(a, r - 1);
    const gap = [1, 2, 3, 4].every((k) => !solid(a, r + k)); // a pit, not a step down to lower ground
    const spike = m[r]?.[a] === "^" || m[r]?.[a + 1] === "^";
    const enemy = game.enemies.some((e) => e.x - p.x > 0 && e.x - p.x < 95 && Math.abs(e.y - p.y) < 24);
    if (wall || gap || spike || enemy) { key("Space", true); mem.rising = true; mem.why = wall ? "wall" : gap ? "gap" : spike ? "spike" : "walker"; }
  } else if (mem.rising && p.vy >= 0 && !p.onGround) { key("Space", false); mem.rising = false; }
  else if (mem.rising && p.onGround && p.vy === 0 && (mem.wait = (mem.wait || 0) + 1) > 3) { key("Space", false); mem.rising = false; mem.wait = 0; }
}
