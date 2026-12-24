import { test } from "node:test";
import assert from "node:assert/strict";
import { rivalsBlock } from "../format.js";
import { setLang } from "../i18n.js";

const rivals = [
  { name: "AntiVini", picks: [{ score: "2-1", share: 0.55 }, { score: "1-0", share: 0.2 }] },
  { name: "<b>x</b>", picks: [{ score: "1-1", share: 1 }] },
];

test("rivals block: one row per rival, top pick bold, the alternative, escaped names, a mark when it's our pick", () => {
  setLang("en");
  const html = rivalsBlock(rivals, "2-1");
  assert.equal((html.match(/class="score"/g) || []).length, 2);
  assert.match(html, /AntiVini<\/span><span><b>2-1<\/b> 55% · 1-0 20% <span class="tag same">= ours<\/span>/);
  assert.match(html, /&lt;b&gt;x&lt;\/b&gt;/);
  assert.ok(!html.includes("<b>x</b>"));
  setLang("es");
  assert.match(rivalsBlock(rivals, "0-0"), /Lo que probablemente pondrán tus rivales/);
  assert.ok(!rivalsBlock(rivals, "0-0").includes("tag same"));
});

test("rivals block: nothing without rivals", () => {
  assert.equal(rivalsBlock(undefined, "1-0"), "");
  assert.equal(rivalsBlock([], "1-0"), "");
});
