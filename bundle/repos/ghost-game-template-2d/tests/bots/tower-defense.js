// A simple playtest bot for tower-defense/: turn on 3x speed, then whenever it can pay, build on the grass tile that
// covers the most road (or upgrade the tower that covers the most), walking the cursor there with the arrow keys
// and pressing Space, as a keyboard player would.
export default function bot(game, key, mem) {
  if (!mem.fast) { key.tap("KeyF"); mem.fast = true; return; }
  const T = game.tower, map = game.map, path = game.path;
  const cover = (c, r, range) => path.filter((p) => Math.hypot(p.c - c, p.r - r) <= range).length;
  if (!mem.goal) {
    const towerAt = (c, r) => game.towers.find((t) => t.c === c && t.r === r);
    let best = null;
    if (game.gold >= T.cost) {
      map.forEach((row, r) => [...row].forEach((ch, c) => {
        if (ch !== "." || towerAt(c, r)) return;
        const n = cover(c, r, T.range[0]);
        if (!best || n > best.n) best = { c, r, n };
      }));
    }
    const up = game.towers.filter((t) => t.level < T.maxLevel).map((t) => ({ ...t, n: cover(t.c, t.r, T.range[1]) })).sort((a, b) => b.n - a.n)[0];
    // Upgrade instead when the best free spot covers much less than the best tower to upgrade.
    if (up && game.gold >= T.upgrade && (!best || best.n < up.n * 0.6)) best = up;
    if (best) mem.goal = { c: best.c, r: best.r };
  }
  if (!mem.goal) return;
  const p = game.player;
  if (p.x < mem.goal.c) key.tap("ArrowRight");
  else if (p.x > mem.goal.c) key.tap("ArrowLeft");
  else if (p.y < mem.goal.r) key.tap("ArrowDown");
  else if (p.y > mem.goal.r) key.tap("ArrowUp");
  else { key.tap("Space"); mem.goal = null; }
}
