// Takes jobs from the queue in queue.sql and does them: several at once, again after an error, clean at the end. Node 22, no packages.
//   node scripts/worker.mjs demo OUT     starts a PostgreSQL of its own in OUT, tries the queue hard, writes OUT/result.json, stops it
// In your app (with the package pg):
//   const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
//   const worker = runWorker({ query: async (text, params) => (await pool.query(text, params)).rows, handlers: { "send-email": sendEmail } });
//   process.once("SIGTERM", async () => { await worker.stop(); await pool.end(); });
import fs from "node:fs";
import path from "node:path";

/** Throw this when trying again cannot help. */
export class GiveUp extends Error {}

/**
 * handlers: { kind: async (payload, { signal, job }) => {} }. A handler can be called twice for one job (the machine can die after the work and before
 * the note about it), so it must be harmless the second time: look if it is done, or pass job.id on as idempotency key.
 */
export function runWorker({ query, handlers, together = 4, leaseSeconds = 60, maxSeconds = 300, pollMs = 1000, log = (l) => console.log(JSON.stringify(l)) }) {
  const running = new Set(), kinds = Object.keys(handlers); let stopping = false, wake = () => {};
  const pause = (ms) => new Promise((ok) => { const t = setTimeout(ok, ms); wake = () => { clearTimeout(t); ok(); }; });
  async function doOne(job) {
    const began = Date.now(), lost = new AbortController(), signal = AbortSignal.any([lost.signal, AbortSignal.timeout(maxSeconds * 1000)]);
    const beat = setInterval(async () => { // still alive: keep the job
      try { const [r] = await query("select extend_job($1::bigint, $2::uuid, $3::int) as mine", [job.id, job.lease, leaseSeconds]); if (!r.mine) lost.abort(new Error("another worker has this job now")); } catch { /* the next beat tries again */ }
    }, (leaseSeconds * 1000) / 3);
    let state = "done", error = null;
    try {
      const cut = new Promise((_, no) => signal.addEventListener("abort", () => no(signal.reason), { once: true }));
      await Promise.race([handlers[job.kind](job.payload, { signal, job }), cut]);
    } catch (e) { error = e; state = e instanceof GiveUp || job.tries >= job.max_tries ? "failed" : "again"; } finally { clearInterval(beat); }
    try {
      const [r] = error ? await query("select fail_job($1::bigint, $2::uuid, $3::text, $4::boolean) as mine", [job.id, job.lease, String(error.message ?? error), error instanceof GiveUp])
        : await query("select finish_job($1::bigint, $2::uuid) as mine", [job.id, job.lease]);
      if (!r.mine) state = "too late";
    } catch (e) { state = "not noted"; error ??= e; } // the lease runs out and the job comes back
    log({ job: Number(job.id), kind: job.kind, try: job.tries, state, ms: Date.now() - began, ...(error && { error: String(error.message ?? error) }) });
  }
  const ended = (async () => {
    while (!stopping) {
      let got = [];
      const free = together - running.size;
      if (free > 0) try { got = await query("select * from claim_jobs($1::text[], $2::int, $3::int)", [kinds, free, leaseSeconds]); } catch (e) { log({ state: "no database", error: e.message }); await pause(pollMs * 5); continue; }
      for (const job of got) { const p = doOne(job).finally(() => { running.delete(p); wake(); }); running.add(p); }
      if (!stopping && got.length < Math.max(free, 1)) await pause(pollMs); // nothing more to take: wait, or go on when one ends
    }
    await Promise.all(running);
  })();
  return { ended, stop() { stopping = true; wake(); return ended; } };
}

