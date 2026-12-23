import { matrix, finalMatrix, blend, bestPrediction, splitOptions, partnerScore, prob1x2, expectedPoints, top3 } from "./calc.js";
import { formatDayTime, formatDate, scoreText, pct, esc, previewBlock, pitchBlock, reasonText, parseRoute, selectedMatch, gamesList, crestImg, teamsLine } from "./format.js";

// Provisional factors on λ (to be calibrated in phase 4). own = the team's λ, rival = the opponent's λ.
const ADJUSTMENTS = {
  scorer: { text: "Top scorer out", own: 0.85, rival: 1 },
  defender: { text: "Key defender out", own: 1, rival: 1.1 },
  rotation: { text: "Rotation", own: 0.92, rival: 1.05 },
  nothingAtStake: { text: "Nothing at stake", own: 0.95, rival: 1.05 },
};

const COMPS = {
  laliga: { name: "LaLiga", file: "data/laliga.json", empty: "No upcoming matches yet." },
  champions: { name: "Champions", file: "data/champions.json", empty: "No Champions League matches in the next 10 days." },
  copa: { name: "Copa", file: "data/copa.json", empty: "Kicktipp counts the Copa from the round of 32. No matches yet." },
  bar: { name: "Bar pool", file: "data/bar.json", empty: "No predictions for the weekend yet." },
  // One-off: Premier League Boxing Day matchday (pool round). The tab disappears by itself after the last match.
  premier: { name: "Premier", file: "data/premier.json", empty: "No Premier League matches.", until: "2026-12-28T00:00:00Z" },
};
const expired = (c) => c.until && Date.now() >= Date.parse(c.until);
for (const [key, c] of Object.entries(COMPS)) {
  if (expired(c)) delete COMPS[key];
  else document.querySelector(`.tab[data-comp="${key}"]`)?.removeAttribute("hidden");
}

const app = document.getElementById("app");
// adjustments[comp:id] = { home: Set, away: Set }
const state = { comps: {}, comp: "laliga", data: null, adjustments: {}, crests: null };

// There can be extra time (and penalties): Kicktipp scores the final result, the adjustments only apply at 90'.
const withExtraTime = (p) => p.knockout?.extra_time !== null && p.knockout?.extra_time !== undefined;
// Mirror of frp.model.knockout: in the Champions League league phase, 90' draws are multiplied by 0.6.
const CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR = 0.6;

function adjustDraws(m, factor) {
  const a = m.map((row, i) => row.map((v, j) => (i === j ? v * factor : v)));
  const s = a.flat().reduce((x, y) => x + y, 0);
  return a.map((row) => row.map((v) => v / s));
}
const adjustmentKey = (p) => `${state.comp}:${p.id}`;

const parse = (s) => s.split("-").map(Number);
const num = (v) => (v == null ? "–" : String(v));

function implied(c) {
  if (!c) return null;
  const inv = [1 / c["1"], 1 / c["X"], 1 / c["2"]];
  const t = inv[0] + inv[1] + inv[2];
  return inv.map((v) => v / t);
}

// Recomputes a match with the active adjustments. Without adjustments it returns what the JSON has.
function compute(p) {
  const adj = state.adjustments[adjustmentKey(p)];
  const active = adj && (adj.home.size || adj.away.size);
  if (!active) {
    return { prob: [p.prob["1"], p.prob["X"], p.prob["2"]], top3: p.top3.map((t) => ({ score: parse(t.score), p: t.p })),
      best: parse(p.best.score), ep: p.best.expected_points, mostLikely: parse(p.best.most_likely), m: null,
      split: (p.split ?? []).map((o) => ({ score: parse(o.score), ep: o.expected_points })),
      partner: p.partner ? { score: parse(p.partner.score), ep: p.partner.expected_points } : null };
  }
  let lh = p.lambda.home, la = p.lambda.away;
  for (const k of adj.home) { lh *= ADJUSTMENTS[k].own; la *= ADJUSTMENTS[k].rival; }
  for (const k of adj.away) { la *= ADJUSTMENTS[k].own; lh *= ADJUSTMENTS[k].rival; }
  const m = matchMatrix(p, lh, la);
  const best = bestPrediction(m, withExtraTime(p) ? 9 : 5), t = top3(m);
  const split = splitOptions(m, withExtraTime(p) ? 9 : 5).map((o) => ({ score: o.score, ep: o.expectedPoints }));
  const ps = partnerScore(m, withExtraTime(p) ? 9 : 5);
  return { prob: prob1x2(m), top3: t, best: best.score, ep: best.expectedPoints, mostLikely: t[0].score, m, split,
    partner: { score: ps.score, ep: ps.expectedPoints } };
}

