import { matriz, matrizFinal, mezclar, mejorPronostico, prob1x2, puntosEsperados, top3 } from "./calculo.js";
import { formatoDiaHora, formatoFecha, formatoHora, marcadorTexto, pct } from "./formato.js";

// Factores provisionales sobre λ (se calibrarán en la fase 4). propio = λ del equipo, rival = λ del rival.
const AJUSTES = {
  goleador: { texto: "Falta su goleador", propio: 0.85, rival: 1 },
  defensa: { texto: "Falta defensa clave", propio: 1, rival: 1.1 },
  rotacion: { texto: "Rotación", propio: 0.92, rival: 1.05 },
  nadaEnJuego: { texto: "Sin nada en juego", propio: 0.95, rival: 1.05 },
};

const COMPS = {
  laliga: { nombre: "LaLiga", fichero: "data/laliga.json", vacio: "No hay partidos próximos todavía." },
  champions: { nombre: "Champions", fichero: "data/champions.json", vacio: "No hay partidos de Champions en los próximos 10 días." },
  copa: { nombre: "Copa", fichero: "data/copa.json", vacio: "Kicktipp empieza la Copa en octavos (enero). Aún no hay partidos." },
  bar: { nombre: "Porra del bar", fichero: "data/bar.json", vacio: "Todavía no hay pronósticos para el fin de semana." },
};

const app = document.getElementById("app");
// ajustes[comp:id] = { local: Set, visitante: Set }
const estado = { comps: {}, comp: "laliga", datos: null, ajustes: {} };

// Puede haber prórroga (y penaltis): Kicktipp puntúa el resultado final, los ajustes solo valen a 90'.
const conProrroga = (p) => p.eliminatoria?.prorroga !== null && p.eliminatoria?.prorroga !== undefined;
// Espejo de frp.modelo.eliminatoria: en la fase de liga de Champions los empates a 90' se multiplican por 0,6.
const FACTOR_EMPATE_LIGA_CHAMPIONS = 0.6;

function ajustarEmpates(m, factor) {
  const a = m.map((fila, i) => fila.map((v, j) => (i === j ? v * factor : v)));
  const s = a.flat().reduce((x, y) => x + y, 0);
  return a.map((fila) => fila.map((v) => v / s));
}
const claveAjuste = (p) => `${estado.comp}:${p.id}`;

const leer = (s) => s.split("-").map(Number);
const num = (v) => (v == null ? "–" : String(v).replace(".", ","));

function implicitas(c) {
  if (!c) return null;
  const inv = [1 / c["1"], 1 / c["X"], 1 / c["2"]];
  const t = inv[0] + inv[1] + inv[2];
  return inv.map((v) => v / t);
}

// Recalcula un partido con los ajustes activos. Sin ajustes devuelve lo que trae el JSON.
function calcular(p) {
  const aj = estado.ajustes[claveAjuste(p)];
  const activos = aj && (aj.local.size || aj.visitante.size);
  if (!activos) {
    return { prob: [p.prob["1"], p.prob["X"], p.prob["2"]], top3: p.top3.map((t) => ({ marcador: leer(t.marcador), p: t.p })),
      mejor: leer(p.mejor.marcador), ep: p.mejor.puntos_esperados, masProbable: leer(p.mejor.mas_probable), m: null };
  }
  let lh = p.lambda.local, la = p.lambda.visitante;
  for (const k of aj.local) { lh *= AJUSTES[k].propio; la *= AJUSTES[k].rival; }
  for (const k of aj.visitante) { la *= AJUSTES[k].propio; lh *= AJUSTES[k].rival; }
  const m = matrizPartido(p, lh, la);
  const best = mejorPronostico(m, conProrroga(p) ? 9 : 5), t = top3(m);
  return { prob: prob1x2(m), top3: t, mejor: best.marcador, ep: best.puntosEsperados, masProbable: t[0].marcador, m };
}

