import { matrix, finalMatrix, blend, expectedPoints, adjustDraws } from "./calc.js";
import { formatDayTime, formatDate, scoreText, pct, esc, previewBlock, pitchBlock, reasonText, parseRoute, selectedMatch, gamesList, crestImg, teamsLine, verdictTag, verdictNote, statRows, pickLine, doubleTag, rivalsBlock } from "./format.js";
import { t, lang, setLang, locale, dataText, decimal } from "./i18n.js";

const COMPS = {
  laliga: { name: "LaLiga", file: "data/laliga.json" },
  champions: { name: "Champions", file: "data/champions.json" },
  copa: { name: "Copa", file: "data/copa.json" },
  bar: { file: "data/bar.json" },
  results: { file: "data/results.json" },
  // One-off: Premier League Boxing Day matchday (pool round). The tab disappears by itself after the last match.
  premier: { name: "Premier", file: "data/premier.json", until: "2026-12-28T00:00:00Z" },
};
const expired = (c) => c.until && Date.now() >= Date.parse(c.until);
for (const [key, c] of Object.entries(COMPS)) {
  if (expired(c)) delete COMPS[key];
  else document.querySelector(`.tab[data-comp="${key}"]`)?.removeAttribute("hidden");
}

const app = document.getElementById("app");
const state = { comps: {}, comp: "laliga", data: null, crests: null };

// There can be extra time (and penalties): Kicktipp scores the final result.
const withExtraTime = (p) => p.knockout?.extra_time !== null && p.knockout?.extra_time !== undefined;
// Mirror of frp.model.knockout: in the Champions League league phase, 90' draws are multiplied by 0.6.
const CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR = 0.6;


const parse = (s) => s.split("-").map(Number);
const num = (v) => (v == null ? "–" : decimal(v));

function implied(c) {
  if (!c) return null;
  const inv = [1 / c["1"], 1 / c["X"], 1 / c["2"]];
  const t = inv[0] + inv[1] + inv[2];
  return inv.map((v) => v / t);
}

// What the website shows of a match: the JSON's numbers. (The manual adjustment buttons were removed on 2026-12-23:
// the odds already move with absences, rotations and what's at stake, and are refreshed when the XI is confirmed.)
function compute(p) {
  return { prob: [p.prob["1"], p.prob["X"], p.prob["2"]], top3: p.top3.map((t) => ({ score: parse(t.score), p: t.p })),
    best: parse(p.best.score), ep: p.best.expected_points, mostLikely: parse(p.best.most_likely),
    split: (p.split ?? []).map((o) => ({ score: parse(o.score), ep: o.expected_points })),
    partner: p.partner ? { score: parse(p.partner.score), ep: p.partner.expected_points } : null };
}

const probBar = (prob, large = false) => `
  <div class="bar${large ? " large" : ""}"><div class="b1" data-w="${prob[0] * 100}"></div><div class="bx" data-w="${prob[1] * 100}"></div><div class="b2" data-w="${prob[2] * 100}"></div></div>
  <div class="pct"><span>1 · ${pct(prob[0])}</span><span>X · ${pct(prob[1])}</span><span>2 · ${pct(prob[2])}</span></div>`;


const roundLabel = (type) => (type && type !== "league" ? t(`ko_${type}`) : "");

const shortDate = (iso) => new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Madrid" }).format(new Date(`${iso}T12:00:00Z`));

const listTitle = () => (state.comp === "bar" ? t("bar_pool") : state.comp === "results" ? t("results_title")
  : t("matchday_title", { comp: COMPS[state.comp].name }));