const probBar = (prob, large = false) => `
  <div class="bar${large ? " large" : ""}"><div class="b1" data-w="${prob[0] * 100}"></div><div class="bx" data-w="${prob[1] * 100}"></div><div class="b2" data-w="${prob[2] * 100}"></div></div>
  <div class="pct"><span>1 · ${pct(prob[0])}</span><span>X · ${pct(prob[1])}</span><span>2 · ${pct(prob[2])}</span></div>`;


const LABEL = { league: "", first_leg: "First leg", second_leg: "Second leg", single: "Knockout", final: "Final" };

const shortDate = (iso) => new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Madrid" }).format(new Date(`${iso}T12:00:00Z`));

function barView() {
  const d = state.data;
  document.getElementById("title").textContent = "Bar pool";
  if (!d.bets) {
    document.getElementById("subtitle").textContent = "";
    app.innerHTML = `<div class="empty">${COMPS.bar.empty}</div>`;
    return;
  }
  document.getElementById("subtitle").textContent = `${shortDate(d.weekend.saturday)} and ${shortDate(d.weekend.sunday)}`;
  const cards = d.bets.map((a) => {
    const p = a.match;
    const what = a.type === "exact" ? "Exact score" : "1X2";
    const body = a.pick === null
      ? `<div class="small">${esc(a.warning || "No match")}</div>`
      : `<div class="row"><span class="teams">${teamsLine(p.home, p.away, state.crests)}</span><span class="pick">${esc(a.pick)}</span></div>
         <div class="meta">${formatDayTime(p.start_utc)} · ${what} · ${pct(a.prob)} chance of getting it right</div>
         ${a.prob_1x2 ? probBar([a.prob_1x2["1"], a.prob_1x2["X"], a.prob_1x2["2"]]) : ""}
         ${a.type === "1X2" ? '<div class="small">Rule: home side unless the away side is a clear favourite; never a draw.</div>' : ""}
         ${a.historical_accuracy ? `<div class="small">This season (${a.historical_accuracy.n} matches): this rule gets ${pct(a.historical_accuracy.model)} of the 1X2 right; always picking the home side, ${pct(a.historical_accuracy.always_home)}. With so few matches that gap is noise: your gut is worth as much.</div>` : ""}`;
    const link = a.type === "exact" && p?.id != null
      ? `<a class="more" href="#/laliga/p/${encodeURIComponent(p.id)}">Lineups and full detail on the LaLiga tab ›</a>` : "";
    return `<section class="sec"><div class="h">${esc(a.team)}</div>${body}${link}</section>`;
  }).join("");
  const joint = d.joint_prob === null ? "—"
    : d.joint_prob < 0.01 ? `${(d.joint_prob * 100).toFixed(2)}%` : pct(d.joint_prob);
  app.innerHTML = `${cards}
    <section class="sec"><div class="h">Getting all three</div>
      <div class="row"><b>${joint}</b><span class="small">All three must be right at once</span></div>
      <div class="small">Madrid and Barça: the most likely exact score; Cacereño: the rule above (there are no partial points here).</div></section>`;
}

