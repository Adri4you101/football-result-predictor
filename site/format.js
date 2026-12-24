import { t, lang, locale, decimal } from "./i18n.js";

const ZONE = "Europe/Madrid";

export function formatTime(isoUtc) {
  const d = new Date(isoUtc);
  const day = new Intl.DateTimeFormat(locale(), { weekday: "short", timeZone: ZONE }).format(d);
  const time = new Intl.DateTimeFormat(locale(), { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: ZONE }).format(d);
  return `${day} ${time}`;
}

export function formatDate(isoUtc) {
  return new Intl.DateTimeFormat(locale(), { dateStyle: "medium", timeStyle: "short", timeZone: ZONE }).format(new Date(isoUtc));
}

export const pct = (p) => `${Math.round(p * 100)}%`;
export const scoreText = ([a, b]) => `${a}-${b}`;

export function formatDayTime(isoUtc) {
  const d = new Date(isoUtc);
  const date = new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short", timeZone: ZONE }).format(d);
  const [day, time] = formatTime(isoUtc).split(" ");
  return `${day} ${date} ${time}`;
}

// HTML escaping for every text that comes from the data
export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// Match preview (phase X): headline, form, head-to-head, key stats, team news, probability.
// Python writes it in both languages; one saved before the Spanish texts existed is shown in English.
export function previewBlock(p) {
  if (!p.preview) return "";
  const v = lang() === "es" ? { ...p.preview, ...p.preview.es } : p.preview;
  const paragraphs = [...v.form, v.h2h].filter(Boolean).map((t) => `<p>${esc(t)}</p>`).join("");
  const stats = v.stats.length ? `<div class="h mt">${t("key_stats")}</div><ul>${v.stats.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  const news = v.news?.length ? `<div class="h mt">${t("team_news")}</div><ul>${v.news.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  return `<section class="sec"><details class="preview" open>
    <summary class="h">${t("preview")}</summary>
    <p><b>${esc(v.headline)}</b></p>${paragraphs}${stats}${news}
    ${v.probability ? `<p class="small">${esc(v.probability)}</p>` : ""}</details></section>`;
}

// Lineups on a pitch (Flashscore style, no pictures). BSD lists the XI goalkeeper first, then each line from the
// right back / right side, in the order of the formation ("4-3-3" → 1 + 4 + 3 + 3). Home side on top attacking down,
// away side at the bottom attacking up (its lines mirrored, so both right sides face each other as on TV).
export function pitchRows(starters, formation) {
  const lines = String(formation || "").split("-").map(Number);
  if (starters.length !== 11 || lines.some((n) => !Number.isInteger(n) || n < 1)
      || lines.reduce((a, b) => a + b, 0) !== 10) return null;
  const rows = [[starters[0]]];
  let i = 1;
  for (const n of lines) { rows.push(starters.slice(i, i + n)); i += n; }
  return rows;
}

function surname(name) {
  const parts = String(name).trim().split(/\s+/);
  return parts.length > 1 && /\.$/.test(parts[0]) ? parts.slice(1).join(" ") : String(name);
}

export function pitchBlock(lineup, home, away) {
  if (!pitchRows(lineup.home?.starters || [], lineup.home?.formation)
      || !pitchRows(lineup.away?.starters || [], lineup.away?.formation)) return "";
  // each player keeps its shirt number (if BSD sends it) through the row split and the mirroring
  const tagged = (d) => d.starters.map((name, i) => ({ name, num: (d.numbers || [])[i] }));
  const h = pitchRows(tagged(lineup.home), lineup.home.formation);
  const a = pitchRows(tagged(lineup.away), lineup.away.formation);
  const player = (p, side) => `<div class="pl"><span class="dot ${side}">${Number.isInteger(p.num) ? p.num : ""}</span><span class="pn">${esc(surname(p.name))}</span></div>`;
  const row = (players, side) => `<div class="prow">${players.map((p) => player(p, side)).join("")}</div>`;
  const label = (team, f, side) => `<div class="plabel ${side}">${esc(team)} · ${esc(f)}</div>`;
  return `<div class="pitch">
    ${label(home, lineup.home.formation, "home")}
    <div class="half h-top">${h.map((r) => row(r, "home")).join("")}</div>
    <div class="half h-bottom">${[...a].reverse().map((r) => row([...r].reverse(), "away")).join("")}</div>
    ${label(away, lineup.away.formation, "away")}
  </div>`;
}

// "injury (Muscle Injury)" → "muscle injury"; "suspension (…)" → "suspended"; the rest as it is (same as Python,
// which also sends the Spanish text)
export function reasonText(r, es) {
  if (lang() === "es" && es) return es;
  const m = /^injury \((.*)\)$/.exec(String(r));
  if (m) return m[1].toLowerCase();
  return /^suspension|^red card suspension$/.test(String(r)) ? "suspended" : String(r);
}

// Which tab a hash opens: #/<comp> or #/<comp>/p/<id> (old #/p/<id> = LaLiga). With no tab in the hash
// (opening the website, or a "#/" link) the last tab visited, if it still exists, else LaLiga.
export function parseRoute(hash, comps, saved) {
  const parts = hash.replace(/^#\/?/, "").split("/");
  const fallback = parts[0] === "p" ? "laliga" : comps[saved] ? saved : "laliga";
  const comp = comps[parts[0]] ? parts[0] : fallback;
  const id = parts[0] === "p" ? parts[1] : parts[1] === "p" ? parts[2] : null;
  return { comp, id: id ?? null };
}

// Match shown in the detail: on a wide screen (list and match side by side) there's always one, the URL's if it
// exists, else the first; on a phone only the URL's.
export function selectedMatch(id, matches, wide) {
  if (!wide) return id ?? null;
  if (id !== null && id !== undefined && matches.some((m) => String(m.id) === String(id))) return String(id);
  return matches.length ? String(matches[0].id) : null;
}

// A team's crest (site/data/crests/, saved by `frp/crests.py`) or an empty slot of the same size, so rows line up.
export function crestImg(name, crests) {
  const src = crests?.[name];
  return typeof src === "string" && /^data\/crests\/\d+\.png$/.test(src)
    ? `<img class="crest" src="${src}" alt="" loading="lazy">` : '<span class="crest none"></span>';
}

// A streak's matches, most recent first: result, crest, opponent, "Home/Away · 14 Dec" and the score (team's side).
export function gamesList(games, crests) {
  if (!games?.length) return "";
  const day = (iso) => iso ? new Intl.DateTimeFormat(locale(), { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(`${iso}T12:00:00Z`)) : "";
  const rows = [...games].reverse().map((g) => {
    const [a, b] = g.score.split("-").map(Number);
    const r = a > b ? "W" : a === b ? "D" : "L";
    const when = [g.venue === "H" ? t("home") : t("away"), day(g.date)].filter(Boolean).join(" · ");
    return `<li><span class="res ${r}">${t(`result_${r}`)}</span>${crestImg(g.opponent, crests)}<span class="opp"><span class="name">${esc(g.opponent)}</span><span class="when">${when}</span></span><span class="sc">${esc(g.score)}</span></li>`;
  });
  return `<ul class="games">${rows.join("")}</ul>`;
}

// Usual short names for the narrow match list (the detail keeps the full ones).
const SHORT = { "Atlético de Madrid": "Atlético", "Rayo Vallecano": "Rayo", "Deportivo de La Coruña": "Deportivo",
  "Racing de Santander": "Racing", "Nott'm Forest": "Forest", "Crystal Palace": "Palace" };

// "[crest] Home – [crest] Away" on one line for the match list, the detail title and the bar cards; 🇪🇺 = European
// match that week. A name that still doesn't fit ends in "…".
export function teamsLine(home, away, crests, europe = {}, short = false) {
  const team = (name, eu) => {
    const shown = short && SHORT[name] ? SHORT[name] : name;
    const title = shown !== name ? ` title="${esc(name)}"` : "";
    return `<span class="tm"${title}>${crestImg(name, crests)}<span class="nm">${esc(shown)}${eu ? " 🇪🇺" : ""}</span></span>`;
  };
  return `${team(home, europe.home)}<span class="sep">–</span>${team(away, europe.away)}`;
}

// Results tab: the verdict of a finished match (frp/results.py): exact, hit, unlucky, wrong, tight or miss.
const VERDICTS = ["exact", "hit", "unlucky", "wrong", "tight", "miss"];
export function verdictTag(v) {
  return VERDICTS.includes(v) ? `<span class="tag v-${v}">${t(`verdict_${v}`)}</span>` : "";
}

export const verdictNote = (v) => (VERDICTS.includes(v) ? t(`verdict_note_${v}`) : "");

// Match stats as two-sided bars (home left, away right), in a fixed order; a stat that isn't two numbers is skipped.
const STAT_ORDER = ["xg", "shots", "on_target", "corners", "possession"];
export function statRows(stats) {
  if (!stats) return "";
  const show = (k, v) => (k === "xg" ? decimal(v.toFixed(1)) : k === "possession" ? `${Math.round(v)}%` : String(v));
  return STAT_ORDER.filter((k) => Array.isArray(stats[k]) && stats[k].every((v) => typeof v === "number" && Number.isFinite(v)))
    .map((k) => {
      const [h, a] = stats[k];
      const wh = h + a > 0 ? (h / (h + a)) * 100 : 50;
      return `<div class="srow"><div class="sl">${t(`stat_${k}`)}</div><div class="sline"><span class="sv">${show(k, h)}</span>`
        + `<div class="sbar"><div class="sh" data-w="${wh}"></div><div class="sa" data-w="${100 - wh}"></div></div>`
        + `<span class="sv">${show(k, a)}</span></div></div>`;
    }).join("");
}

// Results tab: "You 1-1 +3 · Model 1-2 +0 · Result 0-0" with whichever picks the match has (Adrián's only for played
// matches). Points are numbers from our own data; anything else is left out.
export function pickLine(m) {
  const pts = (n) => (Number.isInteger(n) ? ` <span class="pt p${n}">+${n}</span>` : "");
  const parts = [];
  if (m.mine) parts.push(`${t("you")} <b>${esc(m.mine)}</b>${pts(m.mine_points)}`);
  if (m.pick) parts.push(`${t("model")} <b>${esc(m.pick)}</b>${pts(m.points)}`);
  parts.push(`${t("result")} <b>${esc(m.result)}</b>`);
  return parts.join(" · ");
}

// Results tab: the pool's double-points matches (their points already count twice in the JSON).
export const doubleTag = (m) => (m.double === true ? `<span class="tag x2" title="${t("double_points")}">×2</span>` : "");

// Match preview: the pool rivals' likely picks (frp/rivals.py), with a mark where their top pick is our best one.
export function rivalsBlock(rivals, best) {
  if (!rivals?.length) return "";
  const row = (r) => {
    const [top, ...rest] = r.picks;
    const same = top.score === best ? ` <span class="tag same">${t("same_as_ours")}</span>` : "";
    const alt = rest.map((p) => ` · ${esc(p.score)} ${pct(p.share)}`).join("");
    return `<div class="score"><span>${esc(r.name)}</span><span><b>${esc(top.score)}</b> ${pct(top.share)}${alt}${same}</span></div>`;
  };
  return `<section class="sec"><div class="h">${t("rivals_title")}</div>${rivals.filter((r) => r.picks?.length).map(row).join("")}
    <div class="small">${t("rivals_note")}</div></section>`;
}
