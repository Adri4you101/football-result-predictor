const ZONE = "Europe/Madrid";
const LOCALE = "en-GB";

export function formatTime(isoUtc) {
  const d = new Date(isoUtc);
  const day = new Intl.DateTimeFormat(LOCALE, { weekday: "short", timeZone: ZONE }).format(d);
  const time = new Intl.DateTimeFormat(LOCALE, { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: ZONE }).format(d);
  return `${day} ${time}`;
}

export function formatDate(isoUtc) {
  return new Intl.DateTimeFormat(LOCALE, { dateStyle: "medium", timeStyle: "short", timeZone: ZONE }).format(new Date(isoUtc));
}

export const pct = (p) => `${Math.round(p * 100)}%`;
export const scoreText = ([a, b]) => `${a}-${b}`;

export function formatDayTime(isoUtc) {
  const d = new Date(isoUtc);
  const date = new Intl.DateTimeFormat(LOCALE, { day: "numeric", month: "short", timeZone: ZONE }).format(d);
  const [day, time] = formatTime(isoUtc).split(" ");
  return `${day} ${date} ${time}`;
}

// HTML escaping for every text that comes from the data
export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// Match preview (phase X): headline, form, head-to-head, key stats, team news, probability
export function previewBlock(p) {
  const v = p.preview;
  if (!v) return "";
  const paragraphs = [...v.form, v.h2h].filter(Boolean).map((t) => `<p>${esc(t)}</p>`).join("");
  const stats = v.stats.length ? `<div class="h mt">Key stats</div><ul>${v.stats.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  const news = v.news?.length ? `<div class="h mt">Team news</div><ul>${v.news.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  return `<section class="sec"><details class="preview" open>
    <summary class="h">Match preview</summary>
    <p><b>${esc(v.headline)}</b></p>${paragraphs}${stats}${news}
    ${v.probability ? `<p class="small">${esc(v.probability)}</p>` : ""}</details></section>`;
}