const barra = (prob, grande = false) => `
  <div class="barra${grande ? " grande" : ""}"><div class="b1" data-w="${prob[0] * 100}"></div><div class="bx" data-w="${prob[1] * 100}"></div><div class="b2" data-w="${prob[2] * 100}"></div></div>
  <div class="pct"><span>1 · ${pct(prob[0])}</span><span>X · ${pct(prob[1])}</span><span>2 · ${pct(prob[2])}</span></div>`;

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const ETIQUETA = { liga: "", ida: "Ida", vuelta: "Vuelta", unico: "Eliminatoria", final: "Final" };

const fechaCorta = (iso) => new Intl.DateTimeFormat("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Madrid" }).format(new Date(`${iso}T12:00:00Z`));

function vistaBar() {
  const d = estado.datos;
  document.getElementById("titulo").textContent = "Porra del bar";
  if (!d.apuestas) {
    document.getElementById("subtitulo").textContent = "";
    app.innerHTML = `<div class="vacio">${COMPS.bar.vacio}</div>`;
    return;
  }
  document.getElementById("subtitulo").textContent = `${fechaCorta(d.finde.sabado)} y ${fechaCorta(d.finde.domingo)}`;
  const tarjetas = d.apuestas.map((a) => {
    const p = a.partido;
    const que = a.tipo === "exacto" ? "Resultado exacto" : "1X2";
    const cuerpo = a.pronostico === null
      ? `<div class="peq">${esc(a.aviso || "Sin partido")}</div>`
      : `<div class="fila"><span class="equipos">${esc(p.local)} – ${esc(p.visitante)}</span><span class="pick">${esc(a.pronostico)}</span></div>
         <div class="meta">${formatoDiaHora(p.inicio_utc)} · ${que} · ${pct(a.prob)} de acertarlo</div>
         ${a.prob_1x2 ? barra([a.prob_1x2["1"], a.prob_1x2["X"], a.prob_1x2["2"]]) : ""}
         ${a.acierto_historico && a.acierto_historico.modelo <= a.acierto_historico.siempre_local ? `<div class="peq">Ojo: esta temporada el modelo ha acertado el ${pct(a.acierto_historico.modelo)} del 1X2 en esta liga; poner siempre que gana el local, el ${pct(a.acierto_historico.siempre_local)}. Aquí tu intuición vale tanto como el modelo.</div>` : ""}`;
    return `<section class="sec"><div class="h">${esc(a.equipo)}</div>${cuerpo}</section>`;
  }).join("");
  const conjunta = d.prob_conjunta === null ? "—"
    : d.prob_conjunta < 0.01 ? `${(d.prob_conjunta * 100).toFixed(2).replace(".", ",")}%` : pct(d.prob_conjunta);
  app.innerHTML = `${tarjetas}
    <section class="sec"><div class="h">Acertar los tres</div>
      <div class="fila"><b>${conjunta}</b><span class="peq">Hay que acertar las tres a la vez</span></div>
      <div class="peq">Cada pronóstico es el más probable de su partido (aquí no hay puntos parciales).</div></section>`;
}

function vistaLista() {
  if (estado.comp === "bar") return vistaBar();  // la pestaña del bar no tiene vista de detalle
  const comp = COMPS[estado.comp];
  document.getElementById("titulo").textContent = `Jornada · ${comp.nombre}`;
  const ps = estado.datos.partidos;
  document.getElementById("subtitulo").textContent = ps.length ? `${ps.length} partidos` : "Sin partidos próximos";
  if (!ps.length) {
    app.innerHTML = `<div class="vacio">${comp.vacio}<br>Se actualiza cada día.</div>`;
    return;
  }
  app.innerHTML = ps.map((p) => {
    const r = calcular(p);
    const tipo = p.eliminatoria ? ETIQUETA[p.eliminatoria.tipo] : "";
    return `<a class="partido" href="#/${estado.comp}/p/${encodeURIComponent(p.id)}">
      <div class="fila"><span class="equipos">${esc(p.local)} – ${esc(p.visitante)}</span><span class="pick">${marcadorTexto(r.mejor)}</span></div>
      ${barra(r.prob)}
      <div class="meta">${formatoDiaHora(p.inicio_utc)}${tipo ? ` · ${tipo}` : ""}${p.alineacion?.estado === "confirmada" ? '<span class="etq ok">XI confirmado</span>' : ""}${p.cuotas ? "" : '<span class="etq">sin cuotas</span>'}${p.empate && p.empate.nivel === "alto" ? '<span class="etq emp">empate probable</span>' : ""}</div>
    </a>`;
  }).join("");
}