function barView() {
  const d = state.data;
  document.getElementById("title").textContent = listTitle();
  if (!d.bets) {
    document.getElementById("subtitle").textContent = "";
    app.innerHTML = `<div class="empty">${t("empty_bar")}</div>`;
    return;
  }
  document.getElementById("subtitle").textContent = `${shortDate(d.weekend.saturday)} ${t("and")} ${shortDate(d.weekend.sunday)}`;
  const cards = d.bets.map((a) => {
    const p = a.match;
    const what = a.type === "exact" ? t("exact_score") : "1X2";
    const body = a.pick === null
      ? `<div class="small">${esc(a.warning ? dataText(a.warning) : t("no_match"))}</div>`
      : `<div class="row"><span class="teams">${teamsLine(p.home, p.away, state.crests)}</span><span class="pick">${esc(a.pick)}</span></div>
         <div class="meta">${formatDayTime(p.start_utc)} · ${what} · ${t("chance_right", { p: pct(a.prob) })}</div>
         ${a.prob_1x2 ? probBar([a.prob_1x2["1"], a.prob_1x2["X"], a.prob_1x2["2"]]) : ""}
         ${a.type === "1X2" ? `<div class="small">${t("bar_rule")}</div>` : ""}
         ${a.historical_accuracy ? `<div class="small">${t("bar_accuracy", { n: a.historical_accuracy.n, rule: pct(a.historical_accuracy.model), home: pct(a.historical_accuracy.always_home) })}</div>` : ""}`;
    const link = a.type === "exact" && p?.id != null
      ? `<a class="more" href="#/laliga/p/${encodeURIComponent(p.id)}">${t("bar_link")}</a>` : "";
    return `<section class="sec"><div class="h">${esc(a.team)}</div>${body}${link}</section>`;
  }).join("");
  const joint = d.joint_prob === null ? "—"
    : d.joint_prob < 0.01 ? `${num((d.joint_prob * 100).toFixed(2))}%` : pct(d.joint_prob);
  app.innerHTML = `${cards}
    <section class="sec"><div class="h">${t("bar_joint")}</div>
      <div class="row"><b>${joint}</b><span class="small">${t("bar_joint_note")}</span></div>
      <div class="small">${t("bar_joint_how")}</div></section>`;
}

function listView(target = app, selected = null) {
  if (state.comp === "bar") return barView();  // the bar tab has no detail view
  document.getElementById("title").textContent = listTitle();
  const ps = state.data.matches;
  document.getElementById("subtitle").textContent = ps.length ? t(ps.length === 1 ? "match_one" : "match_many", { n: ps.length }) : t("no_upcoming");
  if (!ps.length) {
    target.innerHTML = `<div class="empty">${t(`empty_${state.comp}`)}<br>${t("updated_daily")}</div>`;
    return;
  }
  target.innerHTML = ps.map((p) => {
    const r = compute(p);
    const type = roundLabel(p.knockout?.type);
    return `<a class="match${String(p.id) === selected ? " on" : ""}" href="#/${state.comp}/p/${encodeURIComponent(p.id)}">
      <div class="row"><span class="teams">${teamsLine(p.home, p.away, state.crests, p.europe ?? {}, true)}</span><span class="pick">${scoreText(r.best)}</span></div>
      ${probBar(r.prob)}
      <div class="meta">${formatDayTime(p.start_utc)}${type ? ` · ${type}` : ""}${p.lineup?.status === "confirmed" ? `<span class="tag ok">${t("tag_xi")}</span>` : ""}${p.odds ? "" : `<span class="tag">${t("tag_no_odds")}</span>`}${p.draw && p.draw.level === "high" ? `<span class="tag draw">${t("tag_draw")}</span>` : ""}${r.split.length ? `<span class="tag split">${t("tag_split")}</span>` : ""}</div>
    </a>`;
  }).join("");
}

const ACTUAL_DRAWS = { low: "11%", medium: "28%", high: "33%" };

function drawBlock(p) {
  const e = p.draw;
  if (!e) return "";
  const free = e.gap_1_1 <= 0.05;
  return `<section class="sec"><div class="h">${t("draw_risk")}</div>
    <div class="row"><b class="level ${e.level}">${t(`level_${e.level}`)}</b><span>${t("draw_chance", { p: pct(e.prob) })}</span></div>
    <div class="small">${t(`draw_freq_${e.level}`, { p: ACTUAL_DRAWS[e.level] })}</div>
    <div class="small">${t(free ? "draw_free" : "draw_cost", { pts: num(e.points_1_1.toFixed(2)), gap: num(e.gap_1_1.toFixed(2)) })}</div>
    <div class="small">${scoreText(compute(p).best) === "0-0" ? t("draw_00") : t("draw_11")}</div></section>`;
}

