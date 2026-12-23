# Desktop layout: list and match side by side (short design)

**Why.** On a computer the website is a 560 px column in the middle of an empty screen. Adrián fills in Kicktipp
going match by match, so on a wide screen the list and the selected match should be visible together.

**Goal.** From 900 px wide: list of the round on the left (≈ 380 px), the selected match's full detail on the
right; clicking another match changes the right pane without leaving the list. Wider page (up to ≈ 1200 px).
**Non-goals.** No change on the phone (below 900 px everything stays exactly as today). No new content, colours or
style: same simple green look. **Anti-goal.** Breaking links, the back arrow or the "last tab" memory on the phone.

**Approaches.** (A, chosen by Adrián) list left + match right. (B) card grid of the round: whole round at a
glance, but the detail still opens as a narrow column. (C) just widen the column: long lines, no gain.

**Decided.**
- Same URLs: `#/laliga` and `#/laliga/p/<id>`. On a wide screen `#/laliga` shows the first match on the right;
  the selected match is highlighted in the list.
- On a wide screen the header keeps "Matchday · LaLiga"; the match title (teams, day, matchday) goes at the top of
  the right pane, with no "‹" back arrow.
- The Bar tab and empty rounds stay single-column (they have no detail), widened to the page width.
- Resizing the window across 900 px re-renders in the other layout.

**My calls (builder).** 900 px breakpoint; list pane sticky so it stays visible while scrolling a long detail;
`listView`/`detailView` render into a given container instead of the global `#app`; no new tests beyond the
existing ones, checked by hand with Playwright at 1400 px and 390 px.
