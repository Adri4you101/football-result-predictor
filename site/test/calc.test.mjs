import { test } from "node:test";
import assert from "node:assert/strict";
import { matrix, blend, points, bestPrediction, splitOptions, partnerScore, top3, prob1x2, finalMatrix } from "../calc.js";
import { formatTime, formatDayTime } from "../format.js";

const table = [
  [[2, 1], [2, 1], 6], [[2, 1], [3, 2], 3], [[2, 1], [1, 0], 3], [[2, 1], [2, 0], 2],
  [[2, 1], [1, 2], 0], [[1, 1], [1, 1], 6], [[1, 1], [0, 0], 3], [[1, 1], [1, 0], 0], [[0, 2], [1, 3], 3],
];

test("points: same table as Python", () => {
  for (const [pred, actual, exp] of table) assert.equal(points(pred, actual), exp, `${pred} vs ${actual}`);
});

test("bestPrediction: a tie at 2.40 goes to the one with fewest goals", () => {
  const m = Array.from({ length: 11 }, () => new Array(11).fill(0));
  m[1][1] = 0.2;
  for (const [i, j] of [[1, 0], [2, 1], [2, 0], [3, 1], [3, 0]]) m[i][j] = 0.16;
  const { score, expectedPoints } = bestPrediction(m);
  assert.deepEqual(score, [1, 0]);
  assert.ok(Math.abs(expectedPoints - 2.4) < 1e-9);
});

test("matrix sums to 1 and matches Python in a known case", () => {
  const m = matrix(1.4, 1.1, -0.05);
  const s = m.flat().reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(s - 1) < 1e-9);
  const [p1, px, p2] = prob1x2(m);
  assert.ok(Math.abs(p1 + px + p2 - 1) < 1e-9);
  // values of frp.model.dixon_coles.matrix(1.4, 1.1, -0.05)
  assert.ok(Math.abs(m[0][0] - 0.088405570837) < 1e-9);
  assert.ok(Math.abs(m[1][1] - 0.132731483792) < 1e-9);
  assert.ok(Math.abs(m[2][1] - 0.088487655861) < 1e-9);
});

test("blend with weight 0 gives the market, and top3 is sorted", () => {
  const m = blend(matrix(1.5, 1.0, -0.05), [0.3, 0.3, 0.4], 0);
  prob1x2(m).forEach((p, k) => assert.ok(Math.abs(p - [0.3, 0.3, 0.4][k]) < 1e-9));
  const t = top3(m);
  assert.equal(t.length, 3);
  assert.ok(t[0].p >= t[1].p && t[1].p >= t[2].p);
});

test("formatTime: UTC to Madrid time (winter and summer)", () => {
  assert.equal(formatTime("2026-12-08T20:00:00Z"), "Tue 21:00");
  assert.equal(formatTime("2026-08-15T19:00:00Z"), "Sat 21:00");
});

test("finalMatrix: parity with frp.model.knockout.final_matrix", () => {
  const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} vs ${b}`);
  const a = finalMatrix(matrix(1.3, 1.2, -0.05), 1.3, 1.2, 0);
  assert.equal(a.length, 16);
  close(a[2][1], 0.109999887907); close(a[5][4], 0.013089119102); close(a[1][0], 0.116972423521); close(a[8][7], 0.002946544705);
  let draws = 0;
  for (let i = 0; i < 16; i++) draws += a[i][i];
  assert.ok(draws < 1e-8);
  const b = finalMatrix(matrix(1.6, 1.0, -0.05), 1.6, 1.0, 2);
  close(b[4][1], 0.033543406352); close(b[3][0], 0.072017674945); close(b[6][3], 0.007307427013); close(b[1][1], 0.124779771856);
  assert.equal(b[3][1], 0);
  assert.deepEqual(bestPrediction(a, 9).score, [1, 0]);
  const noExtraTime = finalMatrix(matrix(1.3, 1.2, -0.05), 1.3, 1.2, null);
  close(noExtraTime[1][1], matrix(1.3, 1.2, -0.05)[1][1]);
});

test("formatDayTime: Madrid day, date and time", () => {
  assert.equal(formatDayTime("2026-12-12T20:00:00Z"), "Sat 12 Dec 21:00");
  assert.equal(formatDayTime("2026-08-15T19:00:00Z"), "Sat 15 Aug 21:00");
});

test("splitOptions: same as Python (other tendencies only, the best score of each)", () => {
  const zeros = () => Array.from({ length: 11 }, () => Array(11).fill(0));
  const close = zeros();
  [close[2][1], close[1][2], close[1][1], close[0][0]] = [0.31, 0.28, 0.21, 0.2];
  assert.deepEqual(splitOptions(close).map((o) => o.score), [[1, 1]]);
  const homeWins = zeros();
  homeWins[1][1] = 0.2;
  for (const [i, j] of [[1, 0], [2, 1], [2, 0], [3, 1], [3, 0]]) homeWins[i][j] = 0.16;
  assert.deepEqual(splitOptions(homeWins), []);
});

test("partnerScore: next best with the same tendency (same as Python)", () => {
  const m = Array.from({ length: 11 }, () => Array(11).fill(0));
  m[1][1] = 0.2;
  for (const [i, j] of [[1, 0], [2, 1], [2, 0], [3, 1], [3, 0]]) m[i][j] = 0.16;
  assert.deepEqual(partnerScore(m).score, [2, 0]);
});

test("adjustDraws: same as Python's adjust_draws, and the drift draw factor gives Python's pick", async () => {
  const { adjustDraws } = await import("../calc.js");
  const m = adjustDraws(matrix(1.4, 1.1, -0.05), 1.1);
  // frp.model.knockout.adjust_draws(matrix(1.4, 1.1, -0.05), 1.1)
  assert.ok(Math.abs(m[1][1] - 0.1420418626) < 1e-9 && Math.abs(m[2][1] - 0.0860859774) < 1e-9);
  // frp.prediction._entry(..., odds (2.0, 3.4, 3.8), weight 0.5, draw_factor=1.25): best 1-1, 1.44 pts, X 32.56%
  const inv = [1 / 2.0, 1 / 3.4, 1 / 3.8];
  const s = inv[0] + inv[1] + inv[2];
  const m90 = adjustDraws(blend(matrix(1.4, 1.1, -0.05), inv.map((v) => v / s), 0.5), 1.25);
  const best = bestPrediction(m90);
  assert.deepEqual(best.score, [1, 1]);
  assert.ok(Math.abs(best.expectedPoints - 1.44) < 0.005);
  assert.ok(Math.abs(prob1x2(m90)[1] - 0.3256) < 0.0001);
});
