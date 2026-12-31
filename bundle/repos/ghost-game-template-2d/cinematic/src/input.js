// Keys for the genre starters, read by the rules (not by the engine), so keys work the same in every engine and a
// test bot can play with real key events. held: keys down now; take(code): true once per press (edge), used for
// jumps and builds so a held key does not repeat.
export function createInput() {
  const held = new Set();
  const pressed = new Set();
  addEventListener("keydown", (e) => {
    if (!e.repeat) pressed.add(e.code);
    held.add(e.code);
  });
  addEventListener("keyup", (e) => held.delete(e.code));
  addEventListener("blur", () => held.clear());
  return {
    held,
    any: (...codes) => codes.some((c) => held.has(c)),
    take(...codes) { let hit = false; for (const c of codes) if (pressed.delete(c)) hit = true; return hit; },
    reset() { pressed.clear(); },
  };
}
