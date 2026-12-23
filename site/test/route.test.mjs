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

test("selected match: wide screens always show one, phones only the one in the URL", async () => {
  const { selectedMatch } = await import("../format.js");
  const ms = [{ id: 1 }, { id: 2 }];
  assert.equal(selectedMatch(null, ms, true), "1");
  assert.equal(selectedMatch("2", ms, true), "2");
  assert.equal(selectedMatch("9", ms, true), "1");  // stale link: first match, not an empty pane
  assert.equal(selectedMatch(null, ms, false), null);
  assert.equal(selectedMatch("2", ms, false), "2");
  assert.equal(selectedMatch(null, [], true), null);
});
