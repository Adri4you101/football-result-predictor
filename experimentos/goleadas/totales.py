"""¿Se quedan cortos los goles totales en la fase de liga de Champions? (walk-forward semanal, sin futuro)

Uso: .venv/bin/python -m experimentos.goleadas.totales
"""
from datetime import date

import numpy as np
import pandas as pd

from frp.cli import ESPN, entrenamiento
from frp.datos.espn import cargar, resultado_kicktipp
from frp.evaluacion import _lunes
from frp.kicktipp import mejor_pronostico, puntos
from frp.modelo.dixon_coles import ajustar, lambdas, matriz
from frp.modelo.eliminatoria import FACTOR_EMPATE_LIGA_CHAMPIONS, RONDAS_SIN_PRORROGA, ajustar_empates

DESDE = date(2024, 7, 1)
df = entrenamiento()
df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
todos = [p for p in cargar(ESPN / "Champions") if p.terminado and p.inicio_utc.date() >= DESDE
         and p.ronda in RONDAS_SIN_PRORROGA]
semanas = {}
for p in todos:
    semanas.setdefault(_lunes(p.inicio_utc.date()), []).append(p)
filas = []
for lunes in sorted(semanas):
    modelo = ajustar(df, fecha_ref=lunes, xi=0.0019)
    for p in semanas[lunes]:
        lh, la = lambdas(modelo, p.local, p.visitante, competicion=p.competicion, neutral=p.neutral)
        filas.append((lunes, lh, la, modelo.rho, resultado_kicktipp(p)))

I, J = np.indices((11, 11))
T = I + J
TEMPORADAS = (("24/25", lambda d: d < date(2025, 7, 1)), ("25/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
              ("26/27", lambda d: d >= date(2026, 7, 1)), ("todo", lambda d: True))


def mat(lh, la, rho, k=1.0):
    return ajustar_empates(matriz(lh * k, la * k, rho), FACTOR_EMPATE_LIGA_CHAMPIONS)


print(f"{len(filas)} partidos de fase de liga (Champions) desde {DESDE}\n")
print("1) Calibración (previsto → real)")
for nombre, f in TEMPORADAS:
    sub = [x for x in filas if f(x[0])]
    ms = [mat(lh, la, rho) for _, lh, la, rho, _ in sub]
    r = [x[4] for x in sub]
    def comp(prev, real):
        return f"{np.mean(prev):.2f}→{np.mean(real):.2f}" if prev[0] > 1 else f"{np.mean(prev):.0%}→{np.mean(real):.0%}"
    print(f"  {nombre} ({len(sub)}): goles {comp([(m*T).sum() for m in ms], [a+b for a,b in r])} | "
          f">2,5 {comp([m[T>2].sum() for m in ms], [a+b>2 for a,b in r])} | "
          f">3,5 {comp([m[T>3].sum() for m in ms], [a+b>3 for a,b in r])} | "
          f"≤1 gol {comp([m[T<=1].sum() for m in ms], [a+b<=1 for a,b in r])} | "
          f"marcan los dos {comp([m[(I>0)&(J>0)].sum() for m in ms], [a>0 and b>0 for a,b in r])}")

print("\n2) Goles del marcador recomendado frente a los reales")
for nombre, f in TEMPORADAS:
    sub = [x for x in filas if f(x[0])]
    picks = [mejor_pronostico(mat(lh, la, rho))[0] for _, lh, la, rho, _ in sub]
    print(f"  {nombre}: recomendado {np.mean([a+b for a,b in picks]):.2f} goles, reales {np.mean([a+b for a,b in (x[4] for x in sub)]):.2f}; "
          "más recomendados: " + ", ".join(f"{a}-{b} ({n})" for (a, b), n in pd.Series(picks).value_counts().head(4).items()))

print("\n3) Factor de goles k (λ local y visitante ×k): log-verosimilitud del marcador exacto (más alto = mejor) y puntos")
for nombre, f in TEMPORADAS:
    sub = [x for x in filas if f(x[0])]
    linea = []
    for k in (1.0, 1.05, 1.1, 1.15, 1.2, 1.3):
        ll = np.mean([np.log(mat(lh, la, rho, k)[min(a, 10), min(b, 10)]) for _, lh, la, rho, (a, b) in sub])
        pts = np.mean([puntos(mejor_pronostico(mat(lh, la, rho, k))[0], real) for _, lh, la, rho, real in sub])
        linea.append(f"×{k}: {ll:.3f} / {pts:.2f}")
    print(f"  {nombre}: " + " | ".join(linea))

print("\n4) Factor elegido con temporadas anteriores, medido en la siguiente (fuera de muestra)")
ks = np.arange(0.9, 1.41, 0.025)
for entreno, prueba in (("24/25", "25/26"), ("24/25+25/26", "26/27")):
    fe = {"24/25": TEMPORADAS[0][1], "24/25+25/26": lambda d: d < date(2026, 7, 1)}[entreno]
    fp = {"25/26": TEMPORADAS[1][1], "26/27": TEMPORADAS[2][1]}[prueba]
    sub_e = [x for x in filas if fe(x[0])]
    sub_p = [x for x in filas if fp(x[0])]
    k_ll = max(ks, key=lambda k: np.mean([np.log(mat(lh, la, rho, k)[min(a, 10), min(b, 10)]) for _, lh, la, rho, (a, b) in sub_e]))
    base = [puntos(mejor_pronostico(mat(lh, la, rho))[0], r) for _, lh, la, rho, r in sub_p]
    con = [puntos(mejor_pronostico(mat(lh, la, rho, k_ll))[0], r) for _, lh, la, rho, r in sub_p]
    d = np.array(con) - np.array(base)
    rng = np.random.default_rng(0)
    boot = [rng.choice(d, len(d)).mean() for _ in range(2000)]
    print(f"  k elegido en {entreno}: ×{k_ll:.3f} → en {prueba}: {np.mean(base):.3f} → {np.mean(con):.3f} pts "
          f"(dif {d.mean():+.3f}, IC95% [{np.percentile(boot, 2.5):+.3f}; {np.percentile(boot, 97.5):+.3f}])")

print("\n5) Resultados reales más frecuentes y alternativa «sumar un gol» al marcador recomendado")
reales = pd.Series([x[4] for x in filas]).value_counts()
print("  reales: " + ", ".join(f"{a}-{b} {n/len(filas):.1%}" for (a, b), n in reales.head(8).items()))
for nombre, regla in (("recomendado", lambda a, b: (a, b)), ("+1 al ganador (2-1→3-1)", lambda a, b: (a + (a > b), b + (b > a))),
                      ("+1 a cada uno (2-1→3-2)", lambda a, b: (a + 1, b + 1))):
    pts = [puntos(regla(*mejor_pronostico(mat(lh, la, rho))[0]), r) for _, lh, la, rho, r in filas]
    print(f"  {nombre}: {np.mean(pts):.3f} pts/partido")
