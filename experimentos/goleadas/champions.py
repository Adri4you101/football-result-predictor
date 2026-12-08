"""¿Se queda corto el modelo en goles/goleadas en la fase de liga de Champions? (walk-forward semanal)

Mide calibración (goles totales, diferencia ≥3) y los puntos Kicktipp si se escalan los λ por un factor
(a ambos equipos o solo al favorito). Uso: .venv/bin/python -m experimentos.goleadas.champions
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
FACTORES = (0.9, 1.0, 1.1, 1.2, 1.3, 1.5)

df = entrenamiento()
df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
todos = [p for p in cargar(ESPN / "Champions") if p.terminado and p.inicio_utc.date() >= DESDE
         and p.ronda in RONDAS_SIN_PRORROGA]
filas = []
semanas = {}
for p in todos:
    semanas.setdefault(_lunes(p.inicio_utc.date()), []).append(p)
for lunes in sorted(semanas):
    modelo = ajustar(df, fecha_ref=lunes, xi=0.0019)
    for p in semanas[lunes]:
        lh, la = lambdas(modelo, p.local, p.visitante, competicion=p.competicion, neutral=p.neutral)
        filas.append((lunes, lh, la, modelo.rho, resultado_kicktipp(p)))

i, j = np.indices((11, 11))
print(f"{len(filas)} partidos de fase de liga desde {DESDE}")
for temporada, filtro in (("2024/25", lambda d: d < date(2025, 7, 1)), ("2025/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
                          ("2026/27", lambda d: d >= date(2026, 7, 1)), ("todo", lambda d: True)):
    sub = [f for f in filas if filtro(f[0])]
    if not sub:
        continue
    m = [ajustar_empates(matriz(lh, la, rho), FACTOR_EMPATE_LIGA_CHAMPIONS) for _, lh, la, rho, _ in sub]
    reales = [r for *_, r in sub]
    goles_prev = np.mean([(x * (i + j)).sum() for x in m])
    goles_real = np.mean([a + b for a, b in reales])
    g3_prev = np.mean([x[np.abs(i - j) >= 3].sum() for x in m])
    g3_real = np.mean([abs(a - b) >= 3 for a, b in reales])
    print(f"\n{temporada}: {len(sub)} partidos | goles previstos {goles_prev:.2f} reales {goles_real:.2f} | "
          f"P(dif≥3) prevista {g3_prev:.1%} real {g3_real:.1%}")
    for modo in ("ambos", "favorito"):
        linea = []
        for k in FACTORES:
            pts = []
            for (_, lh, la, rho, real) in sub:
                if modo == "ambos":
                    a, b = lh * k, la * k
                else:
                    a, b = (lh * k, la) if lh >= la else (lh, la * k)
                x = ajustar_empates(matriz(a, b, rho), FACTOR_EMPATE_LIGA_CHAMPIONS)
                pts.append(puntos(mejor_pronostico(x)[0], real))
            linea.append(f"×{k}: {np.mean(pts):.3f}")
        print(f"  puntos ({modo}): " + " | ".join(linea))

# Separar más a favorito y débil sin cambiar mucho el total: λ_l·r^s, λ_v·r^-s con r = √(λ_l/λ_v)
print("\nSeparación favorito/débil (s): calibración de dif≥3 y puntos, por temporada")
for s in (0.0, 0.2, 0.4, 0.6, 0.8):
    res = []
    for temporada, filtro in (("24/25", lambda d: d < date(2025, 7, 1)), ("25/26", lambda d: date(2025, 7, 1) <= d < date(2026, 7, 1)),
                              ("26/27", lambda d: d >= date(2026, 7, 1)), ("todo", lambda d: True)):
        sub = [f for f in filas if filtro(f[0])]
        pts, g3 = [], []
        for (_, lh, la, rho, real) in sub:
            r = (lh / la) ** 0.5
            x = ajustar_empates(matriz(lh * r ** s, la * r ** -s, rho), FACTOR_EMPATE_LIGA_CHAMPIONS)
            pts.append(puntos(mejor_pronostico(x)[0], real))
            g3.append(x[np.abs(i - j) >= 3].sum())
        res.append(f"{temporada} {np.mean(pts):.3f} (dif≥3 {np.mean(g3):.1%})")
    print(f"  s={s}: " + " | ".join(res))
