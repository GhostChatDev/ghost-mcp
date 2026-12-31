// Fills a table with 100,000 orders and measures the usual slow queries before and after the right index.
//   node scripts/measure.mjs demo OUT_FOLDER       writes result.md and plans.txt, ends with 1 if an index does not help
// For your own query: add a line to CASES. "pages" are pieces of 8 kB the database had to touch: that number stays the
// same on every computer, milliseconds do not.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { startPostgres } from "./temp-postgres.mjs";

const [what, out] = process.argv.slice(2);
if (what !== "demo" || !out) { console.log("node scripts/measure.mjs demo OUT_FOLDER"); process.exit(2); }
mkdirSync(out, { recursive: true });

const COLUMNS = "id, title, total_cents, created_at";
const CASES = [
  { name: "newest 20 orders of one customer", sql: `select ${COLUMNS} from orders where customer_id = 77 order by created_at desc, id desc limit 20`,
    index: "create index orders_of_customer on orders (customer_id, created_at desc, id desc)", better: 20 },
  { name: "find a customer by email, any capitals", sql: "select id from customers where lower(email) = lower('person77@example.com')",
    index: "create unique index customers_email_once on customers (lower(email))", better: 10 },
  { name: "open orders, 1 in 100", sql: `select ${COLUMNS} from orders where status = 'open' order by created_at limit 50`,
    index: "create index orders_open on orders (created_at) where status = 'open'", better: 10 },
  { name: "a word inside the title", sql: `select ${COLUMNS} from orders where title ilike '%lamp%'`,
    index: "create index orders_title_search on orders using gin (title gin_trgm_ops)", better: 5 },
  { name: "page 4,000 with offset, then by key", sql: `select ${COLUMNS} from orders order by created_at desc, id desc limit 20 offset 79980`,
    index: "create index orders_newest on orders (created_at desc, id desc)",
    after: `select ${COLUMNS} from orders where (created_at, id) < (timestamptz '2027-02-11 17:03Z', 20021) order by created_at desc, id desc limit 20`, better: 20 },
  { name: "how many done orders, then only up to 1,000", sql: "select count(*) from orders where status = 'done'",
    after: "select count(*) from (select 1 from orders where status = 'done' limit 1001) t", better: 20 },
  // the one that must NOT get better: 99 of 100 rows are wanted, reading the whole table is right
  { name: "NOT helped: sum of all done orders", sql: "select sum(total_cents) from orders where status = 'done'",
    index: "create index orders_status on orders (status)", useless: true },
];

const pg = await startPostgres(out, ["shared_buffers=256MB", "max_parallel_workers_per_gather=0"]);
const table = [], plans = [], wrong = [];
let ok = false;
try {
  pg.run("create extension if not exists pg_trgm;");
  pg.run(join(dirname(fileURLToPath(import.meta.url)), "shop.sql"));
  const db = pg.session();
  const must = async (sql) => { const r = await db.ask(sql); if (r.error) throw new Error(`${r.error} in: ${sql}`); return r; };
  async function measure(sql) { // five times, the middle one counts
    const runs = [];
    for (let i = 0; i < 5; i++) {
      const json = (await must(`explain (analyze, buffers, format json) ${sql};`)).rows.map((r) => r.join("")).join("\n");
      const [{ Plan: p, "Execution Time": ms }] = JSON.parse(json);
      runs.push({ ms, pages: p["Shared Hit Blocks"] + p["Shared Read Blocks"], ways: [...json.matchAll(/"Node Type": "([^"]*Scan)"/g)].map((m) => m[1]).join(" + ") });
    }
    return { ...runs.sort((a, b) => a.ms - b.ms)[2], text: (await must(`explain (analyze, buffers, costs off) ${sql};`)).rows.join("\n") };
  }
  for (const c of CASES) {
    const a = await measure(c.sql);
    if (c.index) await must(`${c.index};`);
    if (c.index) await must(`analyze ${c.index.match(/ on (\w+)/)[1]};`);
    const b = await measure(c.after || c.sql);
    let note = "";
    if (c.after && c.index) { // paging: both ways must give the same 20 rows
      const [x, y] = [await must(`${c.sql};`), await must(`${c.after};`)];
      const still = await measure(c.sql);
      note = ` (offset with the same index: still ${still.ms.toFixed(2)} ms, ${still.pages} pages)`;
      if (JSON.stringify(x.rows) !== JSON.stringify(y.rows)) wrong.push(`${c.name}: the two ways give different rows`);
    }
    const times = a.pages / b.pages;
    if (c.useless ? times > 1.1 || b.ways !== "Seq Scan" : times < c.better) wrong.push(`${c.name}: ${a.pages} pages before, ${b.pages} after`);
    table.push(`| ${c.name} | ${a.ms.toFixed(2)} ms, ${a.pages} pages, ${a.ways} | ${b.ms.toFixed(2)} ms, ${b.pages} pages, ${b.ways}${note} |`);
    plans.push(`== ${c.name}\n-- before\n${c.sql}\n${a.text}\n-- after${c.index ? `: ${c.index}` : ""}\n${c.after || c.sql}\n${b.text}\n`);
  }
  // N+1: a list of 50 orders, then the customer of each one with a question of its own
  const orders = (await must("select id, customer_id from orders order by created_at desc, id desc limit 50;")).rows;
  let from = performance.now();
  await must("select id, customer_id from orders order by created_at desc, id desc limit 50;");
  for (const [, customer] of orders) await must(`select full_name from customers where id = ${customer};`);
  const many = performance.now() - from;
  from = performance.now();
  const joined = await must("select o.id, c.full_name from orders o join customers c on c.id = o.customer_id order by o.created_at desc, o.id desc limit 50;");
  const single = performance.now() - from;
  if (joined.rows.length !== 50) wrong.push("the join does not give 50 rows");
  table.push(`| 50 orders with their customer | 51 questions, ${many.toFixed(1)} ms here, about ${Math.round(many + 51 * 5)} ms when the way to the database takes 5 ms | 1 question with a join, ${single.toFixed(1)} ms here, about ${Math.round(single + 5)} ms |`);
  const size = (await must("select pg_size_pretty(pg_relation_size('orders')), pg_size_pretty(pg_indexes_size('orders')), (select count(*) from orders);")).rows[0];
  table.push("", `The table: ${size[2]} rows, ${size[0]}. All its indexes together: ${size[1]}. Every insert has to write each index too, so an index needs a reason.`);
  ok = size[2] === "100000" && !wrong.length;
} finally { await pg.stop(); }
writeFileSync(join(out, "result.md"), `# Before and after\n\n| Query | Before | After |\n|---|---|---|\n${table.join("\n")}\n`);
writeFileSync(join(out, "plans.txt"), plans.join("\n"));
console.log(`${table.join("\n")}\n${ok ? `OK: result.md and plans.txt are in ${out}` : `WRONG: ${wrong.join("; ")}`}`);
process.exit(ok ? 0 : 1);
