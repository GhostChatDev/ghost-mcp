// What a person wishes, to the skills that answer it. The words are in skills/WISHES.md; this only matches them.
import fs from "node:fs";
import path from "node:path";

// three.js, C#, Ren'Py, boardgame.io, LÖVE: names are one word however they are written
const joinedNames = (text) => String(text).toLowerCase().replaceAll("ö", "o").replace(/\bc#|\bc sharp\b/g, "csharp").replace(/\bc\+\+/g, "cpp").replace(/\bren'?py\b/g, "renpy")
  .replace(/\b(three|phaser|pixi|tone|anime|howler|little|node)[ .]?js\b/g, "$1js").replace(/\bboardgame[ .]io\b/g, "boardgameio").replace(/\blove ?2d\b/g, "love2d");
const plain = (text) => joinedNames(text).match(/[a-z0-9]+/g) || [];
// jumping, jumps and jump are one word; so are lagging and lag, enemies and enemy, saving and save
const stem = (word) => {
  const cut = word.replace(/ies$/, "y").replace(/([bdgmnprt])\1(ing|ed)$/, "$1").replace(/(ing|ed|es|s)$/, "");
  return (cut.length < 3 ? word : cut).replace(/(?<=..)e$/, "");
};
const words = (text) => plain(text).map(stem);

// one letter wrong, missing, extra or two swapped; long words may have two
function slips(a, b) {
  const d = [...Array(a.length + 1)].map((_, i) => [i, ...Array(b.length).fill(0)]);
  d[0] = [...Array(b.length + 1).keys()];
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
  }
  return d[a.length][b.length];
}

// The engines and libraries a person can name -> what the names of their skills begin with
const ENGINES = { godot: /^godot-/, gdscript: /^godot-/, unity: /^unity-/, unreal: /^unreal-/, ue5: /^unreal-/, roblox: /^roblox-/, luau: /^roblox-/, phaser: /^phaser/, phaserjs: /^phaser/, threejs: /^threejs|^world-taste|^ink-lines/,
  pixi: /^pixijs/, pixijs: /^pixijs/, love2d: /^love2d/, defold: /^defold/, pygame: /^pygame/, bevy: /^bevy/, ebitengine: /^ebitengine/, ebiten: /^ebitengine/, blender: /^blender/, colyseus: /colyseus/,
  boardgameio: /boardgameio/, stripe: /stripe/, supabase: /supabase/, remotion: /remotion/, tonejs: /^tonejs/, animejs: /^animejs/, zzfx: /^zzfx/, littlejs: /^littlejs/, tsparticles: /^tsparticles/, renpy: /^visual-novel/ };
const OWN = /^(unity-(?!and)|unreal-|roblox-|phaser|threejs|pixijs|love2d|defold|pygame|bevy|ebitengine|littlejs|godot-)/; // skills for one engine only

