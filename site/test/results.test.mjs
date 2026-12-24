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
