import { matriz, mezclar, mejorPronostico, prob1x2, puntosEsperados, top3 } from "./calculo.js";
import { formatoFecha, formatoHora, marcadorTexto, pct } from "./formato.js";

// Factores provisionales sobre λ (se calibrarán en la fase 4). propio = λ del equipo, rival = λ del rival.
const AJUSTES = {
  goleador: { texto: "Falta su goleador", propio: 0.85, rival: 1 },
  defensa: { texto: "Falta defensa clave", propio: 1, rival: 1.1 },
  rotacion: { texto: "Rotación", propio: 0.92, rival: 1.05 },
  nadaEnJuego: { texto: "Sin nada en juego", propio: 0.95, rival: 1.05 },
};

const app = document.getElementById("app");
const estado = { datos: null, ajustes: {} }; // ajustes[id] = { local: Set, visitante: Set }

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
  const aj = estado.ajustes[p.id];
  const activos = aj && (aj.local.size || aj.visitante.size);
  if (!activos) {
    return { prob: [p.prob["1"], p.prob["X"], p.prob["2"]], top3: p.top3.map((t) => ({ marcador: leer(t.marcador), p: t.p })),
      mejor: leer(p.mejor.marcador), ep: p.mejor.puntos_esperados, masProbable: leer(p.mejor.mas_probable), m: null };
  }
  let lh = p.lambda.local, la = p.lambda.visitante;
  for (const k of aj.local) { lh *= AJUSTES[k].propio; la *= AJUSTES[k].rival; }
  for (const k of aj.visitante) { la *= AJUSTES[k].propio; lh *= AJUSTES[k].rival; }
  const m = mezclar(matriz(lh, la, p.rho), implicitas(p.cuotas), p.peso_modelo);
  const best = mejorPronostico(m), t = top3(m);
  return { prob: prob1x2(m), top3: t, mejor: best.marcador, ep: best.puntosEsperados, masProbable: t[0].marcador, m };
}

const barra = (prob, grande = false) => `
  <div class="barra${grande ? " grande" : ""}"><div class="b1" data-w="${prob[0] * 100}"></div><div class="bx" data-w="${prob[1] * 100}"></div><div class="b2" data-w="${prob[2] * 100}"></div></div>
  <div class="pct"><span>1 · ${pct(prob[0])}</span><span>X · ${pct(prob[1])}</span><span>2 · ${pct(prob[2])}</span></div>`;

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function vistaLista() {
  document.getElementById("titulo").textContent = "Jornada · LaLiga";
  const ps = estado.datos.partidos;
  document.getElementById("subtitulo").textContent = ps.length ? `${ps.length} partidos` : "Sin partidos próximos";
  if (!ps.length) {
    app.innerHTML = `<div class="vacio">No hay partidos próximos todavía.<br>Se actualiza cada día.</div>`;
    return;
  }
  app.innerHTML = ps.map((p) => {
    const r = calcular(p);
    return `<a class="partido" href="#/p/${p.id}">
      <div class="fila"><span class="equipos">${esc(p.local)} – ${esc(p.visitante)}</span><span class="pick">${marcadorTexto(r.mejor)}</span></div>
      ${barra(r.prob)}
      <div class="meta">${formatoHora(p.inicio_utc)}${p.cuotas ? "" : '<span class="etq">sin cuotas</span>'}</div>
    </a>`;
  }).join("");
}

function chips(p, lado) {
  const activos = estado.ajustes[p.id]?.[lado] ?? new Set();
  return Object.entries(AJUSTES).map(([k, a]) =>
    `<button class="chip${activos.has(k) ? " on" : ""}" data-lado="${lado}" data-ajuste="${k}">${a.texto}</button>`).join("");
}

function forma(s) {
  return `<span class="forma">${[...s].map((c) => `<span class="${c}">${c}</span>`).join("")}</span>`;
}