function lineupBlock(p) {
  const a = p.lineup;
  if (!a || a.status === "no data") return "";
  const pitch = pitchBlock(a, p.home, p.away);
  const side = (team, d) => {
    const out = [...d.missing.attack, ...d.missing.defence];
    const absences = d.absences.map((b) => `${esc(b.name)} <span class="small">(${esc(reasonText(b.reason, b.reason_es))})</span>`).join(", ");
    return `<div><b>${esc(team)}</b>${d.formation ? ` · ${esc(d.formation)}` : ""}
      ${out.length ? `<div class="small missing">${t("not_starting", { names: out.map(esc).join(", ") })}</div>` : ""}
      ${absences ? `<div class="small">${t("absences", { names: absences })}</div>` : ""}
      ${d.starters.length && !pitch ? `<div class="small">${t("xi", { names: d.starters.map(esc).join(", ") })}</div>` : ""}</div>`;
  };
  const tag = a.status === "confirmed" ? `<span class="tag ok">${t("confirmed")}</span>` : `<span class="tag">${t("predicted")}</span>`;
  return `<section class="sec"><div class="h">${t("lineups")} ${tag}</div>${pitch}
    <div class="lineups">${side(p.home, a.home)}${side(p.away, a.away)}</div>
    <div class="small mt">${t("lineups_note", { p: p.goals_source === "market" ? "100%" : pct(1 - p.model_weight) })}</div></section>`;
}

function trialBlock(p) {
  const e = p.trial;
  if (!e) return "";
  return `<section class="sec"><div class="h">${t("previous_model")}</div>
    <div class="row"><span>${esc(dataText(e.model))}</span><b>${e.score}</b></div>
    <div class="small">${t("previous_model_note", { pts: num(e.expected_points.toFixed(2)) })}</div></section>`;
}

// Pairs pool: a different score for the partner. Same tendency (e.g. 0-4 next to 0-3) always; another tendency
// only when it's almost as good (then the match is flagged "split it").
function partnerBlock(r) {
  const row = (o) => `<div class="row"><span>${scoreText(o.score)}</span><span>≈ ${num(o.ep.toFixed(2))} pts (−${num(Math.max(r.ep - o.ep, 0).toFixed(2))})</span></div>`;
  let html = "";
  if (r.partner) {
    html += `<div class="small">${t("partner_same")}</div>${row(r.partner)}`;
  }
  if (r.split.length) {
    html += `<div class="notice mt">${t("partner_split", { score: scoreText(r.best) })}</div>${r.split.map(row).join("")}`;
  }
  return html ? `<section class="sec"><div class="h">${t("partner")}</div>${html}</section>` : "";
}

function knockoutBlock(p) {
  const e = p.knockout;
  if (!e || e.type === "league") return "";
  const parts = [`<b>${roundLabel(e.type)}</b>`];
  if (e.first_leg) parts.push(t("first_leg_result", { result: `${esc(p.away)} ${e.first_leg.split("-")[0]} – ${e.first_leg.split("-")[1]} ${esc(p.home)}` }));
  if (withExtraTime(p)) parts.push(t("ko_extra_time"));
  else if (p.scored_after === "90") parts.push(t("ko_90"));
  const warning = e.warning ? `<div class="notice warn mt">${esc(dataText(e.warning))}</div>` : "";
  return `<section class="sec"><div class="notice">${parts.join("<br>")}</div>${warning}</section>`;
}

function form(s) {
  return `<span class="form">${[...s].map((c) => `<span class="${c}">${t(`result_${c}`)}</span>`).join("")}</span>`;
}

// Form (oldest first) with goals scored and conceded per match: last 5 at this venue, last 5 and last 10 overall.
// Tapping a streak opens its matches (result, crest, opponent, home/away, date, score).
const goalsLine = (gf, ga) => t("goals_line", { gf: num(gf), ga: num(ga) });
const streakLabel = (label) => t(label.toLowerCase().replaceAll(" ", "_"));  // "Last 5 home" → last_5_home
// Older JSONs have no "streaks": the old line (last 10 at this venue) and the last 5.
function streaks(pr, venue) {
  if (!pr.streaks) {
    return `<div class="small">${t(`last_10_${venue}`)}: ${goalsLine(pr[`gf_${venue}`], pr[`ga_${venue}`])}</div>${form(pr.last5)}`;
  }
  return pr.streaks.map((s) => {
    const line = `<span class="sline"><b>${esc(streakLabel(s.label))}</b> <span class="small">${goalsLine(s.gf, s.ga)}</span></span>${form(s.form)}`;
    const games = gamesList(s.games, state.crests);
    return games ? `<details class="streak"><summary>${line}</summary>${games}</details>` : `<div class="streak">${line}</div>`;
  }).join("");
}

