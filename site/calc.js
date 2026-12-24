// JS mirror of frp/kicktipp.py, frp/model/dixon_coles.py (matrix) and frp/model/market.py (blend).
// Rules: win 2/3/6, draw 3/6.

const sign = ([a, b]) => Math.sign(a - b);

export function points(pred, actual) {
  if (pred[0] === actual[0] && pred[1] === actual[1]) return 6;
  if (sign(pred) !== sign(actual)) return 0;
  if (sign(actual) === 0) return 3;
  if (pred[0] - pred[1] === actual[0] - actual[1]) return 3;
  return 2;
}

function poisson(lambda, max) {
  const p = [Math.exp(-lambda)];
  for (let k = 1; k <= max; k++) p.push((p[k - 1] * lambda) / k);
  return p;
}

const normalize = (m) => {
  const s = m.flat().reduce((a, b) => a + b, 0);
  return m.map((row) => row.map((v) => v / s));
};

export function matrix(lh, la, rho, max = 10) {
  const ph = poisson(lh, max), pa = poisson(la, max);
  const m = ph.map((x) => pa.map((y) => x * y));
  m[0][0] *= 1 - lh * la * rho;
  m[0][1] *= 1 + lh * rho;
  m[1][0] *= 1 + la * rho;
  m[1][1] *= 1 - rho;
  return normalize(m.map((r) => r.map((v) => Math.max(v, 0))));
}

const region = (i, j) => (i > j ? 0 : i === j ? 1 : 2);

export function prob1x2(m) {
  const p = [0, 0, 0];
  m.forEach((row, i) => row.forEach((v, j) => (p[region(i, j)] += v)));
  return p;
}

export function blend(m, pMarket, weight) {
  if (!pMarket) return m;
  const pm = prob1x2(m);
  const factor = pm.map((p, k) => (p > 0 ? (weight * p + (1 - weight) * pMarket[k]) / p : 1));
  return normalize(m.map((row, i) => row.map((v, j) => v * factor[region(i, j)])));
}

export function expectedPoints(pred, m) {
  let s = 0;
  m.forEach((row, i) => row.forEach((v, j) => (s += v * points(pred, [i, j]))));
  return s;
}

// Mirror of frp.kicktipp: a score with another tendency within this many expected points of the best can be split
// by the pair (one each). Only other tendencies count.
export const SPLIT_TOLERANCE = 0.05;
const tendency = ([a, b]) => Math.sign(a - b);

// Every score, best first. Tie-break: higher probability, fewer total goals, fewer home goals.
function ranked(m, maxGoals) {
  const out = [];
  for (let i = 0; i <= maxGoals; i++) {
    for (let j = 0; j <= maxGoals; j++) {
      out.push({ score: [i, j], expectedPoints: expectedPoints([i, j], m), p: m[i][j] });
    }
  }
  const key = (c) => [-Math.round(c.expectedPoints * 1e9), -Math.round(c.p * 1e12), c.score[0] + c.score[1], c.score[0]];
  return out.sort((x, y) => {
    const a = key(x), b = key(y);
    for (let k = 0; k < a.length; k++) if (a[k] !== b[k]) return a[k] - b[k];
    return 0;
  });
}

// For each tendency other than the best's, its best score if it's almost as good: the pair can split the match.
export function splitOptions(m, maxGoals = 5, tolerance = SPLIT_TOLERANCE) {
  const [top, ...rest] = ranked(m, maxGoals);
  const seen = new Set([tendency(top.score)]), out = [];
  for (const c of rest) {
    const t = tendency(c.score);
    if (seen.has(t)) continue;
    seen.add(t);
    if (top.expectedPoints - c.expectedPoints <= tolerance + 1e-9) out.push(c);
  }
  return out;
}

// Next best score with the same tendency as the best (e.g. 0-4 next to 0-3): for the partner in the pairs pool.
export function partnerScore(m, maxGoals = 5) {
  const [top, ...rest] = ranked(m, maxGoals);
  return rest.find((c) => tendency(c.score) === tendency(top.score));
}

