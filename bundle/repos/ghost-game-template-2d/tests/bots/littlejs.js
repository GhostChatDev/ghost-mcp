// A simple playtest bot for littlejs/ (Meteor Dodge): for each place the ship could head (left, right, up, down or
// stay), play the next 1.5 s forward against the meteors' straight falls and take the move that is hit last (or
// never), preferring to stay near the middle. Steers with the arrow keys.
export default function bot(game, key) {
  const s = game.player, w = game.arena.w, SPEED = 7, R = 0.35 * 0.8;
  const moves = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]];
  let best = null;
  for (const [dx, dy] of moves) {
    const len = Math.hypot(dx, dy) || 1;
    let x = s.x, y = s.y, hitAt = Infinity;
    for (let t = 0.05; t <= 1.5 && hitAt === Infinity; t += 0.05) {
      x = Math.min(w - 0.35, Math.max(0.35, x + (dx / len) * SPEED * 0.05));
      y = Math.min(game.arena.h * 0.45, Math.max(0.35, y + (dy / len) * SPEED * 0.05));
      for (const m of game.meteorList) if (Math.hypot(m.x - x, m.y - m.v * t - y) < m.r + R + 0.15) { hitAt = t; break; }
    }
    const score = hitAt * 10 - Math.abs(x - w / 2) * 0.05 - (dx || dy ? 0.02 : 0);
    if (!best || score > best.score) best = { dx, dy, score };
  }
  key("ArrowRight", best.dx > 0); key("ArrowLeft", best.dx < 0);
  key("ArrowUp", best.dy > 0); key("ArrowDown", best.dy < 0);
}
