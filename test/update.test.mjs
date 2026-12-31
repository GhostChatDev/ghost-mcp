import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { secrets } from "../scripts/update.mjs";
import { HUB, temp } from "./helpers.mjs";

test("a key in a source stops the sync; the bundle holds none", () => {
  const dir = temp();
  fs.mkdirSync(path.join(dir, "a"));
  fs.writeFileSync(path.join(dir, "a/x.md"), "key: sk_live_" + "a1".repeat(12));
  fs.writeFileSync(path.join(dir, "a/y.md"), "use a key like sk_live_... here");
  assert.deepEqual(secrets(dir), [path.join("a", "x.md")]);
  assert.deepEqual(secrets(path.join(HUB, "bundle")), []);
});
