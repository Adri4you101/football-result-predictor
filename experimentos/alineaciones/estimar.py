"""¿Cuánto cambian los goles cuando faltan titulares habituales? (fase 3)

Para cada partido jugado de 2026/27 (LaLiga y Champions) con alineación confirmada en BSD:
- titulares habituales ausentes en ataque (M/F) y defensa (G/D) de cada equipo, con el once habitual calculado SOLO con
  partidos anteriores (mínimo 5);
- goles esperados del modelo de producción para ese partido (validación temporal semanal);
y se ajusta por máxima verosimilitud: goles ~ Poisson(λ_modelo · exp(b_ataque·ausentes_ataque_propios
+ b_defensa·ausentes_defensa_rivales)). Uso: PYTHONPATH=. .venv/bin/python experimentos/alineaciones/estimar.py
"""
import json
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from scipy.optimize import minimize

from frp.alineaciones import ausencias, once_habitual, registros
from frp.cli import ESPN, entrenamiento, historico
from frp.config import clave
from frp.datos.bsd import ClienteBsd, parecido
from frp.datos.espn import cargar
from frp.evaluacion import predicciones, predicciones_espn

MADRID = ZoneInfo("Europe/Madrid")
CARPETA = Path("data/raw/bsd")
MIN_PREVIOS = 5


def eventos(comp):
    ruta = CARPETA / f"eventos_{comp}.json"
    if not ruta.exists():
        ev = ClienteBsd(clave("BZZOIRO_API_KEY")).eventos(comp, date(2026, 7, 1), date(2026, 12, 8), estado="finished")
        ruta.write_text(json.dumps(ev, ensure_ascii=False))
    return json.loads(ruta.read_text())


def lambdas_modelo():
    """(fecha, local, visitante) -> (λ local, λ visitante) del modelo, con validación temporal."""
    salida = {}
    for p in predicciones(historico(), desde=date(2026, 7, 1)):
        i, j = np.indices(p.matriz.shape)
        salida[(p.fecha, p.local, p.visitante)] = ((p.matriz * i).sum(), (p.matriz * j).sum())
    ucl = [x for x in cargar(ESPN / "Champions") if x.inicio_utc.date() >= date(2026, 7, 1)]
    for p in predicciones_espn(entrenamiento(), ucl, desde=date(2026, 7, 1)):
        i, j = np.indices(p.matriz.shape)
        salida[(p.fecha, p.local, p.visitante)] = ((p.matriz * i).sum(), (p.matriz * j).sum())
    return salida


def buscar(lams, e):
    dia = e["_fecha"].date()
    candidatos = [(k, v) for k, v in lams.items() if abs((k[0] - dia).days) <= 1]
    mejor = max(candidatos, key=lambda kv: min(parecido(kv[0][1], e["home_team"]), parecido(kv[0][2], e["away_team"])),
                default=None)
    if mejor and min(parecido(mejor[0][1], e["home_team"]), parecido(mejor[0][2], e["away_team"])) >= 0.55:
        return mejor[1]
    return None


def main():
    lams = lambdas_modelo()
    filas = []  # (goles, λ, ausentes_ataque_propios, ausentes_defensa_rival)
    for comp in ("LaLiga", "Champions"):
        evs = eventos(comp)
        alin = {int(p.stem): json.loads(p.read_text()) for p in (CARPETA / "alineaciones" / comp).glob("*.json")}
        regs = registros(evs, alin)
        todos_regs = regs
        for e in evs:
            a = alin.get(e["id"])
            if not a or a.get("lineup_status") != "confirmed" or e.get("home_score") is None:
                continue
            from frp.alineaciones import _fecha
            e["_fecha"] = _fecha(e)
            lam = buscar(lams, e)
            if lam is None:
                continue
            aus = {}
            ok = True
            for lado in ("home", "away"):
                b = a["lineups"][lado]
                previos = [r for r in todos_regs if r["equipo"] == b["team_id"] and r["fecha"] < e["_fecha"]]
                if len(previos) < MIN_PREVIOS:
                    ok = False
                    break
                hab = once_habitual(todos_regs, b["team_id"], antes=e["_fecha"])
                aus[lado] = ausencias(hab, {j["id"] for j in b["players"]})
            if not ok:
                continue
            filas.append((e["home_score"], lam[0], len(aus["home"]["ataque"]), len(aus["away"]["defensa"])))
            filas.append((e["away_score"], lam[1], len(aus["away"]["ataque"]), len(aus["home"]["defensa"])))
    y, lam, at, de = (np.array(c, dtype=float) for c in zip(*filas))
    print(f"{len(filas) // 2} partidos usables; ausentes de ataque por equipo y partido: media {at.mean():.2f}, "
          f"máx {at.max():.0f}; de defensa: media {de.mean():.2f}")

    def nll(b):
        mu = lam * np.exp(b[0] * at + b[1] * de)
        return -(y * np.log(mu) - mu).sum()
    r = minimize(nll, [0.0, 0.0], method="BFGS")
    se = np.sqrt(np.diag(r.hess_inv))
    for nombre, b, s in (("ataque propio", r.x[0], se[0]), ("defensa rival", r.x[1], se[1])):
        print(f"  {nombre}: b = {b:+.3f} ± {1.96 * s:.3f}  ->  factor por titular ausente ×{np.exp(b):.3f} "
              f"[{np.exp(b - 1.96 * s):.3f}, {np.exp(b + 1.96 * s):.3f}]")
    print(f"  calibración base: goles reales/esperados = {y.sum() / lam.sum():.3f}")


if __name__ == "__main__":
    main()
