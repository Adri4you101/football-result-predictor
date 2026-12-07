import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
CONFIG = Path("data/config.json")
EVALUACION = Path("docs/EVALUACION.md")
SALIDA = Path("site/data/laliga.json")
INICIO_BACKTEST = date(2025, 7, 1)  # temporada 2025/26: se elige el peso
CORTE_EVALUACION = date(2026, 7, 1)  # temporada 2026/27: se mide, sin haber elegido nada con ella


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
    from frp.evaluacion import dividir, elegir_peso, evaluar, evaluar_ingenuo, predicciones
    xi = leer_config().get("xi", 0.0019)
    preds = predicciones(historico(), desde=INICIO_BACKTEST, xi=xi)
    seleccion, prueba = dividir(preds, CORTE_EVALUACION)
    peso, res_sel = elegir_peso(seleccion)
    CONFIG.write_text(json.dumps({"peso_modelo": peso, "xi": xi}, indent=2) + "\n")
    hoy = datetime.now(timezone.utc).date().isoformat()
    lineas = [
        "# Evaluación del modelo (LaLiga)",
        "",
        f"Generado el {hoy} con `python -m frp backtest`. Validación temporal: cada semana el modelo se ajusta solo "
        "con partidos anteriores. Pronóstico = marcador de máximos puntos esperados (victoria 2/3/6, empate 3/6). "
        "Cuotas: media previa al partido (`Avg`), las mismas que hay en producción.",
        "",
        f"- **Selección del peso** modelo/mercado: temporada 2025/26 ({len(seleccion)} partidos) → peso modelo **{str(peso).replace('.', ',')}**.",
        f"- **Medición** (fuera de muestra): temporada 2026/27 hasta hoy ({len(prueba)} partidos), sin usarla para elegir nada.",
        "",
        "## Medición fuera de muestra (2026/27)",
        "",
        "| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |",
        "|---|---|---|---|---|",
        _fila("Modelo solo (peso 1)", evaluar(prueba, 1.0)),
        _fila("Mercado solo (peso 0)", evaluar(prueba, 0.0)),
        _fila(f"**Mezcla (peso modelo {peso:.1f})**", evaluar(prueba, peso)),
        _fila("Ingenuo: 2-1 al favorito, 1-1 si no hay cuotas", evaluar_ingenuo(prueba)),
        "| Adrián en Kicktipp (esta temporada, LaLiga + Champions) | 60,0% | 11,7% | ≈1,8 (estimado) | – |",
        "",
        "La fila de Adrián no se calcula sobre los mismos partidos: sale de sus estadísticas de Kicktipp, e incluye "
        "Champions. Sus puntos por partido se estiman con sus porcentajes: 6×11,7% + 3×12,9% + ~2,05×35,4% ≈ 1,8. "
        "Sirve de referencia, no como comparación exacta. Con ~150 partidos, diferencias de ±0,1 pts/partido son ruido.",
        "",
        "## Selección del peso (2025/26, dentro de muestra)",
        "",
        "| Peso modelo | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |",
        "|---|---|---|---|---|",
        *[_fila(f"{w:.1f}", r) for w, r in res_sel.items()],
        "",
    ]
    EVALUACION.write_text("\n".join(lineas))
    print(f"Peso elegido en 2025/26: {peso:.1f}. Fuera de muestra (2026/27): "
          f"{evaluar(prueba, peso).puntos_medios:.2f} pts/partido. Ver {EVALUACION}")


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