function chips(p, lado) {
  const activos = estado.ajustes[claveAjuste(p)]?.[lado] ?? new Set();
  return Object.entries(AJUSTES).map(([k, a]) =>
    `<button class="chip${activos.has(k) ? " on" : ""}" data-lado="${lado}" data-ajuste="${k}">${a.texto}</button>`).join("");
}

const TEXTO_NIVEL = { bajo: "Bajo", medio: "Medio", alto: "Alto" };
const EMPATES_REALES = { bajo: "11%", medio: "28%", alto: "33%" };

function bloqueEmpate(p) {
  const e = p.empate;
  if (!e) return "";
  const gratis = e.diferencia_1_1 <= 0.05;
  return `<section class="sec"><div class="h">Riesgo de empate</div>
    <div class="fila"><b class="nivel ${e.nivel}">${TEXTO_NIVEL[e.nivel]}</b><span>${pct(e.prob)} de empate</span></div>
    <div class="peq">En LaLiga, los partidos de nivel ${e.nivel} acaban en empate un ${EMPATES_REALES[e.nivel]} de las veces.</div>
    <div class="peq">El 1-1 daría ${num(e.puntos_1_1.toFixed(2))} pts de media${gratis
      ? " — prácticamente lo mismo que el recomendado: si te pide empate, ponlo."
      : ` (${num(e.diferencia_1_1.toFixed(2))} menos que el recomendado).`}</div>
    <div class="peq">${marcadorTexto(calcular(p).mejor) === "0-0"
      ? "Ojo: recomienda 0-0, pero el 0-0 sale menos de lo que se espera y el 1-1 más. Si la diferencia es pequeña, el 1-1 es igual de razonable."
      : "Si pones empate, mejor 1-1 que 0-0: el 0-0 sale menos de lo que se espera."}</div></section>`;
}

function bloqueAlineacion(p) {
  const a = p.alineacion;
  if (!a || a.estado === "sin datos") return "";
  const lado = (eq, d) => {
    const faltan = [...d.ausentes.ataque, ...d.ausentes.defensa];
    const bajas = d.bajas.map((b) => `${esc(b.nombre)} <span class="peq">(${esc(b.motivo)})</span>`).join(", ");
    return `<div><b>${esc(eq)}</b>${d.formacion ? ` · ${esc(d.formacion)}` : ""}
      ${faltan.length ? `<div class="peq aus">Titulares habituales que no salen: ${faltan.map(esc).join(", ")}</div>` : ""}
      ${bajas ? `<div class="peq">Bajas: ${bajas}</div>` : ""}
      ${d.titulares.length ? `<div class="peq">XI: ${d.titulares.map(esc).join(", ")}</div>` : ""}</div>`;
  };
  const etiqueta = a.estado === "confirmada" ? '<span class="etq ok">confirmada</span>' : '<span class="etq">prevista</span>';
  return `<section class="sec"><div class="h">Alineaciones ${etiqueta}</div>
    <div class="alin">${lado(p.local, a.local)}${lado(p.visitante, a.visitante)}</div>
    <div class="peq mt">Las bajas ya se reflejan en las cuotas de las casas, que pesan un ${pct(1 - p.peso_modelo)} en el pronóstico. Si crees que una ausencia pesa más, usa los ajustes.</div></section>`;
}

function bloquePrevia(p) {
  const v = p.previa;
  if (!v) return "";
  const parrafos = [...v.forma, v.h2h].filter(Boolean).map((t) => `<p>${esc(t)}</p>`).join("");
  const datos = v.datos.length ? `<div class="h mt">Datos destacados</div><ul>${v.datos.map((d) => `<li>${esc(d)}</li>`).join("")}</ul>` : "";
  return `<section class="sec"><details class="previa" open>
    <summary class="h">Previa del partido</summary>
    <p><b>${esc(v.titular)}</b></p>${parrafos}${datos}
    <p class="peq">${esc(v.probabilidad)}</p></details></section>`;
}