function europeLine(e) {
  if (!e) return "";
  const when = e.days_before === 0 ? t("same_day") : e.days_before === 1 ? t("day_before") : t("days_before", { n: e.days_before });
  const day = formatDayTime(e.start_utc).split(" ")[0];
  const res = e.score ? ` · ${t(`eu_${e.result}`)} ${esc(lang() === "es" ? e.score.replace("pens", "pen.") : e.score)}` : ` · ${t("eu_pending")}`;
  return `<div class="europe small">🇪🇺 ${esc(e.competition)} (${day}, ${when}): ${t(`eu_${e.venue}`, { team: esc(e.opponent) })}${res}</div>`;
}

// `wide`: drawn in the right pane, next to the list (the header keeps the round's title)
function detailView(id, target = app, wide = false) {
  const p = state.data.matches.find((x) => String(x.id) === id);
  if (!p) { location.hash = `#/${state.comp}`; return; }
  const r = compute(p);
  const when = `${COMPS[state.comp].name} · ${formatDayTime(p.start_utc)}${p.matchday ? ` · ${t("matchday_n", { n: p.matchday })}` : ""}`;
  if (!wide) {
    document.getElementById("title").innerHTML = `<span class="back">‹</span> ${esc(p.home)} – ${esc(p.away)}`;
    document.getElementById("subtitle").textContent = when;
  }
  let gap = "";
  if (scoreText(r.best) !== scoreText(r.mostLikely)) {
    const m = matrixFromJson(p);
    const diff = r.ep - expectedPoints(r.mostLikely, m);
    if (diff >= 0.005) gap = `<div class="small">${t("beats", { score: scoreText(r.mostLikely), pts: num(diff.toFixed(2)) })}</div>`;
  }
  const ph = p.profile.home, pa = p.profile.away;
  target.innerHTML = `${wide ? `<div class="detail-title"><b class="teams">${teamsLine(p.home, p.away, state.crests)}</b><div class="small">${when}</div></div>` : ""}${knockoutBlock(p)}
    <section class="sec"><div class="h">1X2${withExtraTime(p) && ["single", "final"].includes(p.knockout?.type) ? t("who_goes_through") : withExtraTime(p) ? t("extra_time_included") : p.odds ? t("from_odds") : t("from_model")}</div>${probBar(r.prob, true)}
      <div class="meta">${p.odds ? `${t("odds", { odds: `${num(p.odds["1"])} · ${num(p.odds["X"])} · ${num(p.odds["2"])}` })} · ${p.goals_source === "market" ? t("goals_from", { markets: (p.goal_markets?.length ? p.goal_markets : ["over/under 2.5"]).map((g) => esc(dataText(g))).join(` ${t("and")} `) }) : t("model_weight", { w: num(p.model_weight) })}` : t("model_only")}</div></section>
    <section class="sec"><div class="h">${t("best_kicktipp")}</div>
      <div class="best"><div class="row"><b>${scoreText(r.best)}</b><span>${t("pts_avg", { pts: num(r.ep.toFixed(2)) })}</span></div>${gap}</div></section>
    ${partnerBlock(r)}
    ${rivalsBlock(p.rivals, scoreText(r.best))}
    ${drawBlock(p)}
    ${lineupBlock(p)}
    ${previewBlock(p)}
    <section class="sec"><div class="h">${t("top3")}</div>
      ${r.top3.map((t) => `<div class="score"><span>${scoreText(t.score)}</span><span>${pct(t.p)}</span></div>`).join("")}</section>
    <section class="sec"><div class="h">${t("profile")}</div>
      <div class="profile">
        <div><div class="team">${crestImg(p.home, state.crests)}<span>${t("team_home", { team: `<b>${esc(p.home)}</b>` })}</span></div>${europeLine(p.europe?.home)}${streaks(ph, "home")}</div>
        <div><div class="team">${crestImg(p.away, state.crests)}<span>${t("team_away", { team: `<b>${esc(p.away)}</b>` })}</span></div>${europeLine(p.europe?.away)}${streaks(pa, "away")}</div>
      </div></section>
    ${trialBlock(p)}`;
}