function listView(target = app, selected = null) {
  if (state.comp === "bar") return barView();  // the bar tab has no detail view
  const comp = COMPS[state.comp];
  document.getElementById("title").textContent = `Matchday · ${comp.name}`;
  const ps = state.data.matches;
  document.getElementById("subtitle").textContent = ps.length ? `${ps.length} matches` : "No upcoming matches";
  if (!ps.length) {
    target.innerHTML = `<div class="empty">${comp.empty}<br>Updated daily.</div>`;
    return;
  }
  target.innerHTML = ps.map((p) => {
    const r = compute(p);
    const type = p.knockout ? LABEL[p.knockout.type] : "";
    return `<a class="match${String(p.id) === selected ? " on" : ""}" href="#/${state.comp}/p/${encodeURIComponent(p.id)}">
      <div class="row"><span class="teams">${teamsLine(p.home, p.away, state.crests, p.europe ?? {}, true)}</span><span class="pick">${scoreText(r.best)}</span></div>
      ${probBar(r.prob)}
      <div class="meta">${formatDayTime(p.start_utc)}${type ? ` · ${type}` : ""}${p.lineup?.status === "confirmed" ? '<span class="tag ok">XI confirmed</span>' : ""}${p.odds ? "" : '<span class="tag">no odds</span>'}${p.draw && p.draw.level === "high" ? '<span class="tag draw">draw likely</span>' : ""}${r.split.length ? '<span class="tag split">split it</span>' : ""}</div>
    </a>`;
  }).join("");
}

function chips(p, side) {
  const active = state.adjustments[adjustmentKey(p)]?.[side] ?? new Set();
  return Object.entries(ADJUSTMENTS).map(([k, a]) =>
    `<button class="chip${active.has(k) ? " on" : ""}" data-side="${side}" data-adjustment="${k}">${a.text}</button>`).join("");
}

const LEVEL_TEXT = { low: "Low", medium: "Medium", high: "High" };
const ACTUAL_DRAWS = { low: "11%", medium: "28%", high: "33%" };

function drawBlock(p) {
  const e = p.draw;
  if (!e) return "";
  const free = e.gap_1_1 <= 0.05;
  return `<section class="sec"><div class="h">Draw risk</div>
    <div class="row"><b class="level ${e.level}">${LEVEL_TEXT[e.level]}</b><span>${pct(e.prob)} chance of a draw</span></div>
    <div class="small">In LaLiga, ${e.level}-level matches end in a draw ${ACTUAL_DRAWS[e.level]} of the time.</div>
    <div class="small">1-1 would give ${num(e.points_1_1.toFixed(2))} pts on average${free
      ? " — practically the same as the recommended pick: if your gut says draw, go for it."
      : ` (${num(e.gap_1_1.toFixed(2))} less than the recommended pick).`}</div>
    <div class="small">${scoreText(compute(p).best) === "0-0"
      ? "Careful: it recommends 0-0, but 0-0 happens less often than expected and 1-1 more. If the gap is small, 1-1 is just as reasonable."
      : "If you pick a draw, 1-1 is better than 0-0: 0-0 happens less often than expected."}</div></section>`;
}

function lineupBlock(p) {
  const a = p.lineup;
  if (!a || a.status === "no data") return "";
  const pitch = pitchBlock(a, p.home, p.away);
  const side = (team, d) => {
    const out = [...d.missing.attack, ...d.missing.defence];
    const absences = d.absences.map((b) => `${esc(b.name)} <span class="small">(${esc(reasonText(b.reason))})</span>`).join(", ");
    return `<div><b>${esc(team)}</b>${d.formation ? ` · ${esc(d.formation)}` : ""}
      ${out.length ? `<div class="small missing">Usual starters not starting: ${out.map(esc).join(", ")}</div>` : ""}
      ${absences ? `<div class="small">Absences: ${absences}</div>` : ""}
      ${d.starters.length && !pitch ? `<div class="small">XI: ${d.starters.map(esc).join(", ")}</div>` : ""}</div>`;
  };
  const tag = a.status === "confirmed" ? '<span class="tag ok">confirmed</span>' : '<span class="tag">predicted</span>';
  return `<section class="sec"><div class="h">Lineups ${tag}</div>${pitch}
    <div class="lineups">${side(p.home, a.home)}${side(p.away, a.away)}</div>
    <div class="small mt">Absences are already priced into the bookmakers' odds, which weigh ${p.goals_source === "market" ? "100%" : pct(1 - p.model_weight)} in the prediction. If you think an absence matters more, use the adjustments.</div></section>`;
}

function trialBlock(p) {
  const e = p.trial;
  if (!e) return "";
  return `<section class="sec"><div class="h">Previous model</div>
    <div class="row"><span>${esc(e.model)}</span><b>${e.score}</b></div>
    <div class="small">≈ ${num(e.expected_points.toFixed(2))} pts on average by its own numbers. For reference: the pick above comes from the bookmakers' 1X2 and over/under 2.5 odds, which predicted exact scores better.</div></section>`;
}

