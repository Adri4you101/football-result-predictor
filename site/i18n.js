// Every text of the website in English and Spanish. `{name}` is a value filled in by t(). Texts written by Python
// (previews, absence reasons) come in both languages in the JSON; its few fixed sentences are in DATA_ES.
export const STRINGS = {
  en: {
    page_title: "Pool · Predictions", competitions: "Competitions", loading: "Loading…",
    other_lang: "ES", to_other_lang: "Cambiar a español", to_dark: "Switch to the dark theme", to_light: "Switch to the light theme",
    matchday_title: "Matchday · {comp}", matchday_n: "Matchday {n}", bar_pool: "Bar pool",
    empty_laliga: "No upcoming matches yet.", empty_champions: "No Champions League matches in the next 10 days.",
    empty_copa: "Kicktipp counts the Copa from the round of 32. No matches yet.",
    empty_bar: "No predictions for the weekend yet.", empty_premier: "No Premier League matches.",
    updated_daily: "Updated daily.", no_upcoming: "No upcoming matches", match_one: "{n} match", match_many: "{n} matches",
    footer: "Updated: {date} · Probabilities, not certainties",
    load_error: "Could not load the predictions ({error}). Try again in a few minutes.",
    adj_scorer: "Top scorer out", adj_defender: "Key defender out", adj_rotation: "Rotation", adj_nothingAtStake: "Nothing at stake",
    ko_first_leg: "First leg", ko_second_leg: "Second leg", ko_single: "Knockout", ko_final: "Final",
    and: "and", exact_score: "Exact score", no_match: "No match", chance_right: "{p} chance of getting it right",
    bar_rule: "Rule: home side unless the away side is a clear favourite; never a draw.",
    bar_accuracy: "This season ({n} matches): this rule gets {rule} of the 1X2 right; always picking the home side, {home}. With so few matches that gap is noise: your gut is worth as much.",
    bar_link: "Lineups and full detail on the LaLiga tab ›", bar_joint: "Getting all three",
    bar_joint_note: "All three must be right at once",
    bar_joint_how: "Madrid and Barça: the most likely exact score; Cacereño: the rule above (there are no partial points here).",
    tag_xi: "XI confirmed", tag_no_odds: "no odds", tag_draw: "draw likely", tag_split: "split it",
    draw_risk: "Draw risk", level_low: "Low", level_medium: "Medium", level_high: "High", draw_chance: "{p} chance of a draw",
    draw_freq_low: "In LaLiga, low-level matches end in a draw {p} of the time.",
    draw_freq_medium: "In LaLiga, medium-level matches end in a draw {p} of the time.",
    draw_freq_high: "In LaLiga, high-level matches end in a draw {p} of the time.",
    draw_free: "1-1 would give {pts} pts on average — practically the same as the recommended pick: if your gut says draw, go for it.",
    draw_cost: "1-1 would give {pts} pts on average ({gap} less than the recommended pick).",
    draw_00: "Careful: it recommends 0-0, but 0-0 happens less often than expected and 1-1 more. If the gap is small, 1-1 is just as reasonable.",
    draw_11: "If you pick a draw, 1-1 is better than 0-0: 0-0 happens less often than expected.",
    lineups: "Lineups", confirmed: "confirmed", predicted: "predicted", not_starting: "Usual starters not starting: {names}",
    absences: "Absences: {names}", xi: "XI: {names}",
    lineups_note: "Absences are already priced into the bookmakers' odds, which weigh {p} in the prediction. If you think an absence matters more, use the adjustments.",
    previous_model: "Previous model",
    previous_model_note: "≈ {pts} pts on average by its own numbers. For reference: the pick above comes from the bookmakers' 1X2 and over/under 2.5 odds, which predicted exact scores better.",
    partner: "For your partner", partner_same: "Same result, another score:",
    partner_split: "Split it: these other results are almost as good as {score}. One of you picks {score} and the other one of these.",
    first_leg_result: "First leg: {result}",
    ko_extra_time: "Kicktipp scores after extra time and penalties: shootout goals are added (2-2 and 4-3 on penalties = 6-5).",
    ko_90: "Kicktipp scores the result at 90 minutes: a draw counts as a draw, extra time and penalties don't count.",
    result_W: "W", result_D: "D", result_L: "L", goals_line: "Scores {gf} · Concedes {ga}",
    last_5: "Last 5", last_10: "Last 10", last_5_home: "Last 5 home", last_5_away: "Last 5 away",
    last_10_home: "Last 10 home", last_10_away: "Last 10 away",
    same_day: "same day", day_before: "1 day before", days_before: "{n} days before",
    eu_W: "won", eu_L: "lost", eu_D: "drew", eu_pending: "not played yet", eu_home: "vs {team}", eu_away: "at {team}",
    pts_avg: "≈ {pts} pts on average", beats: "It beats {score} by {pts} pts, even though {score} is more likely",
    who_goes_through: " (who goes through)", extra_time_included: " (of the match, extra time included)",
    adjusted: " · adjusted", from_odds: " · from the odds", from_model: " · from the model",
    odds: "Odds: {odds}", goals_from: "goals from the {markets} odds", model_weight: "model weight {w}", model_only: "No odds: model only",
    best_kicktipp: "Best for Kicktipp", top3: "3 most likely scores", profile: "Profile",
    team_home: "{team} at home", team_away: "{team} away", your_adjustments: "Your adjustments",
    adjustments_ko: "In knockouts the adjustments change the 90' goals and extra time and penalties are recomputed.",
    preview: "Match preview", key_stats: "Key stats", team_news: "Team news", home: "Home", away: "Away",
  },
  es: {
    page_title: "Porra · Predicciones", competitions: "Competiciones", loading: "Cargando…",
    other_lang: "EN", to_other_lang: "Switch to English", to_dark: "Cambiar al tema oscuro", to_light: "Cambiar al tema claro",
    matchday_title: "Jornada · {comp}", matchday_n: "Jornada {n}", bar_pool: "Porra del bar",
    empty_laliga: "Todavía no hay próximos partidos.", empty_champions: "No hay partidos de Champions en los próximos 10 días.",
    empty_copa: "Kicktipp cuenta la Copa desde dieciseisavos. Todavía no hay partidos.",
    empty_bar: "Todavía no hay predicciones para el fin de semana.", empty_premier: "No hay partidos de la Premier League.",
    updated_daily: "Se actualiza a diario.", no_upcoming: "No hay próximos partidos", match_one: "{n} partido", match_many: "{n} partidos",
    footer: "Actualizado: {date} · Probabilidades, no certezas",
    load_error: "No se han podido cargar las predicciones ({error}). Prueba otra vez en unos minutos.",
    adj_scorer: "Sin su goleador", adj_defender: "Sin un defensa clave", adj_rotation: "Rotaciones", adj_nothingAtStake: "No se juega nada",
    ko_first_leg: "Ida", ko_second_leg: "Vuelta", ko_single: "Eliminatoria", ko_final: "Final",
    and: "y", exact_score: "Resultado exacto", no_match: "Sin partido", chance_right: "{p} de probabilidad de acertar",
    bar_rule: "Regla: gana el local salvo que el visitante sea claro favorito; nunca empate.",
    bar_accuracy: "Esta temporada ({n} partidos): esta regla acierta el {rule} de los 1X2; poner siempre al local, el {home}. Con tan pocos partidos esa diferencia es ruido: tu intuición vale lo mismo.",
    bar_link: "Alineaciones y detalle completo en la pestaña LaLiga ›", bar_joint: "Acertar los tres",
    bar_joint_note: "Hay que acertar los tres a la vez",
    bar_joint_how: "Madrid y Barça: el resultado exacto más probable; Cacereño: la regla de arriba (aquí no hay puntos parciales).",
    tag_xi: "once confirmado", tag_no_odds: "sin cuotas", tag_draw: "empate probable", tag_split: "repartir",
    draw_risk: "Riesgo de empate", level_low: "Bajo", level_medium: "Medio", level_high: "Alto", draw_chance: "{p} de probabilidad de empate",
    draw_freq_low: "En LaLiga, los partidos de riesgo bajo acaban en empate el {p} de las veces.",
    draw_freq_medium: "En LaLiga, los partidos de riesgo medio acaban en empate el {p} de las veces.",
    draw_freq_high: "En LaLiga, los partidos de riesgo alto acaban en empate el {p} de las veces.",
    draw_free: "El 1-1 daría {pts} pts de media, prácticamente lo mismo que el resultado recomendado: si tu intuición dice empate, adelante.",
    draw_cost: "El 1-1 daría {pts} pts de media ({gap} menos que el resultado recomendado).",
    draw_00: "Ojo: recomienda el 0-0, pero el 0-0 se da menos de lo esperado y el 1-1 más. Si la diferencia es pequeña, el 1-1 es igual de razonable.",
    draw_11: "Si pones empate, mejor 1-1 que 0-0: el 0-0 se da menos de lo esperado.",
    lineups: "Alineaciones", confirmed: "confirmadas", predicted: "previstas", not_starting: "Titulares habituales que no salen: {names}",
    absences: "Bajas: {names}", xi: "Once: {names}",
    lineups_note: "Las bajas ya están incluidas en las cuotas de las casas de apuestas, que pesan un {p} en la predicción. Si crees que una baja importa más, usa los ajustes.",
    previous_model: "Modelo anterior",
    previous_model_note: "≈ {pts} pts de media según sus propios números. Como referencia: el resultado de arriba sale de las cuotas 1X2 y más/menos 2,5 goles, que acertaron mejor los resultados exactos.",
    partner: "Para tu pareja", partner_same: "Mismo signo, otro marcador:",
    partner_split: "Repartid: estos otros resultados son casi tan buenos como el {score}. Uno pone {score} y el otro, uno de estos.",
    first_leg_result: "Ida: {result}",
    ko_extra_time: "Kicktipp puntúa tras la prórroga y los penaltis: los goles de la tanda se suman (2-2 y 4-3 en penaltis = 6-5).",
    ko_90: "Kicktipp puntúa el resultado a los 90 minutos: un empate cuenta como empate, la prórroga y los penaltis no cuentan.",
    result_W: "V", result_D: "E", result_L: "D", goals_line: "Marca {gf} · Encaja {ga}",
    last_5: "Últimos 5", last_10: "Últimos 10", last_5_home: "Últimos 5 en casa", last_5_away: "Últimos 5 fuera",
    last_10_home: "Últimos 10 en casa", last_10_away: "Últimos 10 fuera",
    same_day: "el mismo día", day_before: "1 día antes", days_before: "{n} días antes",
    eu_W: "ganó", eu_L: "perdió", eu_D: "empató", eu_pending: "aún sin jugar", eu_home: "contra {team}", eu_away: "en campo de {team}",
    pts_avg: "≈ {pts} pts de media", beats: "Supera al {score} por {pts} pts, aunque el {score} es más probable",
    who_goes_through: " (quién pasa)", extra_time_included: " (del partido, prórroga incluida)",
    adjusted: " · ajustado", from_odds: " · según las cuotas", from_model: " · según el modelo",
    odds: "Cuotas: {odds}", goals_from: "goles según las cuotas de {markets}", model_weight: "peso del modelo {w}", model_only: "Sin cuotas: solo el modelo",
    best_kicktipp: "Lo mejor para Kicktipp", top3: "Los 3 resultados más probables", profile: "Perfil",
    team_home: "{team} en casa", team_away: "{team} fuera", your_adjustments: "Tus ajustes",
    adjustments_ko: "En las eliminatorias los ajustes cambian los goles a los 90' y se recalculan la prórroga y los penaltis.",
    preview: "Previa del partido", key_stats: "Datos clave", team_news: "Noticias de los equipos", home: "Casa", away: "Fuera",
  },
};

