import { test } from "node:test";
import assert from "node:assert/strict";
import { previewBlock, esc } from "../format.js";

const base = { headline: "A host B", form: ["A are top.", ""], h2h: null, stats: [], probability: "A win 50%." };

test("esc: escapes HTML", () => {
  assert.equal(esc('<b>"x" & y</b>'), "&lt;b&gt;&quot;x&quot; &amp; y&lt;/b&gt;");
});

test("previewBlock: no preview, nothing", () => {
  assert.equal(previewBlock({}), "");
});

test("previewBlock: escapes every text and skips empty parts", () => {
  const html = previewBlock({ preview: { ...base, headline: "<script>x</script>", h2h: null } });
  assert.ok(html.includes("&lt;script&gt;") && !html.includes("<script>"));
  assert.ok(!html.includes("Key stats") && !html.includes("Team news"));
  assert.equal((html.match(/<p>/g) || []).length, 2); // headline + one form paragraph: the empty one and the missing h2h are skipped
});

test("previewBlock: stats, team news and no probability line when empty", () => {
  const html = previewBlock({ preview: { ...base, stats: ["s1"], news: ["Barça: out: Pedri (muscle injury)."], probability: "" } });
  assert.ok(html.includes("Key stats") && html.includes("<li>s1</li>"));
  assert.ok(html.includes("Team news") && html.includes("Pedri"));
  assert.ok(!html.includes('<p class="small"></p>'));
});