// Matrix of the result Kicktipp scores, as in Python: 90' (+ draw adjustment in the Champions League league
// phase), blend with the 90' odds and, if there can be any, extra time and penalties.
function matchMatrix(p, lh, la) {
  let m90 = matrix(lh, la, p.rho);
  if (state.comp === "champions" && p.knockout?.type === "league") m90 = adjustDraws(m90, CHAMPIONS_LEAGUE_PHASE_DRAW_FACTOR);
  m90 = blend(m90, implied(p.odds), p.model_weight);
  if (p.draw_factor) m90 = adjustDraws(m90, p.draw_factor);  // drift alarm's correction (frp/drift.py), as in Python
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

// Choices kept on the device: the last tab visited, the language and the theme. Storage may be blocked.
const saved = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const save = (key, value) => { try { localStorage.setItem(key, value); } catch { /* private mode */ } };

// Last tab visited, so reopening the website (or a "#/" link) lands where you were
const savedComp = () => saved("comp");
const saveComp = (c) => save("comp", c);

// From 900 px: the round's list on the left and the selected match on the right (docs/superpowers/specs/
// 2026-12-23-desktop-layout-design.md). Below, one column as on the phone.
const WIDE = window.matchMedia("(min-width: 900px)");

// Results tab (frp/results.py): rounds of finished matches, our pick frozen at kick-off against the result.
const resultKey = (m) => `${m.competition}:${m.id}`;
const resultMatches = () => (state.data.rounds ?? []).flatMap((r) => r.matches);
const dayMonth = (iso) => new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(`${iso}T12:00:00Z`));
const resultsRoundLabel = (r) => `${r.competition} · ${r.round != null ? t("matchday_n", { n: r.round }) : t("week_of", { date: dayMonth(r.date) })}`;
const pointsBadge = (n) => `<span class="ptsb p${n}">+${n}</span>`;

// Rounds the user opened (kept across re-renders); the newest one starts open.
const openRounds = new Set();
let roundsInitialised = false;

function resultsList(target = app, selected = null) {
  document.getElementById("title").textContent = t("results_title");
  const s = state.data.season;
  const model = s?.model ?? (s?.matches ? s : null);  // results.json from before Adrián's picks: the model's only
  const sub = [];
  if (s?.mine?.matches) sub.push(t("season_mine", { pts: s.mine.points, n: s.mine.matches, avg: decimal(s.mine.per_match) }));
  if (model?.matches) sub.push(t("season_model", { pts: model.points, n: model.matches, avg: decimal(model.per_match) }));
  document.getElementById("subtitle").textContent = sub.join(" · ");
  const rounds = state.data.rounds ?? [];
  if (!rounds.length) {
    target.innerHTML = `<div class="empty">${t("empty_results")}<br>${t("updated_daily")}</div>`;
    return;
  }
  if (!roundsInitialised) { openRounds.add(rounds[0].key); roundsInitialised = true; }
  const both = s?.both?.matches
    ? `<div class="both-line">${t("season_both", { n: s.both.matches, mine: s.both.mine_points, model: s.both.model_points })}</div>` : "";
  target.innerHTML = both + rounds.map((r) => {
    const hasMine = r.matches.some((m) => m.mine), nModel = r.matches.filter((m) => m.pick).length, hasModel = nModel > 0;
    const pts = hasMine && hasModel ? (nModel < r.matches.length
      ? t("round_points_partial", { mine: r.mine_points, model: r.model_points, n: nModel, total: r.matches.length })
      : t("round_points", { mine: r.mine_points, model: r.model_points }))
      : hasMine ? t("round_points_mine", { mine: r.mine_points }) : t("points_n", { n: r.model_points ?? r.points });
    const open = openRounds.has(r.key) || r.matches.some((m) => resultKey(m) === selected);
    const rows = r.matches.map((m) => `<a class="match${resultKey(m) === selected ? " on" : ""}" href="#/results/p/${encodeURIComponent(resultKey(m))}">
      <div class="row"><span class="teams">${teamsLine(m.home, m.away, state.crests, {}, true)}</span>${doubleTag(m)}${verdictTag(m.verdict)}</div>
      <div class="meta">${pickLine(m)}</div></a>`).join("");
    return `<details class="round" data-key="${esc(r.key)}"${open ? " open" : ""}><summary class="round-h"><span>${esc(resultsRoundLabel(r))}</span><span>${esc(pts)}</span></summary>${rows}</details>`;
  }).join("");
  target.querySelectorAll("details.round").forEach((d) => d.addEventListener("toggle", () => {
    if (d.open) openRounds.add(d.dataset.key); else openRounds.delete(d.dataset.key);
  }));
}

