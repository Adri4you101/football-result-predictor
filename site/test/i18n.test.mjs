import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { STRINGS, t, setLang, dataText, decimal } from "../i18n.js";
import { previewBlock, reasonText, gamesList, formatDayTime } from "../format.js";

const source = (f) => readFileSync(new URL(`../${f}`, import.meta.url), "utf8");
afterEach(() => setLang("en"));

test("both languages have the same texts with the same values to fill in", () => {
  assert.deepEqual(Object.keys(STRINGS.es).sort(), Object.keys(STRINGS.en).sort());
  const holes = (s) => [...new Set(s.match(/\{\w+\}/g) ?? [])].sort();
  for (const k of Object.keys(STRINGS.en)) assert.deepEqual(holes(STRINGS.es[k]), holes(STRINGS.en[k]), k);
});

test("every text the website asks for exists", () => {
  const code = source("app.js") + source("format.js");
  const keys = [...code.matchAll(/\bt\("(\w+)"/g)].map((m) => m[1]);
  assert.ok(keys.length > 50);
  for (const k of keys) assert.ok(k in STRINGS.en, k);
  for (const m of code.matchAll(/\bt\(`(\w+_)\$\{/g)) assert.ok(Object.keys(STRINGS.en).some((k) => k.startsWith(m[1])), m[1]);
});

test("t: fills values in as they are and leaves an unknown language in English", () => {
  assert.equal(t("matchday_n", { n: "$&" }), "Matchday $&");
  setLang("es");
  assert.equal(t("matchday_n", { n: 18 }), "Jornada 18");
  setLang("fr");
  assert.equal(t("matchday_n", { n: 18 }), "Matchday 18");
});

test("preview: Spanish when the data has it, English otherwise", () => {
  const en = { headline: "A host B", form: ["A are top."], h2h: null, stats: ["s"], news: ["A: out: X."], probability: "" };
  const es = { headline: "A recibe a B", form: ["A es líder."], h2h: null, stats: ["d"], news: ["A: bajas: X."], probability: "" };
  assert.ok(previewBlock({ preview: { ...en, es } }).includes("A host B"));
  setLang("es");
  const html = previewBlock({ preview: { ...en, es } });
  assert.ok(html.includes("A recibe a B") && html.includes("A: bajas: X.") && html.includes("Datos clave") && !html.includes("A host B"));
  assert.ok(previewBlock({ preview: en }).includes("A host B")); // JSON from before the Spanish texts
});

test("absence reasons, results, dates and decimals in Spanish", () => {
  setLang("es");
  assert.equal(reasonText("injury (Calf Injury)", "lesión en el gemelo"), "lesión en el gemelo");
  assert.equal(reasonText("injury (Calf Injury)"), "calf injury");
  const html = gamesList([{ date: "2026-12-14", opponent: "Rayo", venue: "A", score: "0-1" }]);
  assert.match(html, /<span class="res L">D<\/span>.*Fuera · 14 dic/);
  assert.equal(formatDayTime("2026-12-26T20:00:00Z"), "sáb 26 dic 21:00");
  assert.equal(decimal("1.97"), "1,97");
});

test("fixed sentences from Python: translated, unknown ones as they are", () => {
  assert.equal(dataText("No match this Saturday or Sunday"), "No match this Saturday or Sunday");
  setLang("es");
  assert.equal(dataText("No match this Saturday or Sunday"), "Sin partido este sábado o domingo");
  assert.equal(dataText("Already played: A 1-0 B"), "Ya jugado: A 1-0 B");
  assert.equal(dataText("something new"), "something new");
  const python = ["bar.py", "evaluation.py", "prediction.py"].map((f) => readFileSync(new URL(`../../frp/${f}`, import.meta.url), "utf8")).join("");
  for (const [, text] of python.matchAll(/"(?:warning|model)": f?"([^"]+)"/g)) assert.notEqual(dataText(text), text, text);
});
