"""Resultado "tras penaltis" (como puntúa Kicktipp en Champions y Copa): 90' + prórroga + goles de la tanda."""
import numpy as np
from scipy.stats import poisson

# Marcadores de tanda (ganador, perdedor) y su frecuencia aproximada. El ganador es 50/50.
TANDAS = {(4, 3): 0.24, (4, 2): 0.17, (5, 4): 0.13, (3, 2): 0.10, (5, 3): 0.08, (3, 1): 0.07,
          (6, 5): 0.06, (4, 1): 0.03, (7, 6): 0.03, (3, 0): 0.03, (8, 7): 0.01}
_TOTAL_TANDAS = sum(TANDAS.values())
RONDAS_SIN_PRORROGA = {"league-phase", "group-stage"}
# En la fase de liga de Champions el modelo sobreestima los empates (docs/investigacion/EMPATES.md).
# Elegido con validación temporal tras añadir las ligas europeas: ×0,6 es el mejor en 2024/25-2025/26 (selección)
# y en 2026/27 (prueba): log-loss 0,842 → 0,833 frente a ×0,8; P(X) prevista 13,7% frente a 12,2% real.
FACTOR_EMPATE_LIGA_CHAMPIONS = 0.6
FRACCION_PRORROGA = 30 / 90
MAX_GOLES_PRORROGA = 6


def diferencia_prorroga(ronda: str, pierna: int | None, ida: tuple[int, int] | None) -> int | None:
    """Diferencia (local − visitante a 90') con la que hay prórroga. None si no puede haberla o no se sabe.

    `ida` va en la orientación del partido de ida (local de la ida, visitante de la ida); el local de la
    vuelta fue el visitante de la ida.
    """
    if ronda in RONDAS_SIN_PRORROGA or pierna == 1:
        return None
    if pierna == 2:
        return None if ida is None else ida[0] - ida[1]
    return 0


def matriz_final(m90: np.ndarray, lh: float, la: float, prorroga_si_diferencia: int | None,
                 max_goles: int = 15) -> np.ndarray:
    n = max_goles + 1
    out = np.zeros((n, n))
    k = min(m90.shape[0], n)
    if prorroga_si_diferencia is None:
        out[:k, :k] = m90[:k, :k]
        return out / out.sum()
    d = prorroga_si_diferencia
    px = poisson.pmf(np.arange(MAX_GOLES_PRORROGA + 1), lh * FRACCION_PRORROGA)
    py = poisson.pmf(np.arange(MAX_GOLES_PRORROGA + 1), la * FRACCION_PRORROGA)
    for i in range(k):
        for j in range(k):
            q = m90[i, j]
            if q == 0:
                continue
            if i - j != d:
                out[i, j] += q
                continue
            for x, pxv in enumerate(px):
                for y, pyv in enumerate(py):
                    qe = q * pxv * pyv
                    a, b = i + x, j + y
                    if x != y:
                        out[min(a, n - 1), min(b, n - 1)] += qe
                        continue
                    for (g, p), f in TANDAS.items():
                        peso = qe * f / _TOTAL_TANDAS / 2
                        for sa, sb in ((g, p), (p, g)):
                            out[min(a + sa, n - 1), min(b + sb, n - 1)] += peso
    # la masa de prórroga más allá de MAX_GOLES_PRORROGA es despreciable (<1e-6)
    return out / out.sum()


def ajustar_empates(m: np.ndarray, factor: float) -> np.ndarray:
    """Multiplica la diagonal (empates) por `factor` y renormaliza."""
    a = m.copy()
    np.fill_diagonal(a, np.diag(a) * factor)
    return a / a.sum()