function bloqueEnPrueba(p) {
  const e = p.en_prueba;
  if (!e) return "";
  return `<section class="sec"><div class="h">Modelo en prueba</div>
    <div class="fila"><span>${esc(e.modelo)}</span><b>${e.marcador}</b></div>
    <div class="peq">≈ ${num(e.puntos_esperados.toFixed(2))} pts de media. Se está siguiendo hasta final de temporada; aún no es fiable.</div></section>`;
}

function bloqueEliminatoria(p) {
  const e = p.eliminatoria;
  if (!e || e.tipo === "liga") return "";
  const partes = [`<b>${ETIQUETA[e.tipo]}</b>`];
  if (e.ida) partes.push(`Ida: ${esc(p.visitante)} ${e.ida.split("-")[0]} – ${e.ida.split("-")[1]} ${esc(p.local)}`);
  if (conProrroga(p)) partes.push("Kicktipp puntúa tras prórroga y penaltis: los goles de la tanda suman (2-2 y 4-3 en penaltis = 6-5).");
  const aviso = e.aviso ? `<div class="aviso ojo mt">${esc(e.aviso)}</div>` : "";
  return `<section class="sec"><div class="aviso">${partes.join("<br>")}</div>${aviso}</section>`;
}

function forma(s) {
  return `<span class="forma">${[...s].map((c) => `<span class="${c}">${c}</span>`).join("")}</span>`;
}

function vistaDetalle(id) {
  const p = estado.datos.partidos.find((x) => String(x.id) === id);
  if (!p) { location.hash = `#/${estado.comp}`; return; }
  const r = calcular(p);
  document.getElementById("titulo").innerHTML = `<span class="volver">‹</span> ${esc(p.local)} – ${esc(p.visitante)}`;
  document.getElementById("subtitulo").textContent = `${COMPS[estado.comp].nombre} · ${formatoDiaHora(p.inicio_utc)}${p.jornada ? ` · Jornada ${p.jornada}` : ""}`;
  let diferencia = "";
  if (marcadorTexto(r.mejor) !== marcadorTexto(r.masProbable)) {
    const m = r.m ?? matrizDesdeJson(p);
    const dif = r.ep - puntosEsperados(r.masProbable, m);
    if (dif >= 0.005) diferencia = `<div class="peq">Le saca ${dif.toFixed(2).replace(".", ",")} pts al ${marcadorTexto(r.masProbable)}, aunque el ${marcadorTexto(r.masProbable)} sea más probable</div>`;
  }
  const pl = p.perfil.local, pv = p.perfil.visitante;
  app.innerHTML = `${bloqueEliminatoria(p)}
    <section class="sec"><div class="h">1X2${["unico", "final"].includes(p.eliminatoria?.tipo) ? " (quién pasa)" : conProrroga(p) ? " (del partido, prórroga incluida)" : r.m ? " · ajustado" : p.cuotas ? " · según las cuotas" : " · según el modelo"}</div>${barra(r.prob, true)}
      <div class="meta">${p.cuotas ? `Cuotas: ${num(p.cuotas["1"])} · ${num(p.cuotas["X"])} · ${num(p.cuotas["2"])} · peso modelo ${num(p.peso_modelo)}` : "Sin cuotas: solo el modelo"}</div></section>
    <section class="sec"><div class="h">Mejor para Kicktipp</div>
      <div class="mejor"><div class="fila"><b>${marcadorTexto(r.mejor)}</b><span>≈ ${r.ep.toFixed(2).replace(".", ",")} pts de media</span></div>${diferencia}</div></section>
    ${bloqueEmpate(p)}
    ${bloqueAlineacion(p)}
    ${bloquePrevia(p)}
    <section class="sec"><div class="h">3 resultados más probables</div>
      ${r.top3.map((t) => `<div class="marc"><span>${marcadorTexto(t.marcador)}</span><span>${pct(t.p)}</span></div>`).join("")}</section>
    <section class="sec"><div class="h">Perfil (últimos 10 en casa / fuera)</div>
      <div class="perfil">
        <div><b>${esc(p.local)}</b> en casa<br>Marca ${num(pl.gf_casa)} · Encaja ${num(pl.gc_casa)}<br>${forma(pl.ultimos5)}</div>
        <div><b>${esc(p.visitante)}</b> fuera<br>Marca ${num(pv.gf_fuera)} · Encaja ${num(pv.gc_fuera)}<br>${forma(pv.ultimos5)}</div>
      </div></section>
    ${bloqueEnPrueba(p)}
    <section class="sec"><div class="h">Tus ajustes</div>${conProrroga(p) ? '<div class="peq">En eliminatorias los ajustes cambian los goles a 90\' y se recalculan prórroga y penaltis.</div>' : ""}
      <div class="peq">${esc(p.local)}</div><div class="chips">${chips(p, "local")}</div>
      <div class="peq">${esc(p.visitante)}</div><div class="chips">${chips(p, "visitante")}</div></section>`;
  app.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    const aj = (estado.ajustes[claveAjuste(p)] ??= { local: new Set(), visitante: new Set() });
    const set = aj[b.dataset.lado];
    set.has(b.dataset.ajuste) ? set.delete(b.dataset.ajuste) : set.add(b.dataset.ajuste);
    vistaDetalle(id);
    aplicarAnchos();
  }));
}

