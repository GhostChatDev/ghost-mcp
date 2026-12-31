// The map, one character per 64 px tile. Edit it as text; the checks (tests/genre.check.mjs) prove the bot can still
// hold every wave, and that doing nothing loses.
//   .  grass: towers go here       #  path (enemies walk it, one tile wide, no branches)
//   S  where enemies come in        E  the gate they must not reach      x  rock (nothing goes here)
export const TILE = 64;
export const MAP = [
  "...............",
  "S#######.......",
  ".......#.......",
  ".x.....#...x...",
  ".......######..",
  "............#..",
  "..x.........##E",
  "...............",
];

// Waves: n is the wave number from 1. Tune here.
export const WAVES = 6;
export const wave = (n) => ({ count: 5 + 2 * n, every: Math.max(0.5, 1 - n * 0.07), hp: 2 + Math.round(n * 1.6), speed: 1.1 + n * 0.08 });
