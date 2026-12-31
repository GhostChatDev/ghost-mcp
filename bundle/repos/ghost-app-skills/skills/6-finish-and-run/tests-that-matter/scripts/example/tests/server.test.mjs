import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { startShed } from "./helpers.mjs";

let shed;
before(async () => { shed = await startShed(); });
after(() => shed?.stop());

// 2. The main thing people come for, from the request to the row in the database and back.
test("borrow a tool, bring it back late, pay the fee", async () => {
  const [ada, ben] = [await shed.person("Ada"), await shed.person("Ben")];
  const ladder = await shed.tool(ada, "Ladder");
  shed.day = "2027-03-01";
  const lent = await ben.ask("POST", `/api/tools/${ladder}/borrow`);
  assert.equal(lent.status, 201);
  assert.equal(lent.body.due, "2027-03-08");
  assert.deepEqual((await ben.ask("GET", "/api/loans")).body, [{ id: lent.body.id, tool_id: ladder, due: "2027-03-08", returned: null }]);
  shed.day = "2027-03-12";
  assert.deepEqual(await ben.ask("POST", `/api/loans/${lent.body.id}/return`), { status: 200, body: { feeCents: 150 } });
});

// 3. The stranger: signed in, but it is not theirs. And somebody who is not signed in at all.
test("a stranger cannot delete my tool or end my loan", async () => {
  const [ada, eve] = [await shed.person("Ada"), await shed.person("Eve")];
  const saw = await shed.tool(ada, "Saw");
  const loan = (await ada.ask("POST", `/api/tools/${saw}/borrow`)).body.id;
  assert.equal((await eve.ask("DELETE", `/api/tools/${saw}`)).status, 404);
  assert.equal((await eve.ask("POST", `/api/loans/${loan}/return`)).status, 404);
  assert.deepEqual((await eve.ask("GET", "/api/loans")).body, []);
  const { rows } = await shed.pool.query("select returned from loans where id = $1", [loan]);
  assert.deepEqual(rows, [{ returned: null }]);                                  // look at the row, not only at the answer
  assert.equal((await fetch(shed.url + "/api/loans")).status, 401);
  const lure = await fetch(`${shed.url}/api/tools/${saw}`, { method: "DELETE", headers: { cookie: "session=" + ada.token, "sec-fetch-site": "cross-site" } });
  assert.equal(lure.status, 403);                                                // a page elsewhere uses Ada's own cookie
  assert.equal((await ada.ask("DELETE", `/api/tools/${saw}`)).status, 204);      // the owner can, or the test above proves nothing
});

// 4. Twice at the same moment: two phones, a double tap, a webhook that comes again.
test("ten people press Borrow at once, one gets the drill", async () => {
  const ada = await shed.person("Ada"), drill = await shed.tool(ada, "Drill");
  const people = await Promise.all(Array.from({ length: 10 }, (_, i) => shed.person("Person " + i)));
  const said = (await Promise.all(people.map((p) => p.ask("POST", `/api/tools/${drill}/borrow`)))).map((r) => r.status).sort();
  assert.deepEqual(said, [201, ...Array(9).fill(409)]);
});
