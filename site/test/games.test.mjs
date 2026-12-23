import { test } from "node:test";
import assert from "node:assert/strict";
import { gamesList, crestImg, teamsLine } from "../format.js";

const CRESTS = { Sevilla: "data/crests/243.png" };

test("a streak's matches, most recent first, with result, crest, venue, date and score", () => {
  const html = gamesList([
    { date: "2026-12-06", opponent: "Sevilla", venue: "H", score: "2-1" },
    { date: "2026-12-14", opponent: "Rayo Vallecano", venue: "A", score: "0-0" },
  ], CRESTS);
  assert.ok(html.indexOf("Rayo") < html.indexOf("Sevilla"));
  assert.match(html, /<span class="res D">D<\/span><span class="crest none"><\/span><span class="opp"><span class="name">Rayo Vallecano<\/span><span class="when">Away · 14 Dec<\/span><\/span><span class="sc">0-0<\/span>/);
  assert.match(html, /<span class="res W">W<\/span><img class="crest" src="data\/crests\/243.png" alt="" loading="lazy"><span class="opp"><span class="name">Sevilla<\/span><span class="when">Home · 6 Dec<\/span>/);
});

test("no matches (older JSONs): nothing", () => {
  assert.equal(gamesList(undefined, CRESTS), "");
  assert.equal(gamesList([], CRESTS), "");
});

test("opponent names are escaped and a missing crest list is fine", () => {
  assert.match(gamesList([{ date: null, opponent: "<b>", venue: "H", score: "1-0" }]), /<span class="name">&lt;b&gt;<\/span><span class="when">Home<\/span>/);
});

test("only crests saved by the site itself are used", () => {
  assert.equal(crestImg("Sevilla", CRESTS), '<img class="crest" src="data/crests/243.png" alt="" loading="lazy">');
  assert.equal(crestImg("Evil", { Evil: 'x" onerror="alert(1)' }), '<span class="crest none"></span>');
  assert.equal(crestImg("Evil", { Evil: "https://evil.example/1.png" }), '<span class="crest none"></span>');
  assert.equal(crestImg("Nobody", CRESTS), '<span class="crest none"></span>');
});

test("match line: crest before each team, European flag after it, names escaped", () => {
  const html = teamsLine("Sevilla", "<x>", CRESTS, { home: true, away: false });
  assert.equal(html, '<span class="tm"><img class="crest" src="data/crests/243.png" alt="" loading="lazy"><span class="nm">Sevilla 🇪🇺</span></span>'
    + '<span class="sep">–</span><span class="tm"><span class="crest none"></span><span class="nm">&lt;x&gt;</span></span>');
});

test("match list: long names shortened, the full one kept as a tooltip; the detail keeps them whole", () => {
  const list = teamsLine("Rayo Vallecano", "Atlético de Madrid", {}, {}, true);
  assert.match(list, /<span class="tm" title="Rayo Vallecano"><span class="crest none"><\/span><span class="nm">Rayo<\/span>/);
  assert.match(list, /title="Atlético de Madrid"><span class="crest none"><\/span><span class="nm">Atlético<\/span>/);
  assert.doesNotMatch(teamsLine("Rayo Vallecano", "Getafe", {}), /title=|>Rayo</);
  assert.doesNotMatch(teamsLine("Getafe", "Sevilla", {}, {}, true), /title=/);
});
