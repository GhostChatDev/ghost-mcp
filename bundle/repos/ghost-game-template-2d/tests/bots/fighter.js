// The playtest bot for fighter/ (Dusk Duel). It plays like a steady player who has learned the rivals: it walks into
// reach, cuts in three-cut combos, and keeps its guard up between its own swings. It cannot react to a quick cut, so
// it blocks those; a heavy blow it sees coming (a long wind-up) it parries, or now and then dodges, and while the
// rival reels it counters with a full combo. A rival who turtles behind a guard gets a heavy blow to break it.
// Keys: arrows walk, J cut, K heavy, L block (held), Shift dodge.
export default function bot(game, key, mem) {
  const release = () => { for (const k of ["ArrowLeft", "ArrowRight", "KeyL", "KeyJ", "KeyK", "ShiftLeft"]) key(k, false); };
  if (game.screen !== "playing" || game.phase !== "fight") { release(); mem.wait = 0; return; }
  const p = game.player, f = game.foe, R = game.rules;
  const dx = f.x - p.x, far = Math.abs(dx), toward = dx > 0 ? "ArrowRight" : "ArrowLeft", away = dx > 0 ? "ArrowLeft" : "ArrowRight";
  const reach = p.w / 2 + R.light[0].reach + f.w / 2;            // how far a cut reaches
  const tap = (k) => { key(k, false); key(k, true); };          // a fresh press (keydown) this step
  for (const k of ["KeyJ", "KeyK", "ShiftLeft"]) key(k, false);  // presses are taps
  key("ArrowLeft", false); key("ArrowRight", false);
  mem.t = (mem.t ?? 0) + 1;
  if (p.state === "ko" || f.state === "ko") { key("KeyL", false); return; }

  // ---- defence: a heavy blow coming (seen after 0.1 s of its 0.34 s wind-up) is parried, or every third one dodged ----
  if (f.state === "attack" && f.move === "heavy" && far < reach + 30) {
    const startup = R.heavy.startup;
    if (f.moveT >= 0.1 && p.state !== "attack") {
      if (f.moveId % 3 === 0 && p.dodgeCool <= 0 && p.state !== "dodge") { key("KeyL", false); key(away, true); tap("ShiftLeft"); return; }
      if (p.state === "dodge") return;
      // A parry: the guard goes up in the last moment before the blow (inside the parry window).
      key("KeyL", f.moveT >= startup - R.parry * 0.5);
      return;
    }
  }
  // A quick cut coming at us: we cannot react in time to parry, so the guard stays up through it.
  if (f.state === "attack" && f.move !== "heavy" && far < reach + 24 && p.state !== "attack") { key("KeyL", true); return; }

  // ---- offence ----
  const open = ["reel", "hurt", "down"].includes(f.state);
  if (p.state === "attack") { key("KeyL", false); if (p.landed && p.chain !== null && p.chain < 2) tap("KeyJ"); return; }
  if (p.state === "reel" || p.state === "hurt" || p.state === "down" || p.state === "dodge") { key("KeyL", false); return; }
  if (far > reach - 2) {                                         // walk into reach (not into a wind-up)
    key("KeyL", false);
    if (!(f.state === "attack" && far < reach + 30)) key(toward, true);
    return;
  }
  mem.cool = Math.max(0, (mem.cool ?? 0) - 1);
  if (open || mem.cool === 0) {
    key("KeyL", false);
    if (f.state === "block" && !open) tap("KeyK");               // break the guard
    else tap("KeyJ");                                             // a combo (pressed again as each cut lands)
    mem.cool = 30 + (mem.t % 4) * 6;                               // then the guard goes up for half a second or so
    return;
  }
  key("KeyL", true);
}
