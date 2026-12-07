"""Backtest con validación temporal: cada semana se ajusta solo con partidos anteriores."""
import math
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from frp.kicktipp import Marcador, mejor_pronostico, puntos
from frp.modelo.dixon_coles import ajustar, lambdas, matriz
from frp.modelo.mercado import Prob1X2, matriz_mercado_goles, mezclar, prob_1x2, prob_implicitas, prob_mas25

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
    prorroga: tuple[float, float, int] | None = None  # (λ local, λ visitante, diferencia) si puede haber prórroga
    p_mas25: float | None = None  # P(más de 2,5 goles) de las cuotas, para el modelo en prueba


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
                                     (int(f.goles_local), int(f.goles_visitante)),
                                     p_mas25=prob_mas25(getattr(f, "cuota_mas25", None), getattr(f, "cuota_menos25", None))))
    return salida


def matriz_evaluada(p: Prediccion, peso_modelo: float) -> np.ndarray:
    """Mezcla con el mercado a 90' (las cuotas son de 1X2 a 90') y después aplica prórroga y penaltis."""
    from frp.modelo.eliminatoria import matriz_final
    m = mezclar(p.matriz, p.p_mercado, peso_modelo)
    return matriz_final(m, *p.prorroga) if p.prorroga else m


def evaluar(preds: list[Prediccion], peso_modelo: float) -> Resumen:
    picks, probs = [], []
    for p in preds:
        m = matriz_evaluada(p, peso_modelo)
        picks.append(mejor_pronostico(m)[0])
        probs.append(prob_1x2(m))
    return resumir(picks, probs, [p.real for p in preds])


def evaluar_en_prueba(preds: list[Prediccion], peso_modelo: float) -> tuple[Resumen, Resumen]:
    """Modelo en prueba «cuotas 1X2 + más/menos 2,5» frente a producción, en los mismos partidos
    (solo los que tienen cuotas de goles)."""
    con = [(p, matriz_mercado_goles(p.p_mercado, p.p_mas25)) for p in preds]
    con = [(p, m) for p, m in con if m is not None]
    prueba = resumir([mejor_pronostico(m)[0] for _, m in con], [prob_1x2(m) for _, m in con], [p.real for p, _ in con])
    return prueba, evaluar([p for p, _ in con], peso_modelo)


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


def evaluar_fijo(preds: list[Prediccion], marcador: Marcador) -> Resumen:
    """Referencia: poner siempre el mismo marcador (probabilidades uniformes para el log-loss)."""
    return resumir([marcador] * len(preds), [(1 / 3, 1 / 3, 1 / 3)] * len(preds), [p.real for p in preds])


def backtest(partidos: pd.DataFrame, desde: date, peso_modelo: float, xi: float = 0.0019) -> Resumen:
    return evaluar(predicciones(partidos, desde, xi), peso_modelo)


def elegir_peso(preds: list[Prediccion], pesos=PESOS) -> tuple[float, dict[float, Resumen]]:
    resultados = {w: evaluar(preds, w) for w in pesos}
    mejor = max(pesos, key=lambda w: (round(resultados[w].puntos_medios, 9), -resultados[w].log_loss))
    return mejor, resultados


def dividir(preds: list[Prediccion], corte: date) -> tuple[list[Prediccion], list[Prediccion]]:
    """Separa en (antes de corte, desde corte): elegir el peso con unos partidos y medir con otros."""
    return [p for p in preds if p.fecha < corte], [p for p in preds if p.fecha >= corte]


DIAS_MAX_IDA = 60


def buscar_ida(partidos: list, vuelta) -> tuple[int, int] | None:
    """Resultado de la ida (orientación de la ida) de ESTA eliminatoria: misma ronda, los mismos dos
    equipos con los papeles cambiados y como mucho DIAS_MAX_IDA antes. La más reciente si hubiera varias."""
    candidatas = [p for p in partidos
                  if p.competicion == vuelta.competicion and p.pierna == 1 and p.ronda == vuelta.ronda
                  and p.local == vuelta.visitante and p.visitante == vuelta.local and p.goles_local is not None
                  and timedelta(0) < vuelta.inicio_utc - p.inicio_utc <= timedelta(days=DIAS_MAX_IDA)]
    if not candidatas:
        return None
    ida = max(candidatas, key=lambda p: p.inicio_utc)
    return ida.goles_local, ida.goles_visitante


def matriz_partido(modelo, p, todos: list):
    """(matriz a 90', parámetros de prórroga o None, ida, aviso) de un partido ESPN."""
    from frp.modelo.eliminatoria import (FACTOR_EMPATE_LIGA_CHAMPIONS, RONDAS_SIN_PRORROGA, ajustar_empates,
                                         diferencia_prorroga)
    lh, la = lambdas(modelo, p.local, p.visitante, competicion=p.competicion, neutral=p.neutral)
    ida = buscar_ida(todos, p) if p.pierna == 2 else None
    aviso = "Ida desconocida: predicción solo a 90'" if p.pierna == 2 and ida is None else None
    d = diferencia_prorroga(p.ronda, p.pierna, ida)
    m90 = matriz(lh, la, modelo.rho)
    if p.competicion == "Champions" and p.ronda in RONDAS_SIN_PRORROGA:
        m90 = ajustar_empates(m90, FACTOR_EMPATE_LIGA_CHAMPIONS)
    return m90, (None if d is None else (lh, la, d)), ida, aviso


def predicciones_espn(entrenamiento: pd.DataFrame, partidos: list, desde: date,
                      xi: float = 0.0019) -> list[Prediccion]:
    """Como `predicciones`, para Champions/Copa: resultado real tras prórroga y penaltis."""
    from frp.datos.espn import resultado_kicktipp
    df = entrenamiento.copy()
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    objetivo = [p for p in partidos if p.terminado and p.inicio_utc.date() >= desde]
    salida, por_semana = [], {}
    for p in objetivo:
        por_semana.setdefault(_lunes(p.inicio_utc.date()), []).append(p)
    for lunes in sorted(por_semana):
        modelo = ajustar(df, fecha_ref=lunes, xi=xi)
        for p in por_semana[lunes]:
            m90, prorroga, _, _ = matriz_partido(modelo, p, partidos)
            salida.append(Prediccion(p.inicio_utc.date(), p.local, p.visitante, m90,
                                     prob_implicitas(*p.cuotas) if p.cuotas else None, resultado_kicktipp(p), prorroga))
    return salida
