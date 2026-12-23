# Desktop layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** From 900 px wide, show the round's list on the left and the selected match on the right; phone unchanged.

**Architecture:** `route()` decides the layout with `matchMedia("(min-width: 900px)")`. Wide + a tab with matches:
`#app` gets two panes (`.list-pane`, `.detail-pane`); `listView` and `detailView` render into a given element.
A pure helper in `format.js` picks the match to show. CSS media query for the two-column grid.

**Tech Stack:** plain ES modules, CSS, `node --test` for the pure helper, Playwright by hand.

**Spec:** `docs/superpowers/specs/2026-12-23-desktop-layout-design.md`

## Global Constraints
- Breakpoint 900 px; list pane ≈ 380 px; page max width ≈ 1200 px on wide screens, 560 px below.
- Same URLs (`#/<comp>`, `#/<comp>/p/<id>`); below 900 px behaviour byte-for-byte as today.
- CSP `style-src 'self'`: no inline style attributes (widths keep going through `applyWidths`).
- Same green look; English copy.

## Review Focus
- Unknown or stale id in the URL on a wide screen → show the first match, not an empty pane (test in Task 1).
- Bar tab and empty rounds on a wide screen → single column, no empty right pane (checked in Task 2).
- Resizing across 900 px → re-render in the other layout (checked in Task 2).
- Adjustment chips in the right pane still work (listeners bound on the detail pane) (checked in Task 2).
- Clicking a match on a wide screen must not jump the page to the top (checked in Task 2).

---

### Task 1: pick the match to show

**Files:** Modify `site/format.js`; Test `site/test/route.test.mjs`

**Interfaces:** Produces `selectedMatch(id: string|null, matches: {id}[], wide: boolean) -> string|null`
(id as a string; matches' ids compared with `String(x.id)`).

- [ ] Step 1: tests: `selectedMatch(null, [{id: 1}, {id: 2}], true) === "1"`; `selectedMatch("2", …, true) === "2"`;
  `selectedMatch("9", …, true) === "1"`; `selectedMatch(null, …, false) === null`; `selectedMatch("2", …, false) === "2"`;
  `selectedMatch(null, [], true) === null`.
- [ ] Step 2: `node --test site/test/` → FAIL (not exported).
- [ ] Step 3: implement in `format.js`.
- [ ] Step 4: `node --test site/test/` → PASS.

### Task 2: two panes

**Files:** Modify `site/app.js` (`listView`, `detailView`, `route`, chip binding, `applyWidths`), `site/styles.css`.

- [ ] `listView(target, selected)` and `detailView(id, target, wide)` write into `target`; `.match.on` marks the
  selected one; in wide mode `detailView` puts `<div class="detail-title">teams · day · matchday</div>` at the top of
  its pane and leaves the header title/subtitle to `listView`.
- [ ] `route()`: wide && comp !== "bar" && matches → `app.innerHTML = '<div class="list-pane"></div><div class="detail-pane"></div>'`,
  `app.classList.add("split")`, render both; scroll only the detail pane's top into view when the id changed, no
  `window.scrollTo`. Otherwise remove `split` and behave as today.
- [ ] `matchMedia("(min-width: 900px)").addEventListener("change", route)`.
- [ ] CSS: `@media (min-width: 900px) { body { max-width: 1200px } #app.split { display: grid; grid-template-columns: 380px 1fr } .list-pane { position: sticky; top: 0; max-height: 100vh; overflow-y: auto; border-right } .match.on { background: #ecfdf5 } }`.
- [ ] Check with Playwright at 1400 px (LaLiga list + detail, click another match, chips toggle, Bar single column)
  and 390 px (unchanged). `node --test site/test/` and `pytest -q` green.
- [ ] Update `docs/PROGRESS.md`; commit and push to main.