const GAME_WORDS = new Set(["game", "gam", "player", "enemy", "boss", "sprite", "godot", "level", "hero"]);
const TABLE = 18, SAME = 8, NEED = 0.5; // NEED: a second skill is named when it fits at least this much as well as the first
// data: the wishes table; asksText: how people ask for each skill (one line each)
export function recommender(root, skills, data, asksText, areas = new Map()) {
  const list = (title) => new Set(words(data.match(new RegExp(`${title}[^:\n]*:([^.]*)`))?.[1] || ""));
  const empty = list("Words that say nothing by themselves");
  const weak = list("Words that only say who or where");
  const table = data.split("\n")
    .filter((l) => l.startsWith("| ") && !l.startsWith("| A person says"))
    .map((l) => l.split("|").slice(1, 4).map((c) => c.trim()));
  const rows = table.map(([say, read, why]) => ({ read, why, groups: say.split(",").map(words) }));
  const pages = [...skills].map(([name, dir]) => [name, fs.readFileSync(path.join(dir, "SKILL.md"), "utf8")]);
  // the whole description, also when it runs over several lines
  const described = (page) => page.match(/^description:\s*([^\n]*(?:\n[ \t]+[^\n]*)*)/m)?.[1] || "";
  const about = pages.map(([name, page]) => [name, new Set(words(`${name} ${described(page)}`))]);
  // skills by name, run together: "rogue like" is roguelike, "card game" is card-game
  const names = new Map(pages.map(([n]) => [stem(n.replaceAll("-", "")), n]));
  // skills named with one word, like puzzle or platformer: saying the word asks for the skill
  const kinds = new Map(pages.filter(([n]) => !n.includes("-")).map(([n]) => [stem(n), n]));
  const cues = new Set([...rows.flatMap((r) => r.groups.flat()), ...kinds.keys()]);
  const little = new Set(words("cant cannot anything everything old new up down the and are but for from has him his her its not off our out she too was who why you all any can did get got how one per put use way every when while because without over under again after before been being i"));
  const says = (w) => !empty.has(w) && !little.has(w) && (w.length > 2 || /^(2d|3d|ui|ai|go|cv)$/.test(w)); // does the word tell anything
  const asks_ = new Map(asksText.split("\n").map((l) => l.match(/^- `([a-z0-9-]+)`: (.*)$/)).filter(Boolean).map((m) => [m[1], m[2]]));
  const asks = new Map([...asks_].map(([n, a]) => [n, a.split(" / ").map(words)]));
  // how each of those is written, to say what a misspelled word was read as
  const spelled = [...plain([...asks_.values()].join(" ")), ...table.flatMap(([say]) => plain(say)).reverse(), ...kinds.values()]; // the last wins
  const written = new Map(spelled.map((w) => [stem(w), w]));
  const where = (name) => `get_skill ${name}`;
  // the first words of a description, as the reason
  const short = new Map(pages.map(([n, page]) => [n, described(page).replace(/^\s*[>|][+-]?\s*/, "").replace(/^["']/, "").replace(/\s+/g, " ").split(/(?<=[a-z0-9)])[.:;] /)[0].slice(0, 90).replace(/ \S*$/, (m) => (m.length > 1 ? m : ""))]));
  const known = new Set([...cues, ...about.flatMap(([, set]) => [...set]), ...[...asks.values()].flat(2)]);
  // every word of every skill page is a real word, and a real word is never changed
  const real = new Set([...known, ...empty, ...pages.flatMap(([, page]) => words(page))]);
  const inRows = (word) => rows.filter((r) => r.groups.some((g) => g.includes(word))).length;

  // a word nobody here has written is taken as the nearest word of the table, when one is near
  const often = new Map(); for (const w of [...asks.values()].flat(2)) often.set(w, (often.get(w) || 0) + 1);
  const said_ = [...often.keys()].filter((w) => often.get(w) > 1).sort((a, b) => often.get(b) - often.get(a)); // the usual ones first
  const meant = (word) => {
    if (real.has(word)) return word;
    // jmp, lvl: three letters are only forgiven when just the vowels are left out
    if (word.length === 3) return /[aeiouy]/.test(word) ? word : [...cues].find((c) => c.length < 6 && c.replace(/[aeiou]/g, "") === word) || word;
    if (word.length < 4) return word;
    const allowed = word.length > 7 ? 2 : 1;
    const near = [...cues].filter((c) => c[0] === word[0] && c.length > 2).map((c) => [slips(word, c), c]).filter(([n]) => n <= allowed);
    if (near.length || word.length < 5) return near.sort((a, b) => a[0] - b[0])[0]?.[1] || word;
    return said_.find((c) => c[0] === word[0] && c.length > 3 && slips(word, c) === 1) || word;
  };

  // ---- how near a wish is to each skill: how people ask for it, its name and its description; a word few skills have counts more
  const inBody = (page) => words([...page.matchAll(/^#{1,4} (.*)$/gm)].map((m) => m[1]).join(" ")); // the titles in its page
  const texts = pages.map(([name, page]) => ({ name, parts: [[words(name.replaceAll("-", " ")), 3], [words(described(page)), 1], [(asks.get(name) || []).flat(), 1.6], [inBody(page), 0.4]], asked: (asks.get(name) || []).map((a) => new Set(a)) }));
  for (const x of texts) {
    x.count = new Map();
    for (const [list, much] of x.parts) for (const w of list) if (says(w)) x.count.set(w, (x.count.get(w) || 0) + much);
    x.long = [...x.count.values()].reduce((a, b) => a + b, 0);
  }
  const usual = texts.reduce((n, x) => n + x.long, 0) / texts.length;
  const holders = new Map();
  for (const x of texts) for (const w of x.count.keys()) holders.set(w, (holders.get(w) || 0) + 1);
  const rare = (w) => Math.log(1 + (texts.length - (holders.get(w) || 0) + 0.5) / ((holders.get(w) || 0) + 0.5));
  function nearest(want, aside, bonus, here) {
    const all = [...want].filter((w) => says(w) && holders.has(w));
    const aboutGame = [...want].some((w) => GAME_WORDS.has(w));
    const worth = (w) => rare(w) * (weak.has(w) ? 0.35 : 1) * (aside.has(w) ? 0.6 : 1);
    const whole = all.reduce((n, w) => n + worth(w), 0) || 1;
    // words no skill knows (cake, landlord) speak against every skill; how much of the wish does the skill cover, 0 to 1
    const strange = [...want].filter((w) => says(w) && !weak.has(w) && !holders.has(w) && !cues.has(w)).length * 4;
    const spoken = [...want].map((w) => ENGINES[w]).filter(Boolean); const engines = spoken.length ? spoken : [ENGINES[here]].filter(Boolean);
    return texts.map((x) => {
      let score = 0; const hit = all.filter((w) => x.count.has(w));
      for (const w of hit) { const n = x.count.get(w); score += worth(w) * (n * 2.2) / (n + 1.2 * (0.4 + 0.6 * x.long / usual)); }
      // one whole sentence that says nearly the same is better than words from everywhere
      const same = Math.max(0, ...x.asked.map((a) => all.filter((w) => a.has(w)).reduce((n, w) => n + worth(w), 0) / Math.sqrt(whole * ([...a].filter(says).reduce((n, w) => n + worth(w), 0) || 1))));
      score += SAME * same * same + (bonus.get(x.name) || 0);
      const own = OWN.test(x.name);
      if (engines.length) score *= engines.some((e) => e.test(x.name)) ? (spoken.length ? 1.7 : 1.4) : own ? 0.12 : spoken.length ? 0.75 : 1;
      else if (own) score *= x.name.startsWith("godot-") ? 0.95 : 0.6;
      // someone who speaks of a game means a game skill before an app or media one
      if (aboutGame && ["app", "media"].includes(areas.get(x.name))) score *= 0.7;
      return { name: x.name, score, hit, cover: hit.reduce((n, w) => n + worth(w), 0) / (whole + strange), same };
    }).filter((x) => x.score > 0).sort((a, b) => b.score - a.score);
  }

  // here: the engine of the game folder, when it is known; an engine that the person names goes first
  return (task, here = "") => {
    const said = plain(task);
    const want = new Map(); // the word as matched -> as the person wrote it
    const guessed = new Set();
    const aside = new Set(); // said after "when": it tells when the trouble comes, more than what it is
    let after = false;
    for (const was of said) {
      const word = meant(stem(was));
      if (after && !want.has(word)) aside.add(word);
      after ||= was === "when" || was === "while";
      if (word !== stem(was)) guessed.add(word);
      want.set(word, was);
    }
    if (![...want.keys()].some((w) => says(w) && !aside.has(w))) aside.clear(); // "when you die start again": it says nothing else
    const shown = (w) => (guessed.has(w) ? `${want.get(w)} read as ${written.get(w) || w}` : want.get(w));
    // not sure when every word that tells something was guessed
    const sure = (hit) => {
      const telling = [...hit].filter((w) => w.length > 2 && !weak.has(w) && !empty.has(w));
      return telling.length && telling.every((w) => guessed.has(w)) ? "not sure, " : "";
    };
    const weight = (w) => ((weak.has(w) ? 0.4 : 1) * (aside.has(w) ? 0.5 : 1)) / inRows(w);
    const found = rows.map((row) => {
      const hit = new Set(row.groups.filter((g) => g.every((w) => want.has(w))).flat());
      return { ...row, hit, score: [...hit].reduce((n, w) => n + weight(w), 0) };
    }).filter((r) => r.score > 0).sort((a, b) => b.score - a.score).slice(0, 3);
    const bonus = new Map(); // what the table and the names add
    const told = [...want.keys()].filter((w) => says(w) && !weak.has(w) && !aside.has(w) && known.has(w)); // a row that explains the whole wish counts most: its answer was chosen by hand
    for (const r of found) {
      const exact = r.groups.some((g) => g.length > 1 && g.every((w) => want.has(w)) && g.some((w) => says(w) && !weak.has(w)));
      const much = Math.max(exact ? 0.8 : 0, told.filter((w) => r.hit.has(w)).length / (told.length || 1));
      r.read.split(", ").forEach((n, i) => bonus.set(n, Math.max(bonus.get(n) || 0, (4 + TABLE * much * much) * Math.min(Math.max(r.score, 0.5), 1) * (i ? 0.45 : 1))));
    }

    const named = new Set(); // skills the person called by name
    const joined = new Set(); // words read as part of a name
    for (const w of want.keys()) if (kinds.has(w)) named.add(kinds.get(w));
    for (const size of [2, 3]) {
      for (let i = 0; i + size <= said.length; i++) {
        const run = said.slice(i, i + size);
        const skill = names.get(stem(run.join("")));
        if (skill) { named.add(skill); for (const w of run) joined.add(w); }
      }
    }
    for (const n of named) bonus.set(n, (bonus.get(n) || 0) + 9);
    const lost = [...want].filter(([w, was]) => was.length > 3 && !known.has(w) && !empty.has(w) && !joined.has(was)).map(([, was]) => was);

    const near = nearest([...want.keys()], aside, bonus, here);
    // Measured with 650 game wishes and 20 of another kind: below this it is a guess, and one guess is enough
    const guess = !named.size && near.length > 0 && (near[0].score < 10 || near[0].cover < 0.15);
    const lines = near.filter((x, i) => i < (guess ? 1 : 3) && x.score > 2 && x.score > near[0].score * NEED).map((x) => {
      const row = found.find((r) => r.read.split(", ").includes(x.name));
      const hit = row ? row.hit : new Set(x.hit.length ? x.hit : want.keys());
      const why = row ? row.why : named.has(x.name) ? "you named it" : short.get(x.name);
      return `${x.name}: ${guess || x.score < 5 ? "not sure, " : sure(hit)}${why} (your words: ${[...hit].map(shown).join(", ")})`;
    });
    if (!lines.length) return "I found nothing for that. Say what you want to happen in other words, or look through list_skills.";
    return [...lines, guess ? `Nothing here fits well. Look at ${where(lines[0].split(":")[0])} and say more in other words. If it is not, use no skill.` : `Read now: ${where(lines[0].split(":")[0])}${lines.length > 1 ? "\nOpen another only when the first does not cover the step you are at." : ""}`, ...(lost.length ? [`Not understood: ${lost.join(", ")}`] : [])].join("\n");
  };
}
