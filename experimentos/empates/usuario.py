"""4. Impacto en los pronósticos reales de Adrián: ¿cuántos puntos habría ganado o perdido aplicando reglas de
empate en vez de su pronóstico? Solo imprime agregados (los datos son privados y no se versionan).

Uso: .venv/bin/python experimentos/empates/usuario.py /ruta/a/mis_pronosticos.csv
"""
import csv
import sys
from datetime import date

from frp.cli import ESPN, entrenamiento, historico
from frp.datos.espn import cargar
from frp.evaluacion import matriz_evaluada, predicciones, predicciones_espn
from frp.kicktipp import mejor_pronostico, puntos, puntos_esperados
from frp.modelo.mercado import prob_1x2

from comun import PESO, signo
from correcciones import mejor

RUTA = "data/privado/mis_pronosticos.csv"  # relativa a la raíz del repo; ignorada por git


def par(s):
    return tuple(map(int, s.split("-")))


def mejor_empate(m):
    return max(((k, k) for k in range(4)), key=lambda s: puntos_esperados(s, m))


def cargar_filas(ruta):
    mias = list(csv.DictReader(open(ruta)))
    liga = {(p.local, p.visitante): p for p in predicciones(historico(), desde=date(2026, 8, 1))}
    ucl_todos = [p for p in cargar(ESPN / "Champions") if p.inicio_utc.date() >= date(2026, 9, 1)]
    ucl = {(p.local, p.visitante): p for p in predicciones_espn(entrenamiento(), ucl_todos, desde=date(2026, 9, 1))}
    filas, sin = [], 0
    for f in mias:
        p = (liga if f["competicion"] == "LaLiga" else ucl).get((f["local"], f["visitante"]))
        if p is None or par(f["resultado"]) != p.real:
            sin += 1
            continue
        m = matriz_evaluada(p, PESO)
        mg = 9 if p.prorroga else 5
        filas.append(dict(comp=f["competicion"], tu=par(f["pronostico"]), real=p.real, m=m,
                          mod=mejor_pronostico(m, max_goles=mg)[0], px=prob_1x2(m)[1], ko=p.prorroga is not None))
    return filas, sin


def main():
    filas, sin = cargar_filas(sys.argv[1] if len(sys.argv) > 1 else RUTA)
    print(f"Emparejados {len(filas)} pronósticos (sin emparejar: {sin})\n")
    reglas = {
        "Si el modelo recomienda empate, poner su empate": lambda x: x["mod"] if signo(x["mod"]) == 0 else x["tu"],
        "Si riesgo de empate alto (P(X) ≥ 28%), poner el mejor empate": lambda x: mejor_empate(x["m"]) if x["px"] >= 0.28 else x["tu"],
        "Si riesgo alto (≥ 28%) y al mejor empate le faltan ≤ 0,08 puntos esperados, ponerlo": (
            lambda x: mejor(x["m"], 0.08) if x["px"] >= 0.28 and signo(mejor(x["m"], 0.08)) == 0 else x["tu"]),
        "Si al mejor empate le faltan ≤ 0,08 puntos esperados, ponerlo (bonus)": (
            lambda x: mejor(x["m"], 0.08) if not x["ko"] and signo(mejor(x["m"], 0.08)) == 0 else x["tu"]),
        "Sus empates con riesgo bajo (P(X) < 23%) → marcador del modelo": (
            lambda x: x["mod"] if signo(x["tu"]) == 0 and x["px"] < 0.23 else x["tu"]),
        "Todos sus empates → marcador del modelo": lambda x: x["mod"] if signo(x["tu"]) == 0 else x["tu"],
        "Seguir siempre al modelo": lambda x: x["mod"],
    }
    for comp in ("LaLiga", "Champions"):
        F = [x for x in filas if x["comp"] == comp]
        n = len(F)
        pt = sum(puntos(x["tu"], x["real"]) for x in F)
        emp_tu = [x for x in F if signo(x["tu"]) == 0]
        print(f"## {comp}: {n} partidos, {pt} puntos ({pt / n:.2f}/partido)\n")
        print(f"- Empates reales: {sum(signo(x['real']) == 0 for x in F)} ({sum(signo(x['real']) == 0 for x in F) / n:.0%}); "
              f"Adrián pone empate {len(emp_tu)} veces ({len(emp_tu) / n:.0%}), acierta {sum(signo(x['real']) == 0 for x in emp_tu)} "
              f"y saca {sum(puntos(x['tu'], x['real']) for x in emp_tu)} puntos con ellos "
              f"({sum(puntos(x['tu'], x['real']) for x in emp_tu) / max(len(emp_tu), 1):.2f}/pronóstico); "
              f"el modelo pone empate {sum(signo(x['mod']) == 0 for x in F)} veces.")
        if emp_tu:
            print(f"- P(X) media del modelo en los partidos donde Adrián puso empate: {sum(x['px'] for x in emp_tu) / len(emp_tu):.0%} "
                  f"(media general {sum(x['px'] for x in F) / n:.0%}).")
        alto = [x for x in F if x["px"] >= 0.28]
        print(f"- Partidos con riesgo alto (≥ 28%): {len(alto)}; empates reales en ellos {sum(signo(x['real']) == 0 for x in alto)}; "
              f"Adrián puso empate en {sum(signo(x['tu']) == 0 for x in alto)}.\n")
        print("| Regla aplicada sobre sus pronósticos | Cambia | Puntos | Δ frente a Adrián | Pts/partido |")
        print("|---|---|---|---|---|")
        for nombre, r in reglas.items():
            nuevos = [r(x) for x in F]
            p2 = sum(puntos(a, x["real"]) for a, x in zip(nuevos, F))
            cambia = sum(a != x["tu"] for a, x in zip(nuevos, F))
            print(f"| {nombre} | {cambia} | {p2} | {p2 - pt:+d} | {p2 / n:.2f} |".replace(".", ","))
        print()


if __name__ == "__main__":
    main()
