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
