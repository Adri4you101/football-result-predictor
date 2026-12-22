import { test } from "node:test";
import assert from "node:assert/strict";
import { parseRoute } from "../format.js";

const COMPS = { laliga: {}, champions: {}, copa: {}, bar: {} };

test("a tab in the hash wins", () => {
  assert.deepEqual(parseRoute("#/copa", COMPS, "champions"), { comp: "copa", id: null });
  assert.deepEqual(parseRoute("#/champions/p/42", COMPS, null), { comp: "champions", id: "42" });
});

test("no tab in the hash: the last tab visited", () => {
  assert.deepEqual(parseRoute("", COMPS, "copa"), { comp: "copa", id: null });
  assert.deepEqual(parseRoute("#/", COMPS, "champions"), { comp: "champions", id: null });
});

test("unknown or missing saved tab: LaLiga", () => {
  assert.deepEqual(parseRoute("", COMPS, "premier"), { comp: "laliga", id: null });
  assert.deepEqual(parseRoute("#/", COMPS, null), { comp: "laliga", id: null });
});

test("old #/p/<id> links are LaLiga matches", () => {
  assert.deepEqual(parseRoute("#/p/7", COMPS, "copa"), { comp: "laliga", id: "7" });
});
