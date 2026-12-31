// Long work (checks, Blender) runs as a child process. A tool waits a while, then hands back a job number.
import { spawn } from "node:child_process";

const jobs = new Map();
let next = 1;
export const WAIT = () => Number(process.env.GHOST_WAIT_MS ?? 45000);

export function run(cmd, args, { cwd, env, timeout = 600000 } = {}) {
  return new Promise((resolve) => {
    let out = "";
    const child = spawn(cmd, args, { cwd, env: { ...process.env, ...env }, stdio: ["ignore", "pipe", "pipe"], detached: process.platform !== "win32" });
    const keep = (d) => { out = (out + d).slice(-60000); };
    child.stdout.on("data", keep);
    child.stderr.on("data", keep);
    const stop = () => { try { process.platform === "win32" ? child.kill("SIGKILL") : process.kill(-child.pid, "SIGKILL"); } catch {} };
    const timer = setTimeout(() => { keep(`\nStopped after ${timeout / 1000} seconds.`); stop(); }, timeout);
    child.on("error", (e) => { clearTimeout(timer); resolve({ code: 127, out: e.message }); });
    child.on("close", (code) => { clearTimeout(timer); resolve({ code: code ?? 1, out }); });
  });
}

// work: () => Promise<string>. Errors become a failed job.
export async function job(what, work, wait = WAIT()) {
  const id = String(next++);
  const entry = { what, started: Date.now(), done: false, failed: false, text: "" };
  jobs.set(id, entry);
  entry.promise = work().then((text) => { entry.text = text; }, (e) => { entry.failed = true; entry.text = e.message; }).finally(() => { entry.done = true; });
  let timer;
  await Promise.race([entry.promise, new Promise((r) => { if (Number.isFinite(wait)) timer = setTimeout(r, wait); })]);
  clearTimeout(timer);
  if (!entry.done) return `Still running: ${what}. Ask job_status with id "${id}" in a minute.`;
  jobs.delete(id);
  if (entry.failed) throw new Error(entry.text);
  return entry.text;
}

export async function status(id) {
  const entry = jobs.get(String(id));
  if (!entry) throw new Error(`No job ${id}. A job is forgotten once its result was given, and when the server restarts.`);
  if (!entry.done) return `Still running: ${entry.what}, ${Math.round((Date.now() - entry.started) / 1000)} s so far.`;
  jobs.delete(String(id));
  if (entry.failed) throw new Error(entry.text);
  return entry.text;
}
