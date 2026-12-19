import { test } from "node:test";
import assert from "node:assert/strict";
import { pitchRows, pitchBlock, reasonText } from "../format.js";

const xi = ["GK", "RB", "CB1", "CB2", "LB", "M1", "M2", "M3", "RW", "ST", "LW"];

test("pitchRows: goalkeeper, then the lines of the formation", () => {
  assert.deepEqual(pitchRows(xi, "4-3-3"), [["GK"], ["RB", "CB1", "CB2", "LB"], ["M1", "M2", "M3"], ["RW", "ST", "LW"]]);
  assert.equal(pitchRows(xi, "4-2-3-1").length, 5);
});

test("pitchRows: no pitch with a bad formation or not 11 players", () => {
  assert.equal(pitchRows(xi, "4-4-3"), null);
  assert.equal(pitchRows(xi, null), null);
  assert.equal(pitchRows(xi.slice(0, 10), "4-3-2"), null);
});

test("pitchBlock: home on top, away mirrored at the bottom, names escaped and shortened", () => {
  const away = ["K", "A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "C1", "<C2>"];
  const html = pitchBlock({ home: { starters: ["J. García", ...xi.slice(1)], formation: "4-3-3" },
                            away: { starters: away, formation: "4-4-2" } }, "Barça", "Real");
  assert.ok(html.includes(">García<") && !html.includes("J. García"));
  assert.ok(html.includes("&lt;C2&gt;") && !html.includes("<C2>"));
  const order = (s) => html.indexOf(`>${s}<`);
  assert.ok(order("García") < order("LW") && order("LW") < order("C1") && order("C1") < order("K")); // GK top … GK bottom
  assert.ok(order("&lt;C2&gt;") < order("C1")); // away lines mirrored
  assert.equal(pitchBlock({ home: { starters: xi, formation: "4-3-3" }, away: { starters: [], formation: "" } }, "a", "b"), "");
});

test("reasonText", () => {
  assert.equal(reasonText("injury (Calf Injury)"), "calf injury");
  assert.equal(reasonText("suspension (yellow_card_accumulation_suspension)"), "suspended");
  assert.equal(reasonText("with national team"), "with national team");
});

test("pitchBlock: shirt numbers in the circles when BSD sends them, mirrored with their player", () => {
  const nums = [1, 23, 5, 24, 18, 7, 16, 20, 14, 11, 17];
  const html = pitchBlock({ home: { starters: xi, numbers: nums, formation: "4-3-3" },
                            away: { starters: xi, formation: "4-3-3" } }, "a", "b");
  assert.ok(html.includes('<span class="dot home">23</span><span class="pn">RB</span>'));
  assert.ok(html.includes('<span class="dot away"></span><span class="pn">RB</span>')); // no numbers: empty circle
});
