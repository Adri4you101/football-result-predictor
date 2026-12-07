"""Utilidades comunes de los experimentos de empates.

Genera (y guarda en caché) predicciones con validación temporal semanal, igual que
`frp.evaluacion.predicciones`, pero conservando λ local, λ visitante y rho de cada partido para poder
reconstruir la matriz con variantes del modelo.

Ejecutar siempre desde la raíz del repo: `.venv/bin/python experimentos/empates/<script>.py`.
"""
import math
import pickle
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from frp.kicktipp import mejor_pronostico, puntos
from frp.modelo.dixon_coles import ajustar, lambdas, matriz
from frp.modelo.mercado import mezclar, prob_1x2, prob_implicitas

CACHE = Path(__file__).parent / "cache"
DESDE = date(2024, 7, 1)  # 2024/25 (extra, fuera de muestra), 2025/26 (selección), 2026/27 (medición)
CORTE_SEL = date(2025, 7, 1)
CORTE_EVAL = date(2026, 7, 1)
XI = 0.0019
PESO = 0.5


def temporada(f: date) -> str:
    a = f.year if f.month >= 7 else f.year - 1
    return f"{a}/{str(a + 1)[2:]}"


def signo(m) -> int:
    return (m[0] > m[1]) - (m[0] < m[1])


@dataclass
class P:
    fecha: date
    competicion: str
    ronda: str
    local: str
    visitante: str
    lh: float
    la: float
    rho: float
    p_mercado: tuple | None
    real: tuple[int, int]  # a los 90'

    @property
    def temporada(self) -> str:
        return temporada(self.fecha)


def _lunes(d: date) -> date:
    return d - timedelta(days=d.weekday())


def preds_laliga(rehacer: bool = False) -> list[P]:
    """LaLiga con el modelo solo-LaLiga (el que se usa en producción y se mide en el backtest)."""
    ruta = CACHE / "laliga.pkl"
    if ruta.exists() and not rehacer:
        return pickle.loads(ruta.read_bytes())
    from frp.cli import historico
    df = historico()
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    obj = df[df["fecha"] >= DESDE]
    salida = []
    for lunes, semana in obj.groupby(obj["fecha"].map(_lunes), sort=True):
        mod = ajustar(df, fecha_ref=lunes, xi=XI)
        for f in semana.itertuples():
            lh, la = lambdas(mod, f.local, f.visitante)
            salida.append(P(f.fecha, "LaLiga", "", f.local, f.visitante, lh, la, mod.rho,
                            prob_implicitas(f.cuota_1, f.cuota_x, f.cuota_2),
                            (int(f.goles_local), int(f.goles_visitante))))
    CACHE.mkdir(exist_ok=True)
    ruta.write_bytes(pickle.dumps(salida))
    return salida


def preds_espn(rehacer: bool = False) -> list[P]:
    """Champions y Copa con el modelo conjunto, resultado a los 90' (FT tal cual; AET/PEN reconstruido)."""
    ruta = CACHE / "espn.pkl"
    if ruta.exists() and not rehacer:
        return pickle.loads(ruta.read_bytes())
    from frp.cli import ESPN, RONDAS_KICKTIPP, entrenamiento
    from frp.datos.espn import cargar
    ent = entrenamiento()
    ent["fecha"] = pd.to_datetime(ent["fecha"]).dt.date
    objetivo = []
    for comp in ("Champions", "Copa"):
        rondas = RONDAS_KICKTIPP[comp]
        for p in cargar(ESPN / comp):
            if not p.terminado or p.inicio_utc.date() < DESDE or (rondas is not None and p.ronda not in rondas):
                continue
            g90 = (p.goles_local, p.goles_visitante) if p.estado == "FT" else p.goles90
            if g90 is None:
                continue
            objetivo.append((p, g90))
    por_semana = {}
    for p, g in objetivo:
        por_semana.setdefault(_lunes(p.inicio_utc.date()), []).append((p, g))
    salida = []
    for lunes in sorted(por_semana):
        mod = ajustar(ent, fecha_ref=lunes, xi=XI)
        for p, g in por_semana[lunes]:
            lh, la = lambdas(mod, p.local, p.visitante, competicion=p.competicion, neutral=p.neutral)
            salida.append(P(p.inicio_utc.date(), p.competicion, p.ronda, p.local, p.visitante, lh, la, mod.rho,
                            prob_implicitas(*p.cuotas) if p.cuotas else None, (int(g[0]), int(g[1]))))
    CACHE.mkdir(exist_ok=True)
    ruta.write_bytes(pickle.dumps(salida))
    return salida


def matriz_base(p: P, peso: float = PESO, rho: float | None = None) -> np.ndarray:
    return mezclar(matriz(p.lh, p.la, p.rho if rho is None else rho), p.p_mercado, peso)


@dataclass
class Metricas:
    n: int
    pts: float
    acierto: float
    exactos: float
    logloss: float
    pone_empate: float
    p_empate_media: float
    empates_reales: float


def medir(preds: list[P], fmat, fpick=None) -> Metricas:
    """fmat(p) -> matriz; fpick(p, m) -> marcador (por defecto, máximos puntos esperados)."""
    pts = ac = ex = ll = pe = pem = er = 0.0
    for p in preds:
        m = fmat(p)
        pick = fpick(p, m) if fpick else mejor_pronostico(m)[0]
        pr = prob_1x2(m)
        r = p.real
        pts += puntos(pick, r)
        ac += signo(pick) == signo(r)
        ex += pick == r
        ll -= math.log(max(pr[{1: 0, 0: 1, -1: 2}[signo(r)]], 1e-12))
        pe += signo(pick) == 0
        pem += pr[1]
        er += signo(r) == 0
    n = len(preds)
    return Metricas(n, pts / n, ac / n, ex / n, ll / n, pe / n, pem / n, er / n)


def puntos_por_partido(preds: list[P], fmat, fpick=None) -> np.ndarray:
    out = []
    for p in preds:
        m = fmat(p)
        pick = fpick(p, m) if fpick else mejor_pronostico(m)[0]
        out.append(puntos(pick, p.real))
    return np.array(out, dtype=float)


def bootstrap_dif(a: np.ndarray, b: np.ndarray, n: int = 5000, semilla: int = 0) -> tuple[float, float, float]:
    """Diferencia media pareada (a − b) por partido e intervalo bootstrap del 95%."""
    rng = np.random.default_rng(semilla)
    d = a - b
    idx = rng.integers(0, len(d), (n, len(d)))
    medias = d[idx].mean(axis=1)
    return float(d.mean()), float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def fila(nombre: str, m: Metricas) -> str:
    return (f"| {nombre} | {m.n} | {m.pts:.3f} | {m.acierto:.1%} | {m.exactos:.1%} | {m.logloss:.4f} | "
            f"{m.pone_empate:.1%} | {m.p_empate_media:.1%} | {m.empates_reales:.1%} |").replace(".", ",")


CABECERA = ("| Variante | n | Pts/partido | 1X2 | Exactos | Log-loss | Pone empate | P(X) media | Empates reales |\n"
            "|---|---|---|---|---|---|---|---|---|")


if __name__ == "__main__":
    import comun  # para que la caché guarde comun.P y no __main__.P
    rehacer = "--rehacer" in sys.argv
    a, b = comun.preds_laliga(rehacer), comun.preds_espn(rehacer)
    print(len(a), "LaLiga;", len(b), "Champions/Copa")