// Fixed sentences Python writes in the JSON (frp/bar.py, frp/evaluation.py, frp/prediction.py) and load errors.
const DATA_ES = {
  "No pending LaLiga match this Saturday or Sunday (or it has already been played)": "Sin partido de LaLiga pendiente este sábado o domingo (o ya se ha jugado)",
  "No Primera RFEF data today (source failure)": "Hoy no hay datos de Primera RFEF (ha fallado la fuente)",
  "No match this Saturday or Sunday": "Sin partido este sábado o domingo",
  "First leg unknown: prediction at 90' only": "No se conoce la ida: predicción solo a los 90'",
  "Dixon-Coles + 1X2 odds (previous model)": "Dixon-Coles + cuotas 1X2 (modelo anterior)",
  "over/under 2.5": "más/menos 2,5 goles", "both teams to score": "ambos marcan",
  "invalid data": "datos no válidos", "empty data": "datos vacíos",
};
const DATA_ES_PATTERNS = [
  [/^Already played: (.*)$/, "Ya jugado: $1"],
  [/^'(.*)' doesn't appear in the Primera RFEF data \(renamed at the source\?\)$/, "«$1» no aparece en los datos de Primera RFEF (¿le han cambiado el nombre en la fuente?)"],
];

let current = "en";
export const lang = () => current;
export const setLang = (l) => { current = l === "es" ? "es" : "en"; };
export const locale = () => (current === "es" ? "es-ES" : "en-GB");

export const t = (key, values = {}) => (STRINGS[current][key] ?? STRINGS.en[key] ?? key)
  .replace(/\{(\w+)\}/g, (whole, name) => (name in values ? String(values[name]) : whole));

// A text from the data that isn't in the list stays in English
export function dataText(s) {
  if (current !== "es") return s;
  if (DATA_ES[s]) return DATA_ES[s];
  const hit = DATA_ES_PATTERNS.find(([re]) => re.test(s));
  return hit ? s.replace(hit[0], hit[1]) : s;
}

// "1.97" → "1,97" in Spanish
export const decimal = (v) => (current === "es" ? String(v).replace(".", ",") : String(v));
