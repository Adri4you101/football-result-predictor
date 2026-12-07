import { test } from "node:test";
import assert from "node:assert/strict";
import { matriz, mezclar, puntos, mejorPronostico, top3, prob1x2 } from "../calculo.js";
import { formatoHora } from "../formato.js";

const tabla = [
  [[2, 1], [2, 1], 6], [[2, 1], [3, 2], 3], [[2, 1], [1, 0], 3], [[2, 1], [2, 0], 2],
  [[2, 1], [1, 2], 0], [[1, 1], [1, 1], 6], [[1, 1], [0, 0], 3], [[1, 1], [1, 0], 0], [[0, 2], [1, 3], 3],
];

test("puntos: misma tabla que Python", () => {
  for (const [pred, real, esp] of tabla) assert.equal(puntos(pred, real), esp, `${pred} vs ${real}`);
});

test("mejorPronostico: empate a 2,40 lo gana el de menos goles", () => {
  const m = Array.from({ length: 11 }, () => new Array(11).fill(0));
  m[1][1] = 0.2;
  for (const [i, j] of [[1, 0], [2, 1], [2, 0], [3, 1], [3, 0]]) m[i][j] = 0.16;
  const { marcador, puntosEsperados } = mejorPronostico(m);
  assert.deepEqual(marcador, [1, 0]);
  assert.ok(Math.abs(puntosEsperados - 2.4) < 1e-9);
});

test("matriz suma 1 y coincide con Python en un caso conocido", () => {
  const m = matriz(1.4, 1.1, -0.05);
  const s = m.flat().reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(s - 1) < 1e-9);
  const [p1, px, p2] = prob1x2(m);
  assert.ok(Math.abs(p1 + px + p2 - 1) < 1e-9);
  // valores de frp.modelo.dixon_coles.matriz(1.4, 1.1, -0.05)
  assert.ok(Math.abs(m[0][0] - 0.088405570837) < 1e-9);
  assert.ok(Math.abs(m[1][1] - 0.132731483792) < 1e-9);
  assert.ok(Math.abs(m[2][1] - 0.088487655861) < 1e-9);
});

test("mezclar con peso 0 da el mercado y top3 ordenado", () => {
  const m = mezclar(matriz(1.5, 1.0, -0.05), [0.3, 0.3, 0.4], 0);
  prob1x2(m).forEach((p, k) => assert.ok(Math.abs(p - [0.3, 0.3, 0.4][k]) < 1e-9));
  const t = top3(m);
  assert.equal(t.length, 3);
  assert.ok(t[0].p >= t[1].p && t[1].p >= t[2].p);
});

test("formatoHora: UTC a hora de Madrid (invierno y verano)", () => {
  assert.equal(formatoHora("2026-12-08T20:00:00Z"), "mar 21:00");
  assert.equal(formatoHora("2026-08-15T19:00:00Z"), "sáb 21:00");
});

import { matrizFinal } from "../calculo.js";

test("matrizFinal: paridad con frp.modelo.eliminatoria.matriz_final", () => {
  const cerca = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} vs ${b}`);
  const a = matrizFinal(matriz(1.3, 1.2, -0.05), 1.3, 1.2, 0);
  assert.equal(a.length, 16);
  cerca(a[2][1], 0.109999887907); cerca(a[5][4], 0.013089119102); cerca(a[1][0], 0.116972423521); cerca(a[8][7], 0.002946544705);
  let empates = 0;
  for (let i = 0; i < 16; i++) empates += a[i][i];
  assert.ok(empates < 1e-8);
  const b = matrizFinal(matriz(1.6, 1.0, -0.05), 1.6, 1.0, 2);
  cerca(b[4][1], 0.033543406352); cerca(b[3][0], 0.072017674945); cerca(b[6][3], 0.007307427013); cerca(b[1][1], 0.124779771856);
  assert.equal(b[3][1], 0);
  assert.deepEqual(mejorPronostico(a, 9).marcador, [1, 0]);
  const sinProrroga = matrizFinal(matriz(1.3, 1.2, -0.05), 1.3, 1.2, null);
  cerca(sinProrroga[1][1], matriz(1.3, 1.2, -0.05)[1][1]);
});

import { formatoDiaHora } from "../formato.js";

test("formatoDiaHora: día, fecha y hora de Madrid", () => {
  assert.equal(formatoDiaHora("2026-12-12T20:00:00Z"), "sáb 12 dic 21:00");
  assert.equal(formatoDiaHora("2026-08-15T19:00:00Z"), "sáb 15 ago 21:00");
});
