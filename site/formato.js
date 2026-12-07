const ZONA = "Europe/Madrid";

export function formatoHora(isoUtc) {
  const d = new Date(isoUtc);
  const dia = new Intl.DateTimeFormat("es-ES", { weekday: "short", timeZone: ZONA }).format(d).replace(".", "");
  const hora = new Intl.DateTimeFormat("es-ES", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: ZONA }).format(d);
  return `${dia} ${hora}`;
}

export function formatoFecha(isoUtc) {
  return new Intl.DateTimeFormat("es-ES", { dateStyle: "medium", timeStyle: "short", timeZone: ZONA }).format(new Date(isoUtc));
}

export const pct = (p) => `${Math.round(p * 100)}%`;
export const marcadorTexto = ([a, b]) => `${a}-${b}`;

export function formatoDiaHora(isoUtc) {
  const d = new Date(isoUtc);
  const fecha = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", timeZone: ZONA }).format(d).replace(".", "");
  const [dia, hora] = formatoHora(isoUtc).split(" ");
  return `${dia} ${fecha} ${hora}`;
}
