// The small example to copy: a frog with a leaf hat and a paddle. Own units: 640 wide, 760 high, feet at y 720.
// Light comes from the upper right. Forms are drawn from back to front, each one a closed line of points; 'c' makes a sharp corner.
window.size = [640, 760]; window.backdrop = '#c9d3c4';
const SKIN = { base: '#6fae4c', dark: '#2c5a4e', light: '#c8e676' }, BELLY = { base: '#efe3b4', dark: '#a88f7e', light: '#fffbe0' },
  CAPE = { base: '#b5452f', dark: '#5a1a3a', light: '#f08a4e' }, LEAF = { base: '#3f8f5b', dark: '#163f4a', light: '#a6dd7a' }, WOOD = { base: '#a06a3c', dark: '#4e2a38', light: '#e6b271' };
// an arm: round at both ends, w0 wide at the shoulder and w1 at the hand
const arm = (pts, w0, w1) => ribbon(pts, t => (w0 + (w1 - w0) * t) * Math.sqrt(Math.min(1, .15 + t / .1, .15 + (1 - t) / .1)), 20);
window.draw = ctx => {
  seed(4); // the same strokes each time
  // behind: the cape, blown back
  paint(ctx, shape([[250, 330, 'c'], [190, 430], [120, 560], [60, 640, 'c'], [150, 620], [190, 664, 'c'], [250, 610], [330, 650, 'c'], [360, 480], [350, 330, 'c']]), { ...CAPE, dir: 1.9, len: 44, wid: 7, sh: [22, -18], ink: 5,
    more: c => { fold(c, [[262, 380], [210, 500], [150, 606]], 9, CAPE.dark); fold(c, [[300, 390], [276, 520], [240, 604]], 8, CAPE.dark) } });
  // far leg, near leg: a fat thigh, a thin shin, a long foot
  for (const [x, f] of [[392, 1], [250, -1]]) {
    paint(ctx, shape([[x - 20, 610, 'c'], [x + 22, 612, 'c'], [x + 28, 664], [x + 66, 682], [x + 98, 696], [x + 104, 712], [x + 78, 718, 'c'], [x + 82, 724], [x + 52, 730], [x + 34, 720, 'c'], [x + 24, 728], [x - 8, 728], [x - 34, 718], [x - 26, 670]]), { ...SKIN, dir: .3, sh: [10, -10], ink: 4.4,
      more: c => { fold(c, [[x + 78, 718], [x + 54, 704], [x + 34, 694]], 4, SKIN.dark); fold(c, [[x + 34, 720], [x + 20, 706], [x + 8, 694]], 4, SKIN.dark) } });
    paint(ctx, shape([[x - 60, 560], [x - 10, 520], [x + 50, 548], [x + 56, 610], [x, 650], [x - 56, 622]]), { ...SKIN, dir: f > 0 ? 1.2 : 1.9, sh: [18, -14], ink: 4.8, more: c => fold(c, [[x - 30, 632], [x + 14, 640], [x + 46, 612]], 6, SKIN.dark) });
  }
  // trunk and belly
  paint(ctx, shape([[230, 360], [320, 316], [420, 356], [446, 470], [410, 588], [320, 614], [232, 584], [204, 470]]), { ...SKIN, dir: 1.5, len: 38, wid: 7, sh: [30, -14], ink: 5 });
  paint(ctx, shape([[280, 392], [350, 376], [410, 420], [414, 510], [372, 582], [310, 586], [268, 520]]), { ...BELLY, dir: 1.6, sh: [16, -10], ink: 0, rim: 0 });
  // the paddle, then the hand that holds it over it
  paint(ctx, ribbon([[520, 150], [506, 400], [494, 610]], () => 9), { ...WOOD, dir: 1.6, sh: [5, -3], ink: 4 });
  paint(ctx, shape([[496, 580, 'c'], [470, 620], [466, 690], [494, 722], [522, 690], [522, 620], [506, 580, 'c']]), { ...WOOD, dir: 1.6, len: 40, sh: [12, -8], ink: 4.6 });
  paint(ctx, arm([[384, 366], [452, 440], [508, 394]], 25, 16), { ...SKIN, dir: .4, sh: [6, -12], ink: 4.6 });
  for (const y of [372, 390, 408]) paint(ctx, ribbon([[488, y], [512, y - 5], [530, y + 2]], () => 9), { ...SKIN, dir: 0, sh: [3, -6], lt: [-2, 3], ink: 3 });
  // the free arm on the hip
  paint(ctx, arm([[264, 366], [212, 416], [172, 478], [206, 518], [252, 530]], 24, 18), { ...SKIN, dir: 1.2, sh: [10, -8], ink: 4.6 });
  for (const y of [518, 533, 547]) paint(ctx, arm([[236, y - 4], [262, y], [280, y + 3]], 8, 7), { ...SKIN, dir: 0, sh: [3, -5], lt: [-2, 3], ink: 3 });
  // scarf of the cape
  paint(ctx, shape([[236, 338, 'c'], [320, 372], [412, 330, 'c'], [418, 372], [330, 412], [240, 384, 'c']]), { ...CAPE, dir: .1, len: 40, sh: [10, -16], ink: 4.6, more: c => fold(c, [[250, 362], [326, 392], [406, 354]], 6, CAPE.dark) });
  // the dark underside of the hat, behind the head
  paint(ctx, shape([[176, 186, 'c'], [250, 150], [330, 140], [410, 150], [470, 180, 'c'], [420, 206], [320, 214], [230, 208]]), { ...LEAF, base: LEAF.dark, light: LEAF.base, sh: 0, rim: 0, lt: 0, ink: 4 });
  // head: wide, larger than life, two eye bumps on top
  for (const x of [246, 398]) paint(ctx, shape([[x - 48, 190], [x, 138], [x + 48, 186], [x + 40, 236], [x - 40, 238]]), { ...SKIN, sh: [14, -10], ink: 5 });
  paint(ctx, shape([[168, 270], [214, 208], [320, 186], [430, 206], [478, 268], [446, 334], [330, 364], [206, 336]]), { ...SKIN, dir: .2, len: 40, wid: 7, sh: [26, -28], ink: 5.4,
    more: c => { ink(c, [[204, 284], [262, 316], [338, 322], [414, 304], [450, 268]], 9, '#1b1030'); ink(c, [[440, 258], [456, 262], [462, 276]], 6, '#1b1030'); // the smile, a corner lifted
      for (const [x, y, r] of [[212, 246, 9], [232, 228, 6], [196, 268, 6]]) { c.fillStyle = 'rgba(44,90,78,.45)'; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill() }
      c.fillStyle = 'rgba(240,120,90,.35)'; c.beginPath(); c.ellipse(424, 292, 20, 11, -.3, 0, 7); c.fill(); for (const x of [338, 362]) { c.fillStyle = '#1b1030'; c.beginPath(); c.ellipse(x, 232, 4, 3, 0, 0, 7); c.fill() } } });
  // eyes last, small and clean: white, iris in two tones, pupil, two lights, a heavy upper lid
  for (const x of [252, 402]) { const e = shape([[x - 32, 190], [x, 158], [x + 32, 188], [x + 24, 214], [x - 24, 216]]);
    ctx.save(); trace(ctx, e); ctx.fillStyle = '#fffdf0'; ctx.fill(); ctx.clip(); const g = ctx.createLinearGradient(0, 162, 0, 214); g.addColorStop(0, '#8a3a12'); g.addColorStop(1, '#ffc23a');
    ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(x + 8, 190, 19, 23, 0, 0, 7); ctx.fill(); ctx.fillStyle = '#160b26'; ctx.beginPath(); ctx.ellipse(x + 9, 190, 9, 14, 0, 0, 7); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x + 16, 180, 6, 0, 7); ctx.arc(x + 2, 202, 3, 0, 7); ctx.fill(); ctx.fillStyle = 'rgba(40,30,80,.28)'; ctx.fillRect(x - 40, 150, 80, 20); ctx.restore();
    outline(ctx, e, 3.4); ink(ctx, [[x - 37, 184], [x, 154], [x + 38, 182]], 11, '#0d0a1c'); }
  // the leaf hat, a little crooked, low enough to touch the eye bumps, with its shadow on them
  ctx.save(); ctx.translate(-14, 40); ctx.rotate(-.05);
  paint(ctx, shape([[176, 146, 'c'], [240, 84], [330, 52], [420, 70], [500, 128, 'c'], [420, 140], [330, 128], [250, 142]]), { ...LEAF, dir: .1, len: 44, wid: 7, sh: [12, -24], ink: 5,
    more: c => { ink(c, [[190, 140], [320, 96], [486, 124]], 7, LEAF.dark, { a: .8 }); for (const [a, b] of [[250, 220], [310, 290], [370, 390], [420, 456]]) fold(c, [[a, 108], [(a + b) / 2, 90], [b, 74]], 4, LEAF.dark) } });
  ctx.restore();
};
