import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
CONFIG = Path("data/config.json")
EVALUACION = Path("docs/EVALUACION.md")
SALIDA = Path("site/data/laliga.json")
INICIO_BACKTEST = date(2025, 7, 1)  # temporada 2025/26 completa + lo jugado de la 2026/27


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="frp", description="Pronosticador de porras")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("actualizar", help="Descarga histórico, calendario y cuotas")
    sub.add_parser("predecir", help="Genera site/data/laliga.json")
    sub.add_parser("backtest", help="Evalúa el modelo y elige el peso modelo/mercado")
    return p


def historico():
    from frp.datos.couk import cargar_partidos
    return cargar_partidos(sorted(RAW.glob("SP1_*.csv")))


def leer_config() -> dict:
    return json.loads(CONFIG.read_text()) if CONFIG.exists() else {"peso_modelo": 0.5, "xi": 0.0019}


def cmd_actualizar() -> None:
    from frp.datos.couk import descargar_temporadas
    from frp.datos.fdorg import descargar_fixtures
    rutas = descargar_temporadas(destino=RAW)
    descargar_fixtures(RAW / "fixtures.csv")
    print(f"Descargadas {len(rutas)} temporadas y fixtures.csv")


def _fila(nombre: str, r) -> str:
    return (f"| {nombre} | {r.acierto_1x2:.1%} | {r.acierto_exacto:.1%} | "
            f"{r.puntos_medios:.2f} | {r.log_loss:.3f} |").replace(".", ",")


def cmd_backtest() -> None:
    from frp.evaluacion import elegir_peso, evaluar_ingenuo, predicciones
    xi = leer_config().get("xi", 0.0019)
    preds = predicciones(historico(), desde=INICIO_BACKTEST, xi=xi)
    peso, res = elegir_peso(preds)
    CONFIG.write_text(json.dumps({"peso_modelo": peso, "xi": xi}, indent=2) + "\n")
    hoy = datetime.now(timezone.utc).date().isoformat()
    lineas = [
        "# Evaluación del modelo (LaLiga)",
        "",
        f"Generado el {hoy} con `python -m frp backtest`. Validación temporal: cada semana el modelo se "
        f"ajusta solo con partidos anteriores. Periodo: desde {INICIO_BACKTEST.isoformat()}, "
        f"{len(preds)} partidos. Pronóstico = marcador de máximos puntos esperados (victoria 2/3/6, empate 3/6).",
        "",
        "| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |",
        "|---|---|---|---|---|",
        _fila("Modelo solo (peso 1)", res[1.0]),
        _fila("Mercado solo (peso 0)", res[0.0]),
        _fila(f"**Mezcla elegida (peso modelo {peso:.1f})**", res[peso]),
        _fila("Ingenuo: 2-1 al favorito, 1-1 si no hay cuotas", evaluar_ingenuo(preds)),
        "| Adrián en Kicktipp (esta temporada, LaLiga + Champions) | 60,0% | 11,7% | ≈1,8 (estimado) | – |",
        "",
        "La fila de Adrián no se calcula sobre los mismos partidos: sale de sus estadísticas de Kicktipp, e incluye "
        "Champions. Sus puntos por partido se estiman con sus porcentajes: 6×11,7% + 3×12,9% + ~2,05×35,4% ≈ 1,8. "
        "Sirve de referencia, no como comparación exacta. Las diferencias entre pesos son pequeñas (ruido de ~500 partidos).",
        "",
        "## Todos los pesos probados",
        "",
        "| Peso modelo | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |",
        "|---|---|---|---|---|",
        *[_fila(f"{w:.1f}", r) for w, r in res.items()],
        "",
    ]
    EVALUACION.write_text("\n".join(lineas))
    print(f"Peso elegido: {peso:.1f} → {res[peso].puntos_medios:.2f} pts/partido. Ver {EVALUACION}")


def cmd_predecir() -> None:
    from datetime import timedelta

    from frp.config import clave
    from frp.datos.fdorg import cuotas_proximas, partidos_de_fixtures, proximos_partidos
    from frp.modelo.dixon_coles import ajustar
    from frp.prediccion import escribir_json_atomico, predecir

    ahora = datetime.now(timezone.utc)
    hist = historico()
    cfg = leer_config()
    token = clave("FOOTBALL_DATA_ORG_TOKEN")
    if token:
        partidos = proximos_partidos(token)
        fuente = "football-data.org"
    else:
        partidos = partidos_de_fixtures(RAW / "fixtures.csv")
        fuente = "fixtures.csv (sin FOOTBALL_DATA_ORG_TOKEN)"
    partidos = [p for p in partidos if p.inicio_utc > ahora - timedelta(hours=2)]
    modelo = ajustar(hist, fecha_ref=ahora.date(), xi=cfg.get("xi", 0.0019))
    datos = predecir(modelo, partidos, cuotas_proximas(RAW / "fixtures.csv"), cfg["peso_modelo"], hist, ahora=ahora)
    escribir_json_atomico(datos, SALIDA)
    print(f"{len(partidos)} partidos ({fuente}) → {SALIDA}")


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    if args.comando == "actualizar":
        cmd_actualizar()
    elif args.comando == "predecir":
        cmd_predecir()
    elif args.comando == "backtest":
        cmd_backtest()
    return 0