// Pairs pool: a different score for the partner. Same tendency (e.g. 0-4 next to 0-3) always; another tendency
// only when it's almost as good (then the match is flagged "split it").
function partnerBlock(r) {
  const row = (o) => `<div class="row"><span>${scoreText(o.score)}</span><span>≈ ${o.ep.toFixed(2)} pts (−${Math.max(r.ep - o.ep, 0).toFixed(2)})</span></div>`;
  let html = "";
  if (r.partner) {
    html += `<div class="small">Same result, another score:</div>${row(r.partner)}`;
  }
  if (r.split.length) {
    html += `<div class="notice mt">Split it: these other results are almost as good as ${scoreText(r.best)}. One of you picks ${scoreText(r.best)} and the other one of these.</div>${r.split.map(row).join("")}`;
  }
  return html ? `<section class="sec"><div class="h">For your partner</div>${html}</section>` : "";
}

function knockoutBlock(p) {
  const e = p.knockout;
  if (!e || e.type === "league") return "";
  const parts = [`<b>${LABEL[e.type]}</b>`];
  if (e.first_leg) parts.push(`First leg: ${esc(p.away)} ${e.first_leg.split("-")[0]} – ${e.first_leg.split("-")[1]} ${esc(p.home)}`);
  if (withExtraTime(p)) parts.push("Kicktipp scores after extra time and penalties: shootout goals are added (2-2 and 4-3 on penalties = 6-5).");
  else if (p.scored_after === "90") parts.push("Kicktipp scores the result at 90 minutes: a draw counts as a draw, extra time and penalties don't count.");
  const warning = e.warning ? `<div class="notice warn mt">${esc(e.warning)}</div>` : "";
  return `<section class="sec"><div class="notice">${parts.join("<br>")}</div>${warning}</section>`;
}

function form(s) {
  return `<span class="form">${[...s].map((c) => `<span class="${c}">${c}</span>`).join("")}</span>`;
}

// Form (oldest first) with goals scored and conceded per match: last 5 at this venue, last 5 and last 10 overall.
// Tapping a streak opens its matches (result, crest, opponent, home/away, date, score).
// Older JSONs have no "streaks": the old line (last 10 at this venue) and the last 5.
function streaks(pr, venue) {
  if (!pr.streaks) {
    return `<div class="small">Last 10 ${venue}: Scores ${num(pr[`gf_${venue}`])} · Concedes ${num(pr[`ga_${venue}`])}</div>${form(pr.last5)}`;
  }
  return pr.streaks.map((s) => {
    const line = `<span class="sline"><b>${esc(s.label)}</b> <span class="small">Scores ${num(s.gf)} · Concedes ${num(s.ga)}</span></span>${form(s.form)}`;
    const games = gamesList(s.games, state.crests);
    return games ? `<details class="streak"><summary>${line}</summary>${games}</details>` : `<div class="streak">${line}</div>`;
  }).join("");
}

const EU_DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
function europeLine(e) {
  if (!e) return "";
  const when = e.days_before === 0 ? "same day" : e.days_before === 1 ? "1 day before" : `${e.days_before} days before`;
  const day = EU_DAYS[new Date(e.start_utc).getDay()];
  const res = e.score ? ` · ${e.result === "W" ? "won" : e.result === "L" ? "lost" : "drew"} ${esc(e.score)}` : " · not played yet";
  return `<div class="europe small">🇪🇺 ${esc(e.competition)} (${day}, ${when}): ${e.venue === "home" ? "vs" : "at"} ${esc(e.opponent)}${res}</div>`;
}

