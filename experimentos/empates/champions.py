"""5. Champions, fase de liga (sin prórroga: el resultado a 90' es el que puntúa). El modelo conjunto
sobreestima los empates: ¿ganaría algo desinflando la diagonal? Elegir k en 2025/26 y medir en 2026/27
(y 2024/25). Solo modelo: ESPN no guarda cuotas pasadas.

Uso: .venv/bin/python experimentos/empates/champions.py
"""
import math

import numpy as np

from comun import CABECERA, bootstrap_dif, fila, medir, preds_espn, puntos_por_partido
from correcciones import inflar_diagonal, mejor
from frp.modelo.dixon_coles import matriz

FASE_LIGA = ("league-phase", "group-stage")


def main():
    ps = [p for p in preds_espn() if p.competicion == "Champions" and p.ronda in FASE_LIGA]
    por_t = {t: [p for p in ps if p.temporada == t] for t in ("2024/25", "2025/26", "2026/27")}
    base = lambda p: matriz(p.lh, p.la, p.rho)
    pick = lambda p, m: mejor(m)
    print(f"# Champions, fase de liga ({len(ps)} partidos; resultado a 90' = el que puntúa)\n")
    print(CABECERA)
    for t, q in por_t.items():
        print(fila(f"Base {t}", medir(q, base, pick)))
    goles = np.mean([sum(p.real) for p in ps])
    print(f"\nGoles por partido reales {goles:.2f}; previstos {np.mean([p.lh + p.la for p in ps]):.2f}")
    print("\nSelección de k (×diagonal) en 2025/26:\n")
    print(CABECERA.replace("Variante", "k"))
    res = {}
    for k in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1):
        f = lambda p, k=k: inflar_diagonal(base(p), k)
        res[k] = medir(por_t["2025/26"], f, pick)
        ll = -np.mean([math.log(f(p)[p.real]) for p in por_t["2025/26"]])
        print(fila(str(k).replace(".", ","), res[k]) + f" ll marcador {ll:.4f}")
    for crit, clave in (("puntos", lambda k: (round(res[k].pts, 9), -res[k].logloss)), ("log-loss 1X2", lambda k: -res[k].logloss)):
        k = max(res, key=clave)
        f = lambda p, k=k: inflar_diagonal(base(p), k)
        print(f"\nElegido por {crit}: k = {k}. Fuera de muestra:\n")
        print(CABECERA)
        for t in ("2026/27", "2024/25"):
            q = por_t[t]
            print(fila(t, medir(q, f, pick)))
            d = bootstrap_dif(puntos_por_partido(q, f, pick), puntos_por_partido(q, base, pick))
            print(f"Δ puntos/partido {t}: {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]")


if __name__ == "__main__":
    main()
