// The right skill, by name. The floors are what was measured when this was written: a change may not go below them.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { gameExam, hubExam, score } from "../scripts/exam.mjs";
import { HUB } from "./helpers.mjs";

const floor = (name, rows, least) => test(`${name}: the right skill is named for at least ${least}%`, () => {
  const r = score(rows);
  assert.ok((100 * r.named) / r.n >= least, `${r.named}/${r.n}`);
});
const { dev, held } = hubExam();
floor("tuning requests", dev, 95);
floor("second tuning requests", held, 95);
floor("requests written by someone who never saw the phrasings", JSON.parse(fs.readFileSync(path.join(HUB, "match/blind.json"), "utf8")), 73);
floor("game requests", gameExam(), 86);