// `wide`: drawn in the right pane, next to the list (the header keeps the round's title)
function detailView(id, target = app, wide = false) {
  const p = state.data.matches.find((x) => String(x.id) === id);
  if (!p) { location.hash = `#/${state.comp}`; return; }
  const r = compute(p);
  const when = `${COMPS[state.comp].name} · ${formatDayTime(p.start_utc)}${p.matchday ? ` · Matchday ${p.matchday}` : ""}`;
  if (!wide) {
    document.getElementById("title").innerHTML = `<span class="back">‹</span> ${esc(p.home)} – ${esc(p.away)}`;
    document.getElementById("subtitle").textContent = when;
  }
  let gap = "";
  if (scoreText(r.best) !== scoreText(r.mostLikely)) {
    const m = r.m ?? matrixFromJson(p);
    const diff = r.ep - expectedPoints(r.mostLikely, m);
    if (diff >= 0.005) gap = `<div class="small">It beats ${scoreText(r.mostLikely)} by ${diff.toFixed(2)} pts, even though ${scoreText(r.mostLikely)} is more likely</div>`;
  }
  const ph = p.profile.home, pa = p.profile.away;
  target.innerHTML = `${wide ? `<div class="detail-title"><b class="teams">${teamsLine(p.home, p.away, state.crests)}</b><div class="small">${when}</div></div>` : ""}${knockoutBlock(p)}
    <section class="sec"><div class="h">1X2${withExtraTime(p) && ["single", "final"].includes(p.knockout?.type) ? " (who goes through)" : withExtraTime(p) ? " (of the match, extra time included)" : r.m ? " · adjusted" : p.odds ? " · from the odds" : " · from the model"}</div>${probBar(r.prob, true)}
      <div class="meta">${p.odds ? `Odds: ${num(p.odds["1"])} · ${num(p.odds["X"])} · ${num(p.odds["2"])} · ${p.goals_source === "market" ? `goals from the ${(p.goal_markets && p.goal_markets.length ? p.goal_markets : ["over/under 2.5"]).join(" and ")} odds` : `model weight ${num(p.model_weight)}`}` : "No odds: model only"}</div></section>
    <section class="sec"><div class="h">Best for Kicktipp</div>
      <div class="best"><div class="row"><b>${scoreText(r.best)}</b><span>≈ ${r.ep.toFixed(2)} pts on average</span></div>${gap}</div></section>
    ${partnerBlock(r)}
    ${drawBlock(p)}
    ${lineupBlock(p)}
    ${previewBlock(p)}
    <section class="sec"><div class="h">3 most likely scores</div>
      ${r.top3.map((t) => `<div class="score"><span>${scoreText(t.score)}</span><span>${pct(t.p)}</span></div>`).join("")}</section>
    <section class="sec"><div class="h">Profile</div>
      <div class="profile">
        <div><div class="team">${crestImg(p.home, state.crests)}<span><b>${esc(p.home)}</b> at home</span></div>${europeLine(p.europe?.home)}${streaks(ph, "home")}</div>
        <div><div class="team">${crestImg(p.away, state.crests)}<span><b>${esc(p.away)}</b> away</span></div>${europeLine(p.europe?.away)}${streaks(pa, "away")}</div>
      </div></section>
    ${trialBlock(p)}
    <section class="sec"><div class="h">Your adjustments</div>${withExtraTime(p) ? '<div class="small">In knockouts the adjustments change the 90\' goals and extra time and penalties are recomputed.</div>' : ""}
      <div class="small">${esc(p.home)}</div><div class="chips">${chips(p, "home")}</div>
      <div class="small">${esc(p.away)}</div><div class="chips">${chips(p, "away")}</div></section>`;
  target.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    const adj = (state.adjustments[adjustmentKey(p)] ??= { home: new Set(), away: new Set() });
    const set = adj[b.dataset.side];
    set.has(b.dataset.adjustment) ? set.delete(b.dataset.adjustment) : set.add(b.dataset.adjustment);
    render(id);  // on a wide screen the list's pick changes too
  }));
}

// Matrix of the result Kicktipp scores, as in Python: 90' (+ draw adjustment in the Champions League league
// phase), blend with the 90' odds and, if there can be any, extra time and penalties.
function matchMatrix(p, lh, la) {
  let m90 = matrix(lh, la, p.rho);
  if (state.comp === "champions" && p.knockout?.type === "league") m90 = adjustDraws(m90, CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR);
  m90 = blend(m90, implied(p.odds), p.model_weight);
  return withExtraTime(p) ? finalMatrix(m90, lh, la, p.knockout.extra_time) : m90;
}

function matrixFromJson(p) {
  return matchMatrix(p, p.lambda.home, p.lambda.away);
}