function resultsDetail(id, target = app, wide = false) {
  const m = resultMatches().find((x) => resultKey(x) === id);
  if (!m) { location.hash = "#/results"; return; }
  const when = `${esc(m.competition)} · ${formatDayTime(m.start_utc)}`;
  if (!wide) {
    document.getElementById("title").innerHTML = `<span class="back">‹</span> ${esc(m.home)} – ${esc(m.away)}`;
    document.getElementById("subtitle").innerHTML = when;
  }
  const cell = (label, score, pts) => `<div><div class="small">${label}</div><b>${esc(score)}</b>${pts != null ? pointsBadge(pts) : ""}</div>`;
  target.innerHTML = `${wide ? `<div class="detail-title"><b class="teams">${teamsLine(m.home, m.away, state.crests)}</b><div class="small">${when}</div></div>` : ""}
    <section class="sec"><div class="res-score">${m.mine ? cell(t("your_pick"), m.mine, m.mine_points) : ""}${
      m.pick ? cell(t("model"), m.pick, m.points) : ""}${cell(t("result"), m.result, null)}</div>
      ${m.double ? `<div class="mt">${doubleTag(m)} <span class="small">${t("double_points")}</span></div>` : ""}
      ${m.pick ? `<div class="mt">${verdictTag(m.verdict)} <span class="small">${verdictNote(m.verdict)}</span></div>`
        : `<div class="small mt">${t("no_model")}</div>`}</section>
    ${m.p ? `<section class="sec"><div class="h">${t("our_1x2")}</div>${probBar(m.p)}</section>` : ""}
    ${m.stats ? `<section class="sec"><div class="h">${t("stats")}</div><div class="stats-head"><span>${esc(m.home)}</span><span>${esc(m.away)}</span></div>${statRows(m.stats)}</section>` : ""}`;
}

function render(id) {
  if (state.comp === "results") return renderResults(id);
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

function renderResults(id) {
  const items = resultMatches().map((m) => ({ id: resultKey(m) }));
  const wide = WIDE.matches && items.length > 0;
  const selected = selectedMatch(id ?? null, items, wide);
  app.classList.toggle("split", wide);
  if (wide) {
    const keep = app.querySelector(".list-pane")?.scrollTop ?? 0;
    app.innerHTML = '<div class="list-pane"></div><div class="detail-pane"></div>';
    resultsList(app.querySelector(".list-pane"), selected);
    resultsDetail(selected, app.querySelector(".detail-pane"), true);
    app.querySelector(".list-pane").scrollTop = keep;
  } else if (selected) {
    resultsDetail(selected);
  } else {
    resultsList();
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
    document.getElementById("title").textContent = listTitle();
    document.getElementById("subtitle").textContent = t("loading");
    app.innerHTML = `<div class="empty">${t("loading")}</div>`;
    document.getElementById("footer").textContent = "";
  }
  let data;
  try {
    data = await load(comp);
  } catch (e) {
    if (current !== navigation) return;
    document.getElementById("subtitle").textContent = "";
    app.classList.remove("split");
    app.innerHTML = `<div class="empty">${t("load_error", { error: esc(dataText(e.message)) })}</div>`;
    return;
  }
  if (current !== navigation) return; // the user is already on another tab
  state.data = data;
  document.getElementById("footer").textContent = state.data.updated
    ? t("footer", { date: formatDate(state.data.updated) }) : "";
  render(id ? decodeURIComponent(id) : null);
  window.scrollTo(0, 0);
}

// The two header buttons. Each one shows what it switches to; site/theme.js applies the saved choices on opening.
const root = document.documentElement;
const langButton = document.getElementById("lang");
const themeButton = document.getElementById("theme");

function paintHeader() {
  document.title = t("page_title");
  document.getElementById("tabs").setAttribute("aria-label", t("competitions"));
  document.querySelector('.tab[data-comp="results"]').textContent = t("tab_results");
  const dark = root.dataset.theme === "dark";
  langButton.textContent = t("other_lang");
  themeButton.textContent = dark ? "☀️" : "🌙";
  for (const [button, text] of [[langButton, t("to_other_lang")], [themeButton, t(dark ? "to_light" : "to_dark")]]) {
    button.title = text;
    button.setAttribute("aria-label", text);
  }
}

langButton.addEventListener("click", () => {
  setLang(lang() === "es" ? "en" : "es");
  root.lang = lang();
  save("lang", lang());
  paintHeader();
  route();
});
themeButton.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  save("theme", root.dataset.theme);
  paintHeader();
});

window.addEventListener("hashchange", route);
WIDE.addEventListener("change", route);
setLang(root.lang);
paintHeader();
route();
