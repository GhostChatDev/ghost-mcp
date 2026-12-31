// Phaser as the host of Dusk Duel (after the action starters' src/host.js): it scales the view to the screen, reads
// fingers on the game, runs the rules at a fixed 1/60 s while playing, and shows the canvas that src/draw.js paints.
// Phaser only shows and scales; the rules (src/fight.js and src/main.js) never touch it.
import * as Phaser from "phaser";
import { VIEW } from "./fight.js";

const STEP = 1 / 60, SIZE = { w: VIEW.w * 2, h: VIEW.h * 2 };

// getArt(): the current drawing (src/draw.js; it changes with the look); step(dt): the rules; draw(dt): paint its canvas;
// playing(): whether the rules run; playerX(): the player's x on the view (0..1), for touch steering.
export function createHost({ getArt, step, draw, playing, playerX }) {
  let acc = 0, clock = 0, frames = 0, steps = 0, ready = false, shown = null, key = 0, img = null;
  // Touch on the game: the top third jumps; lower down, a finger pulls the player toward it.
  const touch = { dir: 0, jump: false };
  class Play extends Phaser.Scene {
    constructor() { super("play"); }
    create() { this.input.addPointer(2); }
    update() {
      // Real time from the clock, not Phaser's delta: Phaser smooths that and holds it at 1/60 s while the window is out
      // of focus or the frame rate is under 5 fps, which would play the rules in slow motion on a slow machine.
      const now = performance.now(), dt = clock ? Math.min((now - clock) / 1000, 0.25) : 0;
      clock = now;
      const art = getArt();
      if (art !== shown) {                                    // a new look: show its canvas instead
        const name = `view-${++key}`, tex = this.textures.addCanvas(name, art.canvas);
        tex.setFilter(art.look === "pixel" ? Phaser.Textures.FilterMode.NEAREST : Phaser.Textures.FilterMode.LINEAR);
        if (img) img.setTexture(name); else img = this.add.image(0, 0, name).setOrigin(0, 0);
        img.setDisplaySize(SIZE.w, SIZE.h);
        if (key > 1) this.textures.remove(`view-${key - 1}`);
        shown = art;
      }
      touch.dir = 0; touch.jump = false;
      if (playing()) for (const p of this.input.manager.pointers) {
        if (!p.isDown || p.pointerType === "mouse") continue;
        if (p.y < SIZE.h / 3) touch.jump = true;
        else { const d = p.x / SIZE.w - playerX(); if (Math.abs(d) > 0.02) touch.dir = Math.sign(d); }
      }
      if (playing()) {
        acc += dt;
        while (acc >= STEP && playing()) { globalThis.ghostBot?.(); step(STEP); steps++; acc -= STEP; } // ghostBot: the test bot, if one is attached
      } else acc = 0;
      draw(dt);
      this.textures.get(`view-${key}`).refresh();
      frames++;
      ready = true;
    }
  }
  new Phaser.Game({
    type: Phaser.AUTO, parent: "game", width: SIZE.w, height: SIZE.h, backgroundColor: "#000000",
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH }, scene: [Play], banner: false,
  });
  // On-screen buttons (<button data-key="Space">) press a key while held, so touch plays through the same keys.
  for (const b of document.querySelectorAll("#touch button[data-key]")) {
    const send = (type) => dispatchEvent(new KeyboardEvent(type, { code: b.dataset.key, key: b.dataset.key }));
    b.addEventListener("pointerdown", (e) => { e.preventDefault(); b.setPointerCapture?.(e.pointerId); send("keydown"); });
    for (const t of ["pointerup", "pointercancel", "lostpointercapture"]) b.addEventListener(t, () => send("keyup"));
  }
  addEventListener("pointerdown", (e) => { if (e.pointerType === "touch") document.body.classList.add("touch"); }, true);
  return { touch, get frames() { return frames; }, get steps() { return steps; }, get ready() { return ready; } };
}