// Widths through the CSSOM: the CSP (style-src 'self') blocks inline style attributes.
function applyWidths() {
  app.querySelectorAll("[data-w]").forEach((el) => { el.style.width = `${el.dataset.w}%`; });
}

// GitHub Pages' CDN once kept serving an empty copy of a JSON for hours in some cities (Madrid, Dec 2026).
// A query string that changes every 5 minutes keeps normal caching but never sticks to a broken copy for long;
// if the body still isn't valid JSON, retry once with a unique URL.
const CACHE_WINDOW_MS = 5 * 60 * 1000;

async function fetchJson(file, bust) {
  const r = await fetch(`${file}?v=${bust}`, { cache: "no-cache" });
  if (r.status === 404) return { updated: null, matches: [] };
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  const text = await r.text();
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(text.length ? "invalid data" : "empty data");
  }
}

async function load(comp) {
  if (!state.comps[comp]) {
    const file = COMPS[comp].file;
    try {
      state.comps[comp] = await fetchJson(file, Math.floor(Date.now() / CACHE_WINDOW_MS));
    } catch (e) {
      if (/^HTTP/.test(e.message)) throw e;
      state.comps[comp] = await fetchJson(file, `${Date.now()}-retry`);
    }
  }
  if (!state.crests) { // crests are decoration: without them the page works the same
    try { state.crests = await fetchJson("data/crests.json", Math.floor(Date.now() / CACHE_WINDOW_MS)); } catch { state.crests = {}; }
  }
  return state.comps[comp];
}

// Last tab visited, so reopening the website (or a "#/" link) lands where you were. Storage may be blocked.
const savedComp = () => { try { return localStorage.getItem("comp"); } catch { return null; } };
const saveComp = (c) => { try { localStorage.setItem("comp", c); } catch { /* private mode */ } };

// From 900 px: the round's list on the left and the selected match on the right (docs/superpowers/specs/
// 2026-12-23-desktop-layout-design.md). Below, one column as on the phone.
const WIDE = window.matchMedia("(min-width: 900px)");

function render(id) {
  const matches = state.data.matches ?? [];
  const wide = WIDE.matches && state.comp !== "bar" && matches.length > 0;
  const selected = selectedMatch(id ?? null, matches, wide);
  app.classList.toggle("split", wide);
  if (wide) {
    const keep = app.querySelector(".list-pane")?.scrollTop ?? 0;  // a click in a long list stays where it was
    app.innerHTML = '<div class="list-pane"></div><div class="detail-pane"></div>';
    listView(app.querySelector(".list-pane"), selected);
    detailView(selected, app.querySelector(".detail-pane"), true);
    app.querySelector(".list-pane").scrollTop = keep;
  } else if (selected && state.comp !== "bar") {
    detailView(selected);
  } else {
    listView();
  }
  applyWidths();
}

let navigation = 0; // avoids painting data from a previous tab if the user switches quickly while loading

async function route() {
  const current = ++navigation;
  const { comp, id } = parseRoute(location.hash, COMPS, savedComp());
  state.comp = comp;
  saveComp(comp);
  // the title (and its "‹" in a match) goes back to this tab's list, not to LaLiga
  document.getElementById("title").setAttribute("href", `#/${comp}`);
  document.querySelectorAll(".tab[data-comp]").forEach((t) => t.classList.toggle("on", t.dataset.comp === comp));
  if (!state.comps[comp]) { // not loaded yet: don't leave the previous tab's matches on screen meanwhile
    app.classList.remove("split");
    app.innerHTML = '<div class="empty">Loading…</div>';
    document.getElementById("footer").textContent = "";
  }
  let data;
  try {
    data = await load(comp);
  } catch (e) {
    if (current !== navigation) return;
    document.getElementById("subtitle").textContent = "";
    app.classList.remove("split");
    app.innerHTML = `<div class="empty">Could not load the predictions (${esc(e.message)}). Try again in a few minutes.</div>`;
    return;
  }
  if (current !== navigation) return; // the user is already on another tab
  state.data = data;
  document.getElementById("footer").textContent = state.data.updated
    ? `Updated: ${formatDate(state.data.updated)} · Probabilities, not certainties` : "";
  render(id ? decodeURIComponent(id) : null);
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", route);
WIDE.addEventListener("change", route);
route();