async function demo(folder) {
  const { startPg } = await import("./throwaway-pg.mjs"); // only for this test
  fs.mkdirSync(folder, { recursive: true });
  const pg = await startPg(path.join(folder, "pg")), bad = [], lines = [], done = [], log = (l) => lines.push(l);
  const check = (what, ok) => { console.log(`${ok ? "ok " : "BAD"} ${what}`); if (!ok) bad.push(what); };
  const one = async (text, params) => (await pg.query(text, params))[0], until = async (test, ms = 8000) => { const end = Date.now() + ms; while (!(await test())) { if (Date.now() > end) return false; await new Promise((ok) => setTimeout(ok, 50)); } return true; };
  try {
    await pg.exec(fs.readFileSync(path.join(import.meta.dirname, "queue.sql"), "utf8")); await pg.exec("create table loans (id int primary key)");
    // 1 the job belongs to the change
    await pg.exec("begin; insert into loans values (1); select add_job('mail', '{\"loan\":1}'); rollback;");
    check("a change that is taken back takes its job along", (await one("select count(*)::int as n from jobs")).n === 0);
    // 2 many workers, each job once
    await pg.exec("select add_job('count', jsonb_build_object('n', g)) from generate_series(1, 40) g");
    const quick = { query: pg.query, together: 4, pollMs: 50, log }, count = { count: async ({ n }) => { await new Promise((ok) => setTimeout(ok, 5)); done.push(n); } };
    const three = [1, 2, 3].map(() => runWorker({ ...quick, handlers: count })); await until(() => done.length >= 40); await Promise.all(three.map((w) => w.stop()));
    check("40 jobs, 3 workers with 4 hands each: every job once", done.length === 40 && new Set(done).size === 40 && (await one("select count(*)::int as n from jobs where state = 'done'")).n === 40);
    // 3 nobody waits for somebody else's lock
    await pg.exec("select add_job('slow', jsonb_build_object('n', g)) from generate_series(1, 2) g");
    const holds = pg.exec("begin; select id from claim_jobs('{slow}', 1); select pg_sleep(1.2); commit;"); await new Promise((ok) => setTimeout(ok, 400));
    const began = Date.now(), other = await pg.query("select * from claim_jobs($1::text[], 1)", [["slow"]]);
    check("while one is taking a job, the next worker gets another one at once", other.length === 1 && Date.now() - began < 700); const first = Number((await holds).split("\n")[0]); check("and not the same one", first > 0 && first !== other[0].id);
    // 4 the worker dies
    await pg.exec("select add_job('dies')"); const [a] = await pg.query("select * from claim_jobs('{dies}', 1, 1)");
    check("nobody else gets it while the worker is alive", (await pg.query("select * from claim_jobs('{dies}', 1)")).length === 0); await new Promise((ok) => setTimeout(ok, 1100));
    const [b] = await pg.query("select * from claim_jobs('{dies}', 1)"); check("the worker died: another one gets the job", b?.id === a.id && b.tries === 2);
    check("the dead one comes back too late and changes nothing", (await one("select finish_job($1::bigint, $2::uuid) as mine", [a.id, a.lease])).mine === false && (await one("select finish_job($1::bigint, $2::uuid) as mine", [b.id, b.lease])).mine);
    // 5 errors: longer and longer waits, then failed
    await pg.exec("select add_job('breaks', p_max_tries => 3); select add_job('hopeless')"); let calls = 0; const waits = [];
    const w = runWorker({ ...quick, handlers: { breaks: async () => { calls++; throw new Error("mail server is away"); }, hopeless: async () => { throw new GiveUp("no such address"); } } });
    for (let i = 1; i <= 3; i++) { await until(async () => (await one("select tries from jobs where kind = 'breaks' and state in ('ready', 'failed')"))?.tries === i); waits.push((await one("select extract(epoch from run_at - now())::float as s from jobs where kind = 'breaks'")).s); await pg.exec("update jobs set run_at = now() where kind = 'breaks' and state = 'ready'"); }
    check(`tried 3 times, waits grow (${waits.slice(0, 2).map((s) => `${Math.round(s)} s`).join(", ")}), then failed with its reason`, calls === 3 && waits[0] > 8 && waits[0] <= 30 && waits[1] > 18 && waits[1] <= 60 && (await one("select state, last_error from jobs where kind = 'breaks'")).last_error === "mail server is away");
    check("what cannot work is not tried again", await until(async () => { const r = await one("select state, tries from jobs where kind = 'hopeless'"); return r.state === "failed" && r.tries === 1; })); await w.stop();
    // 6 the same webhook twice in one moment, the same daily job from two servers
    const twice = await Promise.all([1, 2, 3, 4].map(() => one("select take_event('shop', 'evt_1', 'paid', $1::jsonb) as fresh", [{ order: 7 }])));
    check("the same webhook 4 times at once makes one job", twice.filter((r) => r.fresh).length === 1 && (await one("select count(*)::int as n from jobs where kind = 'paid'")).n === 1);
    const daily = await Promise.all([1, 2].map(() => one("select add_job('daily-report', p_unique_key => 'daily-report:2026-12-26') as id"))); check("the daily job from two servers is there once", daily.filter((r) => r.id !== null).length === 1);
    // 7 clean stop
    await pg.exec("select add_job('long')"); let ready = false, over = false; const last = runWorker({ ...quick, handlers: { long: async () => { ready = true; await new Promise((ok) => setTimeout(ok, 400)); over = true; } } });
    await until(() => ready); await last.stop(); check("stop waits for the running job", over && (await one("select state from jobs where kind = 'long'")).state === "done");
    fs.writeFileSync(path.join(folder, "result.json"), JSON.stringify({ wrong: bad, jobs: await pg.query("select kind, state, count(*)::int as n, max(tries) as tries from jobs group by 1, 2 order by 1, 2"), log: lines }, null, 1) + "\n");
  } finally { await pg.stop(); }
  console.log(bad.length ? `WRONG: ${bad.length}` : `OK, log in ${path.join(folder, "result.json")}`); process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  if (process.argv[2] === "demo" && process.argv[3]) await demo(process.argv[3]); else { console.error("node worker.mjs demo OUT"); process.exitCode = 2; }
}
