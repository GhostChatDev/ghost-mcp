// Checks a PLAN.md: all parts there, few screens, few questions, every step usable. Plain Node 22, no packages.
//   node plan.mjs demo OUT_FOLDER     takes the example out of SKILL.md, checks it, then breaks it in five ways
//   node plan.mjs check PLAN.md       checks yours; exit 1 when something must be mended
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const PARTS = ["For whom", "The one job", "Today", "Screens", "Left out", "Data", "Risks", "Steps", "Questions"];

export function check(text) {
  const mend = [], look = [], part = {};
  for (const piece of ("\n" + text.replace(/\r/g, "")).split(/\n## /).slice(1)) {
    const [head, ...rest] = piece.split("\n");
    part[head.trim().toLowerCase()] = rest.join("\n").trim();
  }
  const get = (n) => part[n.toLowerCase()] ?? "";
  for (const n of PARTS) if (!get(n)) mend.push(`the part "## ${n}" is missing or empty`);
  const rows = (n) => get(n).split("\n").filter((l) => /^\s*\|/.test(l)).slice(2).map((l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
  const numbered = (n) => ("\n" + get(n)).split(/\n(?=\d+[.)] )/).map((x) => x.trim()).filter((x) => /^\d+[.)] /.test(x));

  const job = get("The one job");
  if (job.split(/[.!?](\s|$)/).filter((x) => x?.trim()).length > 1) mend.push("the one job is more than one sentence");
  if (/\band\b/i.test(job)) look.push('the one job says "and", are there two jobs?');

  const screens = rows("Screens"), data = rows("Data"), risks = rows("Risks"), steps = numbered("Steps"), questions = numbered("Questions");
  if (get("Screens") && !screens.length) mend.push("Screens is not a table");
  if (screens.length > 3) mend.push(`${screens.length} screens, the first version has 3 at most`);
  const things = data.map((r) => r[0]), shown = screens.map((r) => (r[2] ?? "").toLowerCase());
  for (const [name, , uses] of screens) {
    if (!uses) { mend.push(`screen "${name}": which data does it show? Write "none" if none`); continue; }
    for (const u of uses.split(",").map((x) => x.trim())) if (!/^none$/i.test(u) && !things.some((t) => t.toLowerCase() === u.toLowerCase())) mend.push(`screen "${name}" shows "${u}", which is not in Data`);
  }
  for (const [name, fields, who] of data) {
    if (!shown.some((s) => s.split(",").some((x) => x.trim() === name.toLowerCase()))) mend.push(`data "${name}" is on no screen, why keep it?`);
    if (!who) mend.push(`data "${name}": who may see it?`);
    if (/\b(name|phone|email|address|birthday|health|place)\b/i.test(fields ?? "") && !/delet/i.test(who ?? "")) look.push(`data "${name}" is private, when is it deleted?`);
  }
  const out = get("Left out").split("\n").filter((l) => /^\s*[-*] /.test(l));
  if (out.length < 3) mend.push(`only ${out.length} wishes are left out, name at least 3`);
  for (const l of out) if (!/:\s*\S/.test(l)) mend.push(`left out "${l.replace(/^\s*[-*] /, "")}": write after a colon when it comes`);
  if (risks.length < 2) mend.push("name at least 2 risks");
  for (const [name, how, step] of risks) if (!how || !(Number(step) >= 1 && Number(step) <= steps.length)) mend.push(`risk "${name}": how is it found out, and in which step?`);
  if (risks.length && !(Number(risks[0][2]) <= 3)) mend.push("the first risk is met after step 3, move it to the front");
  if (steps.length < 4 || steps.length > 7) mend.push(`${steps.length} steps, 4 to 7 are good`);
  steps.forEach((s, i) => { for (const w of ["After this:", "Check:"]) if (!new RegExp(`${w}\\s*\\S`).test(s)) mend.push(`step ${i + 1} has no "${w}"`); });
  if (questions.length > 3) mend.push(`${questions.length} questions, ask 3 at most`);
  questions.forEach((q, i) => { if (!/if no answer:\s*\S/i.test(q)) mend.push(`question ${i + 1} has no "If no answer:"`); });
  return { mend, look, line: `${screens.length} screens, ${out.length} left out, ${data.length} kinds of data, ${steps.length} steps, ${questions.length} questions` };
}

function demo(out) {
  if (existsSync(join(out, "PLAN.md"))) { console.log(`${join(out, "PLAN.md")} is there already, give an empty folder. Nothing was written`); return 2; }
  mkdirSync(out, { recursive: true });
  const skill = readFileSync(new URL("../SKILL.md", import.meta.url), "utf8");
  const plan = skill.match(/```markdown\n([\s\S]*?)```/)[1], wrong = [];
  writeFileSync(join(out, "PLAN.md"), plan);
  const good = check(plan);
  if (good.mend.length || good.look.length) wrong.push(`the example: ${[...good.mend, ...good.look].join("; ")}`);
  const broken = [
    ["a fourth screen", "\n\n## Left out", "\n| Chat | talks to the shop | none |\n\n## Left out", "4 screens"],
    ["a step without a use", "   After this: the paper book can go.\n", "", 'step 3 has no "After this:"'],
    ["data for no screen", "\n\n## Risks", "\n| Birthday | day | only the shop, deleted never |\n\n## Risks", '"Birthday" is on no screen'],
    ["a question without an answer", " If no answer: Sunday.", "", 'question 2 has no "If no answer:"'],
    ["no risks", /## Risks[\s\S]*?(?=## Steps)/, "", 'the part "## Risks" is missing'],
  ];
  for (const [name, from, to, words] of broken) {
    const text = plan.replace(from, to);
    const r = check(text);
    if (text === plan || !r.mend.some((m) => m.includes(words))) wrong.push(`not found: ${name}: ${r.mend.join("; ")}`);
    writeFileSync(join(out, `broken-${name.replace(/ /g, "-")}.md`), text);
  }
  console.log(wrong.length ? `WRONG\n${wrong.join("\n")}` : `OK: ${join(out, "PLAN.md")} (${good.line}), and ${broken.length} of ${broken.length} broken plans were found`);
  return wrong.length ? 1 : 0;
}

const [a, b] = process.argv.slice(2);
if (a === "demo" && b) process.exit(demo(b));
if (a !== "check" || !b) { console.log("node plan.mjs demo OUT_FOLDER | node plan.mjs check PLAN.md"); process.exit(2); }
if (!statSync(b, { throwIfNoEntry: false })?.isFile()) { console.log(`There is no file ${b}`); process.exit(2); }
const r = check(readFileSync(b, "utf8"));
for (const m of r.mend) console.log(`MEND ${m}`);
for (const l of r.look) console.log(`LOOK ${l}`);
console.log(`${r.mend.length ? "Not yet" : "OK"}: ${r.line}`);
process.exit(r.mend.length ? 1 : 0);
