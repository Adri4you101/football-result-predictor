import { test } from "node:test";
import assert from "node:assert/strict";
import { verdictTag, statRows } from "../format.js";
import { setLang } from "../i18n.js";

test("verdict tag: class and translated label; unknown verdicts show nothing", () => {
  setLang("en");
  assert.equal(verdictTag("unlucky"), '<span class="tag v-unlucky">Unlucky</span>');
  setLang("es");
  assert.equal(verdictTag("wrong"), '<span class="tag v-wrong">Fallo del modelo</span>');
  setLang("en");
  assert.equal(verdictTag("bogus"), "");
  assert.equal(verdictTag(undefined), "");
});

const widths = (html) => [...html.matchAll(/data-w="([\d.]+)"/g)].map((m) => Number(m[1]));

test("stat rows: one per stat in a fixed order, two-sided widths that add up to 100", () => {
  setLang("en");
  const html = statRows({ on_target: [7, 1], xg: [2.4, 0.3] });
  assert.equal((html.match(/class="srow"/g) || []).length, 2);
  assert.ok(html.indexOf(">xG<") < html.indexOf(">On target<"));
  assert.match(html, /<span class="sv">2\.4<\/span>/);
  const w = widths(html);
  assert.equal(w.length, 4);
  assert.ok(Math.abs(w[0] + w[1] - 100) < 1e-9 && Math.abs(w[2] + w[3] - 100) < 1e-9);
  assert.ok(w[0] > 88 && w[0] < 89);
});

test("stat rows: 0-0 splits evenly, possession in %, Spanish decimals, junk skipped, nothing → empty", () => {
  setLang("en");
  assert.deepEqual(widths(statRows({ corners: [0, 0] })), [50, 50]);
  assert.match(statRows({ possession: [71.4, 28.6] }), /<span class="sv">71%<\/span>/);
  setLang("es");
  assert.match(statRows({ xg: [1.85, 0.42] }), /<span class="sv">1,9<\/span>/);
  setLang("en");
  assert.equal(statRows({ shots: ["x", 3] }), "");
  assert.equal(statRows(null), "");
});

test("verdict note: translated sentence for known verdicts, nothing for anything else (never raw data)", async () => {
  const { verdictNote } = await import("../format.js");
  setLang("en");
  assert.equal(verdictNote("unlucky"), "The stats favoured our pick: bad luck, not a model error.");
  assert.equal(verdictNote("x<img src=x onerror=alert(1)>"), "");
  assert.equal(verdictNote(undefined), "");
});

test("pick line: you and model with their points, then the result; whichever exist; escaped", async () => {
  const { pickLine } = await import("../format.js");
  setLang("en");
  assert.equal(pickLine({ mine: "1-1", mine_points: 3, pick: "1-2", points: 0, result: "0-0" }),
    'You <b>1-1</b> <span class="pt p3">+3</span> · Model <b>1-2</b> <span class="pt p0">+0</span> · Result <b>0-0</b>');
  assert.equal(pickLine({ mine: "2-0", mine_points: 2, pick: null, points: null, result: "1-0" }),
    'You <b>2-0</b> <span class="pt p2">+2</span> · Result <b>1-0</b>');
  assert.equal(pickLine({ pick: "1-0", points: 6, result: "1-0" }), 'Model <b>1-0</b> <span class="pt p6">+6</span> · Result <b>1-0</b>');
  assert.match(pickLine({ mine: "<i>", mine_points: 0, result: "0-0" }), /&lt;i&gt;/);
  assert.doesNotMatch(pickLine({ mine: "1-0", mine_points: "6 onerror", result: "1-0" }), /onerror/);
  setLang("es");
  assert.match(pickLine({ mine: "1-1", mine_points: 3, pick: "1-2", points: 0, result: "0-0" }), /^Tú .* · Modelo .* · Resultado <b>0-0<\/b>$/);
  setLang("en");
});

test("double-points tag only for double matches", async () => {
  const { doubleTag } = await import("../format.js");
  setLang("es");
  assert.equal(doubleTag({ double: true }), '<span class="tag x2" title="Partido a puntos dobles">×2</span>');
  setLang("en");
  assert.equal(doubleTag({ double: false }), "");
  assert.equal(doubleTag({}), "");
});
