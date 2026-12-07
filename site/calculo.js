// Espejo en JS de frp/kicktipp.py, frp/modelo/dixon_coles.py (matriz) y frp/modelo/mercado.py (mezclar).
// Reglas: victoria 2/3/6, empate 3/6.

const signo = ([a, b]) => Math.sign(a - b);

export function puntos(pred, real) {
  if (pred[0] === real[0] && pred[1] === real[1]) return 6;
  if (signo(pred) !== signo(real)) return 0;
  if (signo(real) === 0) return 3;
  if (pred[0] - pred[1] === real[0] - real[1]) return 3;
  return 2;
}

function poisson(lambda, max) {
  const p = [Math.exp(-lambda)];
  for (let k = 1; k <= max; k++) p.push((p[k - 1] * lambda) / k);
  return p;
}

const normalizar = (m) => {
  const s = m.flat().reduce((a, b) => a + b, 0);
  return m.map((fila) => fila.map((v) => v / s));
};

export function matriz(lh, la, rho, max = 10) {
  const ph = poisson(lh, max), pa = poisson(la, max);
  const m = ph.map((x) => pa.map((y) => x * y));
  m[0][0] *= 1 - lh * la * rho;
  m[0][1] *= 1 + lh * rho;
  m[1][0] *= 1 + la * rho;
  m[1][1] *= 1 - rho;
  return normalizar(m.map((f) => f.map((v) => Math.max(v, 0))));
}

const region = (i, j) => (i > j ? 0 : i === j ? 1 : 2);

export function prob1x2(m) {
  const p = [0, 0, 0];
  m.forEach((fila, i) => fila.forEach((v, j) => (p[region(i, j)] += v)));
  return p;
}

export function mezclar(m, pMercado, peso) {
  if (!pMercado) return m;
  const pm = prob1x2(m);
  const factor = pm.map((p, k) => (p > 0 ? (peso * p + (1 - peso) * pMercado[k]) / p : 1));
  return normalizar(m.map((fila, i) => fila.map((v, j) => v * factor[region(i, j)])));
}

export function puntosEsperados(pred, m) {
  let s = 0;
  m.forEach((fila, i) => fila.forEach((v, j) => (s += v * puntos(pred, [i, j]))));
  return s;
}

// Máximos puntos esperados. Desempate: mayor probabilidad, menos goles totales, menos goles del local.
export function mejorPronostico(m, maxGoles = 5) {
  let mejor = null;
  for (let i = 0; i <= maxGoles; i++) {
    for (let j = 0; j <= maxGoles; j++) {
      const c = { marcador: [i, j], puntosEsperados: puntosEsperados([i, j], m), p: m[i][j] };
      const ep = Math.round(c.puntosEsperados * 1e9), epM = mejor && Math.round(mejor.puntosEsperados * 1e9);
      const p = Math.round(c.p * 1e12), pM = mejor && Math.round(mejor.p * 1e12);
      if (!mejor || ep > epM || (ep === epM && (p > pM || (p === pM && (i + j < mejor.marcador[0] + mejor.marcador[1]
          || (i + j === mejor.marcador[0] + mejor.marcador[1] && i < mejor.marcador[0])))))) {
        mejor = c;
      }
    }
  }
  return mejor;
}

export function top3(m) {
  return m.flatMap((fila, i) => fila.map((p, j) => ({ marcador: [i, j], p })))
    .sort((a, b) => b.p - a.p).slice(0, 3);
}

// Espejo de frp/modelo/eliminatoria.py: resultado "tras penaltis" (90' + prórroga + goles de la tanda).
const TANDAS = [[[4, 3], 0.24], [[4, 2], 0.17], [[5, 4], 0.13], [[3, 2], 0.10], [[5, 3], 0.08], [[3, 1], 0.07],
  [[6, 5], 0.06], [[4, 1], 0.03], [[7, 6], 0.03], [[3, 0], 0.03], [[8, 7], 0.01]];
const TOTAL_TANDAS = TANDAS.reduce((s, [, f]) => s + f, 0);
const FRACCION_PRORROGA = 30 / 90;
const MAX_GOLES_PRORROGA = 6;

// d: diferencia (local − visitante a 90') con la que hay prórroga; null si no puede haberla.
export function matrizFinal(m90, lh, la, d, max = 15) {
  const n = max + 1, k = Math.min(m90.length, n);
  const out = Array.from({ length: n }, () => new Array(n).fill(0));
  if (d === null || d === undefined) {
    for (let i = 0; i < k; i++) for (let j = 0; j < k; j++) out[i][j] = m90[i][j];
    return normalizar(out);
  }
  const px = poisson(lh * FRACCION_PRORROGA, MAX_GOLES_PRORROGA);
  const py = poisson(la * FRACCION_PRORROGA, MAX_GOLES_PRORROGA);
  const sumar = (a, b, v) => { out[Math.min(a, n - 1)][Math.min(b, n - 1)] += v; };
  for (let i = 0; i < k; i++) {
    for (let j = 0; j < k; j++) {
      const q = m90[i][j];
      if (q === 0) continue;
      if (i - j !== d) { out[i][j] += q; continue; }
      for (let x = 0; x <= MAX_GOLES_PRORROGA; x++) {
        for (let y = 0; y <= MAX_GOLES_PRORROGA; y++) {
          const qe = q * px[x] * py[y];
          const a = i + x, b = j + y;
          if (x !== y) { sumar(a, b, qe); continue; }
          for (const [[g, p], f] of TANDAS) {
            const peso = (qe * f) / TOTAL_TANDAS / 2;
            sumar(a + g, b + p, peso);
            sumar(a + p, b + g, peso);
          }
        }
      }
    }
  }
  return normalizar(out);
}
