import assert from "node:assert/strict";
import { test } from "node:test";
import { lateFee, plusDays } from "../rules.mjs";

// 1. The rule that costs money: a table with the edges, each line readable by the person who made the rule.
test("late fee", async (t) => {
  for (const [name, due, returned, cents] of [
    ["early costs nothing", "2027-03-10", "2027-03-08", 0],
    ["one day late is free", "2027-03-10", "2027-03-11", 0],
    ["two days late costs one day", "2027-03-10", "2027-03-12", 50],
    ["over the change to summer time", "2027-03-27", "2027-03-30", 100],
    ["never more than 10 euros", "2027-03-10", "2027-12-10", 1000],
  ]) await t.test(name, () => assert.equal(lateFee(due, returned), cents));
  assert.throws(() => lateFee("soon", "2027-03-11"), /must look like/);
});

test("seven days over the end of a year", () => assert.equal(plusDays("2027-12-28", 7), "2028-01-04"));