// Matriz del resultado que puntúa Kicktipp, como en Python: 90' (+ ajuste de empates en la fase de liga de
// Champions), mezcla con las cuotas a 90' y, si puede haberla, prórroga y penaltis.
function matrizPartido(p, lh, la) {
  let m90 = matriz(lh, la, p.rho);
  if (estado.comp === "champions" && p.eliminatoria?.tipo === "liga") m90 = ajustarEmpates(m90, FACTOR_EMPATE_LIGA_CHAMPIONS);
  m90 = mezclar(m90, implicitas(p.cuotas), p.peso_modelo);
  return conProrroga(p) ? matrizFinal(m90, lh, la, p.eliminatoria.prorroga) : m90;
}

function matrizDesdeJson(p) {
  return matrizPartido(p, p.lambda.local, p.lambda.visitante);
}

// Anchos por CSSOM: el CSP (style-src 'self') bloquea los atributos style en línea.
function aplicarAnchos() {
  app.querySelectorAll("[data-w]").forEach((el) => { el.style.width = `${el.dataset.w}%`; });
}

async function cargar(comp) {
  if (!estado.comps[comp]) {
    const r = await fetch(COMPS[comp].fichero, { cache: "no-cache" });
    if (r.status === 404) estado.comps[comp] = { actualizado: null, partidos: [] };
    else if (!r.ok) throw new Error(`HTTP ${r.status}`);
    else estado.comps[comp] = await r.json();
  }
  return estado.comps[comp];
}

let navegacion = 0; // evita pintar datos de una pestaña anterior si se cambia rápido mientras carga

async function enrutar() {
  const esta = ++navegacion;
  // #/<comp> o #/<comp>/p/<id>; #/p/<id> antiguo = LaLiga
  const h = location.hash.replace(/^#\/?/, "");
  const partes = h.split("/");
  let comp = COMPS[partes[0]] ? partes[0] : "laliga";
  let id = partes[0] === "p" ? partes[1] : partes[1] === "p" ? partes[2] : null;
  estado.comp = comp;
  document.querySelectorAll(".tab[data-comp]").forEach((t) => t.classList.toggle("on", t.dataset.comp === comp));
  let datos;
  try {
    datos = await cargar(comp);
  } catch (e) {
    if (esta !== navegacion) return;
    app.innerHTML = `<div class="vacio">No se han podido cargar las predicciones (${esc(e.message)}).</div>`;
    return;
  }
  if (esta !== navegacion) return; // el usuario ya está en otra pestaña
  estado.datos = datos;
  document.getElementById("pie").textContent = estado.datos.actualizado
    ? `Actualizado: ${formatoFecha(estado.datos.actualizado)} · Probabilidades, no certezas` : "";
  id && comp !== "bar" ? vistaDetalle(decodeURIComponent(id)) : vistaLista();
  aplicarAnchos();
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", enrutar);
enrutar();
