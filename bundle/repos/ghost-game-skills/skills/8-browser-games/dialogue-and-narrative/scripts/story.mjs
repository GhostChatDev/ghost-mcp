// Talk as data: nodes, choices, conditions, variables that a save can hold, and a check that walks every path.
//   node scripts/story.mjs             tests it with the small story below
//   node scripts/story.mjs tale.json   checks yours: missing nodes, nodes nobody reaches, talks that never end
// A node: { who, say, set?: {key: value}, add?: {coins: 1}, next?: "node", choices?: [{ id, say, to, if?: {key: value}, atLeast?: {coins: 3} }] }. No next and no choices: the end.
const open = (c, vars) => Object.entries(c.if || {}).every(([k, v]) => (vars[k] ?? false) === v) && Object.entries(c.atLeast || {}).every(([k, v]) => (vars[k] || 0) >= v);

export function talk(tale, saved) {
  const vars = { ...tale.vars, ...saved?.vars }; let at = null;
  const enter = (id, fresh = true) => {
    const n = tale.nodes[id]; if (!n) throw new Error(`The talk goes to "${id}", which is not there`);
    at = id;
    if (fresh) { Object.assign(vars, n.set); for (const [k, v] of Object.entries(n.add || {})) vars[k] = (vars[k] || 0) + v; }
    return here();
  };
  const here = () => { const n = tale.nodes[at]; return { id: at, who: n.who || "", say: n.say, choices: (n.choices || []).filter((c) => open(c, vars)).map(({ id, say }) => ({ id, say })), end: !n.next && !n.choices }; };
  const api = {
    here, vars,
    /** next() goes on, next("choice id") picks. null when the talk is over. */
    next(pick) {
      const n = tale.nodes[at]; if (n.choices) { const c = n.choices.find((x) => x.id === pick && open(x, vars)); if (!c) throw new Error(`"${pick}" is not a choice at "${at}"`); return enter(c.to); }
      return n.next ? enter(n.next) : null;
    },
    save: () => ({ at, vars: { ...vars } }), // put it in the game's save as it is
  };
  enter(saved?.at || tale.start, !saved); // coming back does not pay the coins a second time
  return api;
}

/** Every fault in words, [] when it is sound. Follows real play: with the variables each path really has. */
export function check(tale, most = 20000) {
  const bad = [], seen = new Set(), states = new Map(), ends = new Set(), used = new Set(), from = new Map();
  if (!tale.nodes?.[tale.start]) return [`start is "${tale.start}", which is not there`];
  for (const [id, n] of Object.entries(tale.nodes)) {
    if (!n.say) bad.push(`${id}: says nothing`);
    if (n.next && n.choices) bad.push(`${id}: has next and choices, next is never used`);
    if (new Set((n.choices || []).map((c) => c.id)).size !== (n.choices || []).length) bad.push(`${id}: two choices with the same id`);
    for (const to of [n.next, ...(n.choices || []).map((c) => c.to)].filter((x) => x !== undefined)) if (!tale.nodes[to]) bad.push(`${id}: goes to "${to}", which is not there`);
  }
  if (bad.some((b) => b.includes("not there"))) return bad;
  const key = (s) => JSON.stringify([s.at, Object.entries(s.vars).sort()]), todo = [talk(tale).save()]; states.set(key(todo[0]), todo[0]);
  while (todo.length && states.size < most) {
    const s = todo.pop(), n = tale.nodes[s.at], me = key(s); seen.add(s.at);
    const picks = n.choices ? talk(tale, s).here().choices.map((c) => c.id) : [undefined];
    if (n.choices && !picks.length) bad.push(`${s.at}: no choice is open when ${JSON.stringify(s.vars)}: the player is stuck`);
    if (!n.choices && !n.next) { ends.add(me); continue; }
    for (const p of picks) { const t = talk(tale, s); t.next(p); if (p) used.add(`${s.at}/${p}`); const to = t.save(), k = key(to); from.set(k, [...(from.get(k) || []), me]); if (!states.has(k)) { states.set(k, to); todo.push(to); } }
  }
  if (states.size >= most) return [...new Set(bad), `more than ${most} different states: a variable grows for ever (coins in a circle?), the rest was not looked at`];
  for (const id of Object.keys(tale.nodes)) if (!seen.has(id)) bad.push(`${id}: nobody ever gets there`);
  for (const [id, n] of Object.entries(tale.nodes)) for (const c of n.choices || []) if (seen.has(id) && !used.has(`${id}/${c.id}`)) bad.push(`${id}: the choice "${c.id}" is never open`);
  const out = new Set(ends), back = [...ends]; while (back.length) for (const k of from.get(back.pop()) || []) if (!out.has(k)) { out.add(k); back.push(k); }
  const lost = [...states].find(([k]) => !out.has(k)); if (lost) bad.push(`${lost[1].at}: from here no way leads to an end`);
  return [...new Set(bad)];
}

export const EXAMPLE = { start: "gate", vars: { coins: 0, knows: false }, nodes: {
  gate: { who: "Ferrywoman", say: "The river is high tonight. Two coins and I row you.", choices: [{ id: "pay", say: "Here, two coins.", to: "row", atLeast: { coins: 2 } }, { id: "ask", say: "Is there another way?", to: "tip", if: { knows: false } }, { id: "help", say: "Can I earn them?", to: "bail" }] },
  tip: { who: "Ferrywoman", say: "Only for fish. Help me and I pay.", set: { knows: true }, next: "gate" },
  bail: { who: "", say: "You bail out the boat until your arms ache.", set: { coins: 2 }, next: "gate" },
  row: { who: "Ferrywoman", say: "Hold on to your hat.", set: { coins: 0 } } } };

if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("story.mjs")) {
  const file = process.argv[2];
  if (file) { const { readFileSync } = await import("node:fs"); const bad = check(JSON.parse(readFileSync(file, "utf8"))); console.log(bad.join("\n") || "PASS: every node is reached and every talk ends"); process.exit(bad.length ? 1 : 0); }
  const is = (ok, what) => { if (!ok) { console.error(`FAIL: ${what}`); process.exit(1); } };
  is(check(EXAMPLE).length === 0, `the example is sound: ${check(EXAMPLE)}`);
  const t = talk(EXAMPLE); is(!t.here().choices.some((c) => c.id === "pay"), "cannot pay without coins"); t.next("help"); t.next(); is(t.here().choices.some((c) => c.id === "pay"), "can pay now");
  const again = talk(EXAMPLE, JSON.parse(JSON.stringify(t.save()))); is(again.vars.coins === 2 && again.here().id === "gate", "comes back from a save"); is(again.next("pay").end, "and ends");
  const spoil = (f) => { const c = structuredClone(EXAMPLE); f(c); return check(c).join(" "); };
  is(/goes to "rwo"/.test(spoil((c) => { c.nodes.gate.choices[0].to = "rwo"; })), "a missing node"); is(/nobody ever gets there/.test(spoil((c) => { c.nodes.attic = { say: "Dust." }; })), "a lost node");
  is(/never open/.test(spoil((c) => { c.nodes.bail.set = { coins: 1 }; })), "a choice that never opens"); is(/stuck/.test(spoil((c) => { c.nodes.gate.choices.length = 1; })), "a stuck player"); is(/no way leads to an end/.test(spoil((c) => { c.nodes.row.next = "gate"; })), "a talk without an end");
  is(/grows for ever/.test(spoil((c) => { c.nodes.bail.set = {}; c.nodes.bail.add = { coins: 1 }; })), "coins without end");
  console.log("PASS: talks, saves, conditions, and six planted faults are found");
}
