// Every check of this repository in one go: node check-all.mjs. Exit code 1 when one fails.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const run = (what, cmd, args) => {
  const r = spawnSync(cmd, args, { encoding: "utf8" });
  const ok = r.status === 0;
  console.log(`${ok ? "ok  " : "FAIL"} ${what}`);
  if (!ok) console.log((r.stdout + r.stderr).trim().split("\n").slice(-8).join("\n"));
  return ok;
};
const results = [run("skills, links and lists", "python3", ["check.py"]), run("tests", process.execPath, ["--test", ...readdirSync("lib").filter((f) => f.endsWith(".test.mjs")).map((f) => join("lib", f))])];
for (const pack of readdirSync("skills").filter((d) => !d.includes("."))) {
  for (const skill of readdirSync(join("skills", pack)).filter((d) => !d.includes("."))) {
    for (const script of readdirSync(join("skills", pack, skill, "scripts")).filter((f) => f.endsWith(".mjs"))) {
      const file = join("skills", pack, skill, "scripts", script);
      if (script === "levels.mjs") {
        const out = mkdtempSync(join(tmpdir(), "levels-"));
        results.push(run(`${skill}: demo, then measure`, process.execPath, [file, "demo", out]) && run(`${skill}: measure`, process.execPath, [file, "measure", out]));
        rmSync(out, { recursive: true, force: true });
      } else results.push(run(`${skill}: check`, process.execPath, [file, "check"]));
    }
  }
}
const failed = results.filter((x) => !x).length;
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