// Maximum expected points. Tie-break: higher probability, fewer total goals, fewer home goals.
export function bestPrediction(m, maxGoals = 5) {
  let best = null;
  for (let i = 0; i <= maxGoals; i++) {
    for (let j = 0; j <= maxGoals; j++) {
      const c = { score: [i, j], expectedPoints: expectedPoints([i, j], m), p: m[i][j] };
      const ep = Math.round(c.expectedPoints * 1e9), epB = best && Math.round(best.expectedPoints * 1e9);
      const p = Math.round(c.p * 1e12), pB = best && Math.round(best.p * 1e12);
      if (!best || ep > epB || (ep === epB && (p > pB || (p === pB && (i + j < best.score[0] + best.score[1]
          || (i + j === best.score[0] + best.score[1] && i < best.score[0])))))) {
        best = c;
      }
    }
  }
  return best;
}

export function top3(m) {
  return m.flatMap((row, i) => row.map((p, j) => ({ score: [i, j], p })))
    .sort((a, b) => b.p - a.p).slice(0, 3);
}

// Mirror of frp/model/knockout.py: result "after penalties" (90' + extra time + shootout goals).
const SHOOTOUTS = [[[4, 3], 0.24], [[4, 2], 0.17], [[5, 4], 0.13], [[3, 2], 0.10], [[5, 3], 0.08], [[3, 1], 0.07],
  [[6, 5], 0.06], [[4, 1], 0.03], [[7, 6], 0.03], [[3, 0], 0.03], [[8, 7], 0.01]];
const TOTAL_SHOOTOUTS = SHOOTOUTS.reduce((s, [, f]) => s + f, 0);
const EXTRA_TIME_FRACTION = 30 / 90;
const MAX_EXTRA_TIME_GOALS = 6;

// d: difference (home − away at 90') that leads to extra time; null if there can't be any.
export function finalMatrix(m90, lh, la, d, max = 15) {
  const n = max + 1, k = Math.min(m90.length, n);
  const out = Array.from({ length: n }, () => new Array(n).fill(0));
  if (d === null || d === undefined) {
    for (let i = 0; i < k; i++) for (let j = 0; j < k; j++) out[i][j] = m90[i][j];
    return normalize(out);
  }
  const px = poisson(lh * EXTRA_TIME_FRACTION, MAX_EXTRA_TIME_GOALS);
  const py = poisson(la * EXTRA_TIME_FRACTION, MAX_EXTRA_TIME_GOALS);
  const add = (a, b, v) => { out[Math.min(a, n - 1)][Math.min(b, n - 1)] += v; };
  for (let i = 0; i < k; i++) {
    for (let j = 0; j < k; j++) {
      const q = m90[i][j];
      if (q === 0) continue;
      if (i - j !== d) { out[i][j] += q; continue; }
      for (let x = 0; x <= MAX_EXTRA_TIME_GOALS; x++) {
        for (let y = 0; y <= MAX_EXTRA_TIME_GOALS; y++) {
          const qe = q * px[x] * py[y];
          const a = i + x, b = j + y;
          if (x !== y) { add(a, b, qe); continue; }
          for (const [[g, p], f] of SHOOTOUTS) {
            const weight = (qe * f) / TOTAL_SHOOTOUTS / 2;
            add(a + g, b + p, weight);
            add(a + p, b + g, weight);
          }
        }
      }
    }
  }
  return normalize(out);
}

// Mirror of frp.model.knockout.adjust_draws: draws × factor, renormalised (Champions League league phase; drift alarm).
export function adjustDraws(m, factor) {
  const a = m.map((row, i) => row.map((v, j) => (i === j ? v * factor : v)));
  const s = a.flat().reduce((x, y) => x + y, 0);
  return a.map((row) => row.map((v) => v / s));
}