function vistaDetalle(id) {
  const p = estado.datos.partidos.find((x) => String(x.id) === id);
  if (!p) { location.hash = "#/"; return; }
  const r = calcular(p);
  document.getElementById("titulo").innerHTML = `<span class="volver">‹</span> ${esc(p.local)} – ${esc(p.visitante)}`;
  document.getElementById("subtitulo").textContent = `LaLiga · ${formatoHora(p.inicio_utc)}${p.jornada ? ` · Jornada ${p.jornada}` : ""}`;
  let diferencia = "";
  if (marcadorTexto(r.mejor) !== marcadorTexto(r.masProbable)) {
    const m = r.m ?? matrizDesdeJson(p);
    const dif = r.ep - puntosEsperados(r.masProbable, m);
    diferencia = `<div class="peq">Le saca ${dif.toFixed(2).replace(".", ",")} pts al ${marcadorTexto(r.masProbable)}, aunque el ${marcadorTexto(r.masProbable)} sea más probable</div>`;
  }
  const pl = p.perfil.local, pv = p.perfil.visitante;
  app.innerHTML = `
    <section class="sec"><div class="h">1X2</div>${barra(r.prob, true)}
      <div class="meta">${p.cuotas ? `Cuotas: ${num(p.cuotas["1"])} · ${num(p.cuotas["X"])} · ${num(p.cuotas["2"])} · peso modelo ${num(p.peso_modelo)}` : "Sin cuotas: solo el modelo"}</div></section>
    <section class="sec"><div class="h">Mejor para Kicktipp</div>
      <div class="mejor"><div class="fila"><b>${marcadorTexto(r.mejor)}</b><span>≈ ${r.ep.toFixed(2).replace(".", ",")} pts de media</span></div>${diferencia}</div></section>
    <section class="sec"><div class="h">3 resultados más probables</div>
      ${r.top3.map((t) => `<div class="marc"><span>${marcadorTexto(t.marcador)}</span><span>${pct(t.p)}</span></div>`).join("")}</section>
    <section class="sec"><div class="h">Perfil (últimos 10 en casa / fuera)</div>
      <div class="perfil">
        <div><b>${esc(p.local)}</b> en casa<br>Marca ${num(pl.gf_casa)} · Encaja ${num(pl.gc_casa)}<br>${forma(pl.ultimos5)}</div>
        <div><b>${esc(p.visitante)}</b> fuera<br>Marca ${num(pv.gf_fuera)} · Encaja ${num(pv.gc_fuera)}<br>${forma(pv.ultimos5)}</div>
      </div></section>
    <section class="sec"><div class="h">Tus ajustes</div>
      <div class="peq">${esc(p.local)}</div><div class="chips">${chips(p, "local")}</div>
      <div class="peq">${esc(p.visitante)}</div><div class="chips">${chips(p, "visitante")}</div></section>`;
  app.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
    const aj = (estado.ajustes[p.id] ??= { local: new Set(), visitante: new Set() });
    const set = aj[b.dataset.lado];
    set.has(b.dataset.ajuste) ? set.delete(b.dataset.ajuste) : set.add(b.dataset.ajuste);
    vistaDetalle(id);
    aplicarAnchos();
  }));
}

function matrizDesdeJson(p) {
  return mezclar(matriz(p.lambda.local, p.lambda.visitante, p.rho), implicitas(p.cuotas), p.peso_modelo);
}

// Anchos por CSSOM: el CSP (style-src 'self') bloquea los atributos style en línea.
function aplicarAnchos() {
  app.querySelectorAll("[data-w]").forEach((el) => { el.style.width = `${el.dataset.w}%`; });
}

function enrutar() {
  if (!estado.datos) return;
  const m = location.hash.match(/^#\/p\/(.+)$/);
  m ? vistaDetalle(decodeURIComponent(m[1])) : vistaLista();
  aplicarAnchos();
  window.scrollTo(0, 0);
}

async function iniciar() {
  try {
    const r = await fetch("data/laliga.json", { cache: "no-cache" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    estado.datos = await r.json();
    document.getElementById("pie").textContent = `Actualizado: ${formatoFecha(estado.datos.actualizado)} · Probabilidades, no certezas`;
    enrutar();
  } catch (e) {
    app.innerHTML = `<div class="vacio">No se han podido cargar las predicciones (${esc(e.message)}).</div>`;
  }
}

window.addEventListener("hashchange", enrutar);
iniciar();
