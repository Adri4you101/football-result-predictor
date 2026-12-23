import { test } from "node:test";
import assert from "node:assert/strict";
import { gamesList } from "../format.js";

test("a streak's matches, most recent first, with venue and date", () => {
  const html = gamesList([
    { date: "2026-12-06", opponent: "Sevilla", venue: "H", score: "2-1" },
    { date: "2026-12-14", opponent: "Rayo Vallecano", venue: "A", score: "0-0" },
  ]);
  assert.ok(html.indexOf("Rayo") < html.indexOf("Sevilla"));
  assert.match(html, /class="D">D<\/span><\/span> 0-0 at Rayo Vallecano <span class="when">· 14 Dec/);
  assert.match(html, /class="W">W<\/span><\/span> 2-1 vs Sevilla <span class="when">· 6 Dec/);
});

test("no matches (older JSONs): nothing", () => {
  assert.equal(gamesList(undefined), "");
  assert.equal(gamesList([]), "");
});

test("opponent names are escaped", () => {
  assert.match(gamesList([{ date: null, opponent: "<b>", venue: "H", score: "1-0" }]), /vs &lt;b&gt;<\/li>/);
});
