"""Backtest con validación temporal: cada semana se ajusta solo con partidos anteriores."""
import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from frp.kicktipp import Marcador, mejor_pronostico, puntos
from frp.modelo.dixon_coles import ajustar, lambdas, matriz
from frp.modelo.mercado import Prob1X2, mezclar, prob_1x2, prob_implicitas

PESOS = tuple(i / 10 for i in range(11))


@dataclass
class Resumen:
    n: int
    acierto_1x2: float
    acierto_exacto: float
    puntos_medios: float
    log_loss: float


@dataclass
class Prediccion:
    fecha: date
    local: str
    visitante: str
    matriz: np.ndarray
    p_mercado: Prob1X2 | None
    real: Marcador


def _signo(m: Marcador) -> int:
    return (m[0] > m[1]) - (m[0] < m[1])


def _indice_1x2(m: Marcador) -> int:
    return {1: 0, 0: 1, -1: 2}[_signo(m)]


def resumir(picks: list[Marcador], probs: list[Prob1X2], reales: list[Marcador]) -> Resumen:
    n = len(reales)
    if n == 0:
        return Resumen(0, math.nan, math.nan, math.nan, math.nan)
    return Resumen(
        n=n,
        acierto_1x2=sum(_signo(p) == _signo(r) for p, r in zip(picks, reales)) / n,
        acierto_exacto=sum(p == r for p, r in zip(picks, reales)) / n,
        puntos_medios=sum(puntos(p, r) for p, r in zip(picks, reales)) / n,
        log_loss=-sum(math.log(max(pr[_indice_1x2(r)], 1e-12)) for pr, r in zip(probs, reales)) / n,
    )


def _lunes(d: date) -> date:
    return d - timedelta(days=d.weekday())


def predicciones(partidos: pd.DataFrame, desde: date, xi: float = 0.0019) -> list[Prediccion]:
    df = partidos.copy()
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    objetivo = df[df["fecha"] >= desde]
    salida = []
    for lunes, semana in objetivo.groupby(objetivo["fecha"].map(_lunes), sort=True):
        modelo = ajustar(df, fecha_ref=lunes, xi=xi)
        for f in semana.itertuples():
            lh, la = lambdas(modelo, f.local, f.visitante)
            salida.append(Prediccion(f.fecha, f.local, f.visitante, matriz(lh, la, modelo.rho),
                                     prob_implicitas(f.cuota_1, f.cuota_x, f.cuota_2),
                                     (int(f.goles_local), int(f.goles_visitante))))
    return salida


def evaluar(preds: list[Prediccion], peso_modelo: float) -> Resumen:
    picks, probs = [], []
    for p in preds:
        m = mezclar(p.matriz, p.p_mercado, peso_modelo)
        picks.append(mejor_pronostico(m)[0])
        probs.append(prob_1x2(m))
    return resumir(picks, probs, [p.real for p in preds])


def evaluar_ingenuo(preds: list[Prediccion]) -> Resumen:
    """2-1 al favorito del mercado (1-2 si es el visitante), 1-1 si no hay cuotas o el empate es favorito."""
    picks, probs = [], []
    for p in preds:
        pm = p.p_mercado
        if pm is None or pm[1] >= max(pm[0], pm[2]):
            picks.append((1, 1))
        else:
            picks.append((2, 1) if pm[0] >= pm[2] else (1, 2))
        probs.append(pm or (1 / 3, 1 / 3, 1 / 3))
    return resumir(picks, probs, [p.real for p in preds])


def backtest(partidos: pd.DataFrame, desde: date, peso_modelo: float, xi: float = 0.0019) -> Resumen:
    return evaluar(predicciones(partidos, desde, xi), peso_modelo)


def elegir_peso(preds: list[Prediccion], pesos=PESOS) -> tuple[float, dict[float, Resumen]]:
    resultados = {w: evaluar(preds, w) for w in pesos}
    mejor = max(pesos, key=lambda w: (round(resultados[w].puntos_medios, 9), -resultados[w].log_loss))
    return mejor, resultados


def dividir(preds: list[Prediccion], corte: date) -> tuple[list[Prediccion], list[Prediccion]]:
    """Separa en (antes de corte, desde corte): elegir el peso con unos partidos y medir con otros."""
    return [p for p in preds if p.fecha < corte], [p for p in preds if p.fecha >= corte]
