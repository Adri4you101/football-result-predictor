import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
CONFIG = Path("data/config.json")
EVALUACION = Path("docs/EVALUACION.md")
SALIDA = Path("site/data/laliga.json")
ESPN = RAW / "espn"
INICIO_ESPN = {"Champions": date(2023, 7, 1), "Copa": date(2023, 10, 1)}
RONDAS_KICKTIPP = {"Champions": None, "Copa": {"round-of-16", "quarterfinals", "semifinals", "final"}}
INICIO_BACKTEST_ESPN = date(2024, 7, 1)
INICIO_BACKTEST = date(2025, 7, 1)  # temporada 2025/26: se elige el peso
CORTE_EVALUACION = date(2026, 7, 1)  # temporada 2026/27: se mide, sin haber elegido nada con ella


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="frp", description="Pronosticador de porras")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("actualizar", help="Descarga histórico, calendario y cuotas")
    sub.add_parser("predecir", help="Genera site/data/laliga.json")
    sub.add_parser("backtest", help="Evalúa el modelo y elige el peso modelo/mercado")
    sub.add_parser("avisar", help="Si sale el once confirmado de un partido de la próxima hora, recalcula y avisa")
    return p


def historico():
    from frp.datos.couk import cargar_partidos
    return cargar_partidos(sorted(RAW.glob("SP1_*.csv")))


def leer_config() -> dict:
    from frp.config import config_modelo
    return config_modelo(CONFIG)["LaLiga"]


EUROPA = RAW / "europa"
RFEF = RAW / "rfef"
BSD = RAW / "bsd"
COMPS_BSD = ("LaLiga", "Champions", "Copa")


def cliente_bsd():
    from frp.config import clave
    from frp.datos.bsd import ClienteBsd
    token = clave("BZZOIRO_API_KEY")
    return ClienteBsd(token) if token else None


def registros_bsd() -> list:
    """Alineaciones confirmadas guardadas (todas las competiciones juntas: el once habitual de un equipo español
    cuenta LaLiga y Champions)."""
    import json

    from frp.alineaciones import registros
    eventos, alineaciones = [], {}
    for comp in COMPS_BSD:
        ruta = BSD / f"eventos_{comp}.json"
        if ruta.exists():
            eventos += json.loads(ruta.read_text())
        for f in (BSD / "alineaciones" / comp).glob("*.json"):
            alineaciones[int(f.stem)] = json.loads(f.read_text())
    return registros(eventos, alineaciones)


def _actualizar_bsd(cliente, hoy) -> None:
    """Guarda las alineaciones confirmadas de los partidos terminados recientes (para el once habitual)."""
    import json
    from datetime import timedelta
    for comp in COMPS_BSD:
        ruta = BSD / f"eventos_{comp}.json"
        previos = {e["id"]: e for e in json.loads(ruta.read_text())} if ruta.exists() else {}
        # primera vez (caché vacía): toda la temporada, para tener el once habitual; luego, las 2 últimas semanas
        desde = hoy - timedelta(days=14) if ruta.exists() else date(hoy.year if hoy.month >= 7 else hoy.year - 1, 7, 1)
        for e in cliente.eventos(comp, desde, hoy, estado="finished"):
            previos[e["id"]] = e
            cliente.alineacion(e["id"], cache=BSD / "alineaciones" / comp)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(sorted(previos.values(), key=lambda e: e["event_date"]), ensure_ascii=False))


def temporada_rfef(d: date) -> str:
    return f"{d.year}-{d.year + 1}" if d.month >= 7 else f"{d.year - 1}-{d.year}"


def datos_rfef():
    """Primera RFEF grupo 1, sin columna de competición (modelo propio, solo de esa liga)."""
    from frp.datos.rfef import a_dataframe, cargar_rfef
    partidos = cargar_rfef(RFEF)
    return partidos, a_dataframe(partidos).drop(columns=["competicion"], errors="ignore")


def entrenamiento(incluir_europa: bool = True):
    """LaLiga (co.uk) + Champions y Copa (ESPN, resultados a 90') + ligas extranjeras (co.uk), para valorar
    mejor a los rivales europeos."""
    import pandas as pd

    from frp.datos.espn import a_dataframe, cargar
    from frp.datos.europa import cargar_europa
    liga = historico().assign(competicion="LaLiga", neutral=False)
    espn = [a_dataframe(cargar(ESPN / c)) for c in INICIO_ESPN if (ESPN / c).exists()]
    europa = [cargar_europa(sorted(EUROPA.glob("*.csv")))] if incluir_europa and EUROPA.exists() else []
    return pd.concat([liga, *[e for e in espn + europa if len(e)]], ignore_index=True)


def cmd_actualizar() -> int:
    from frp.datos.couk import descargar_temporadas
    from frp.datos.fdorg import descargar_fixtures
    import httpx

    from frp.datos.espn import descargar_rango
    from frp.datos.europa import descargar_europa
    rutas = descargar_temporadas(destino=RAW)
    descargar_fixtures(RAW / "fixtures.csv")
    print(f"Descargadas {len(rutas)} temporadas y fixtures.csv")
    fallos_europa = fallos_rfef = 0
    try:  # porra del bar: si falla, el resto sigue
        from frp.datos.rfef import descargar_rfef
        with httpx.Client(timeout=30) as c:
            actual = temporada_rfef(datetime.now(timezone.utc).date())
            descargar_rfef(actual, RFEF, c, rondas=range(1, 39), pausa=4)
        print("Primera RFEF: al día")
    except Exception as e:
        fallos_rfef = 1
        print(f"Primera RFEF: ERROR {type(e).__name__}: {e}")
    fallos_bsd = 0
    bsd = cliente_bsd()
    if bsd:
        try:  # alineaciones (fase 3): si falla, el resto sigue
            _actualizar_bsd(bsd, datetime.now(timezone.utc).date())
            print("BSD (alineaciones): al día")
        except Exception as e:
            fallos_bsd = 1
            print(f"BSD (alineaciones): ERROR {type(e).__name__}: {e}")
    fallidas = descargar_europa(EUROPA)  # no imprescindible: el modelo sigue con lo que haya en caché
    fallos_europa = 1 if fallidas else 0
    print("Ligas europeas: al día" if not fallidas else f"Ligas europeas: fallaron {', '.join(fallidas)}")
    hoy = datetime.now(timezone.utc).date()
    from datetime import timedelta
    fallos = 0
    with httpx.Client(timeout=30) as cliente:
        for comp, inicio in INICIO_ESPN.items():
            try:  # ESPN es no oficial: si falla, LaLiga sigue
                descargar_rango(comp, inicio, hoy + timedelta(days=10), ESPN, cliente)
                print(f"ESPN {comp}: al día")
            except Exception as e:
                fallos += 1
                print(f"ESPN {comp}: ERROR {type(e).__name__}: {e}")
    return 1 if (fallos or fallos_europa or fallos_rfef or fallos_bsd) else 0


def _fila(nombre: str, r) -> str:
    return (f"| {nombre} | {r.acierto_1x2:.1%} | {r.acierto_exacto:.1%} | "
            f"{r.puntos_medios:.2f} | {r.log_loss:.3f} |").replace(".", ",")


def _seccion_en_prueba(seleccion, prueba, peso: float) -> list[str]:
    """Seguimiento del modelo candidato «cuotas 1X2 + más/menos 2,5» (docs/investigacion/MODELOS.md)."""
    from frp.evaluacion import evaluar_en_prueba
    lineas = [
        "## En prueba: cuotas 1X2 + más/menos 2,5 goles",
        "",
        "Candidato de la comparativa de modelos. Se sigue en los mismos partidos que producción (los que tienen "
        "cuotas de goles) hasta final de temporada; se cambia solo si la ventaja se mantiene con ~380 partidos.",
        "",
        "| Temporada | Partidos | En prueba (pts/partido) | Producción (pts/partido) | Diferencia |",
        "|---|---|---|---|---|",
    ]
    for nombre, preds in (("2025/26", seleccion), ("2026/27", prueba)):
        en_prueba, produccion = evaluar_en_prueba(preds, peso)
        if en_prueba.n:
            dif = en_prueba.puntos_medios - produccion.puntos_medios
            lineas.append(f"| {nombre} | {en_prueba.n} | {en_prueba.puntos_medios:.2f} | {produccion.puntos_medios:.2f} | "
                          f"{dif:+.2f} |".replace(".", ","))
    return lineas + [""]


def acierto_rfef(xi: float) -> dict | None:
    """Acierto 1X2 del modelo de la Primera RFEF con validación temporal, frente a «siempre gana el local»."""
    import numpy as np

    from frp.evaluacion import predicciones
    from frp.modelo.mercado import prob_1x2
    if not RFEF.exists():
        return None
    _, df = datos_rfef()
    if len(df) < 100:
        return None
    hoy = datetime.now(timezone.utc).date()
    desde = date(int(temporada_rfef(hoy)[:4]), 7, 1)  # se mide solo la temporada actual (lo que dice la web)
    preds = predicciones(df, desde=desde, xi=xi)
    if len(preds) < 30:
        return None
    signo = lambda m: 0 if m[0] > m[1] else 1 if m[0] == m[1] else 2  # noqa: E731
    reales = [signo(p.real) for p in preds]
    return {"desde": desde.isoformat(), "n": len(preds),
            "modelo": round(float(np.mean([int(np.argmax(prob_1x2(p.matriz))) == r for p, r in zip(preds, reales)])), 4),
            "siempre_local": round(float(np.mean([r == 0 for r in reales])), 4)}


def _seccion_rfef(xi: float) -> list[str]:
    """Porra del bar: ¿cuánto acierta el 1X2 del modelo de la Primera RFEF grupo 1?"""
    a = acierto_rfef(xi)
    if a is None:
        return []
    desde, n, modelo, local = date.fromisoformat(a["desde"]), a["n"], a["modelo"], a["siempre_local"]
    return [
        "## Porra del bar: 1X2 de la Primera RFEF grupo 1",
        "",
        f"Validación temporal desde {desde.isoformat()} ({n} partidos). Modelo Dixon-Coles solo con esa liga "
        "(sin cuotas). Se apuesta el resultado más probable.",
        "",
        "| Estrategia | Acierto 1X2 |",
        "|---|---|",
        f"| Modelo | {modelo:.1%} |".replace(".", ","),
        f"| Siempre gana el local | {local:.1%} |".replace(".", ","),
        "",
    ]


def _secciones_espn(xi: float) -> list[str]:
    from frp.datos.espn import cargar
    from frp.evaluacion import evaluar, evaluar_fijo, predicciones_espn
    entreno = entrenamiento()
    lineas = []
    for comp in INICIO_ESPN:
        if not (ESPN / comp).exists():
            continue
        todos = cargar(ESPN / comp)
        rondas = RONDAS_KICKTIPP[comp]
        todos_k = [p for p in todos if rondas is None or p.ronda in rondas]
        preds = predicciones_espn(entreno, todos_k, desde=INICIO_BACKTEST_ESPN, xi=xi)
        if not preds:
            continue
        lineas += [
            f"## {comp} (resultado tras prórroga y penaltis, como puntúa Kicktipp)",
            "",
            f"Desde {INICIO_BACKTEST_ESPN.isoformat()}, {len(preds)} partidos"
            + (" (solo desde octavos)" if rondas else "") + ". Solo modelo: ESPN no guarda las cuotas de partidos "
            "pasados (las vamos guardando desde ahora). Modelo conjunto LaLiga + Champions + Copa + 10 ligas europeas, con "
            "nivel de goles por competición.",
            "",
            "| Estrategia | Acierto 1X2 | Exactos | Puntos/partido | Log-loss 1X2 |",
            "|---|---|---|---|---|",
            _fila("Modelo", evaluar(preds, 1.0)),
            _fila("Fijo: 2-1 al local", evaluar_fijo(preds, (2, 1))),
            _fila("Fijo: 1-1", evaluar_fijo(preds, (1, 1))),
            "",
        ]
    return lineas


def cmd_backtest() -> None:
    from frp.evaluacion import dividir, elegir_peso, evaluar, evaluar_ingenuo, predicciones
    xi = leer_config().get("xi", 0.0019)
    preds = predicciones(historico(), desde=INICIO_BACKTEST, xi=xi)
    seleccion, prueba = dividir(preds, CORTE_EVALUACION)
    peso, res_sel = elegir_peso(seleccion)
    # Champions/Copa: ESPN no guarda cuotas históricas, así que heredan el peso de LaLiga
    CONFIG.write_text(json.dumps({c: {"peso_modelo": peso, "xi": xi} for c in ("LaLiga", *INICIO_ESPN)}, indent=2) + "\n")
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
    lineas += _seccion_en_prueba(seleccion, prueba, peso)
    lineas += _secciones_espn(xi)
    lineas += _seccion_rfef(xi)
    EVALUACION.write_text("\n".join(lineas))
    print(f"Peso elegido en 2025/26: {peso:.1f}. Fuera de muestra (2026/27): "
          f"{evaluar(prueba, peso).puntos_medios:.2f} pts/partido. Ver {EVALUACION}")


def _contexto_bsd(comp: str, partidos: list) -> dict:
    """Alineaciones y cuotas frescas de BSD para estos partidos; vacío si no hay clave o falla (se sigue sin ellas)."""
    from frp.datos.bsd import contexto_bsd
    bsd = cliente_bsd()
    if not bsd or not partidos:
        return {}
    try:
        return contexto_bsd(bsd, comp, [(p.local, p.visitante, p.inicio_utc) for p in partidos], registros_bsd())
    except Exception as e:
        print(f"{comp}: sin datos de BSD ({type(e).__name__}: {e})")
        return {}


_CUOTAS_LALIGA: dict = {}  # las que usa LaLiga en esta ejecución; la porra del bar usa las mismas


def _poner_alineaciones(datos: dict, ctx: dict, fuente_base: str) -> None:
    """Alineación de BSD y de dónde salen las cuotas de cada partido (para poder evaluarlo después)."""
    for p in datos["partidos"]:
        c = ctx.get((p["local"], p["visitante"]))
        p["alineacion"] = c["alineacion"] if c else None
        p["fuente_cuotas"] = "bsd" if c and c["cuotas"] else (fuente_base if p.get("cuotas") else None)


def _predecir_laliga(ahora, hist, cfg) -> int:
    from datetime import timedelta

    from frp.config import clave
    from frp.datos.fdorg import cuotas_goles_proximas, cuotas_proximas, partidos_de_fixtures, proximos_partidos
    from frp.modelo.dixon_coles import ajustar
    from frp.prediccion import escribir_json_atomico, predecir

    token = clave("FOOTBALL_DATA_ORG_TOKEN")
    partidos = proximos_partidos(token) if token else partidos_de_fixtures(RAW / "fixtures.csv")
    partidos = [p for p in partidos if p.inicio_utc > ahora - timedelta(hours=2)]
    modelo = ajustar(hist, fecha_ref=ahora.date(), xi=cfg["xi"])  # solo LaLiga: es el modelo medido en el backtest
    cuotas, cuotas_goles = cuotas_proximas(RAW / "fixtures.csv"), cuotas_goles_proximas(RAW / "fixtures.csv")
    ctx = _contexto_bsd("LaLiga", partidos)
    for clave_p, c in ctx.items():  # cuotas de BSD: más frescas (recogen alineaciones y bajas)
        if c["cuotas"]:
            cuotas[clave_p] = c["cuotas"]
            if c["cuotas_goles"]:
                cuotas_goles[clave_p] = c["cuotas_goles"]
            else:  # no mezclar 1X2 de BSD con más/menos de otra fuente en el modelo en prueba
                cuotas_goles.pop(clave_p, None)
    _CUOTAS_LALIGA.clear()
    _CUOTAS_LALIGA.update(cuotas)
    datos = predecir(modelo, partidos, cuotas, cfg["peso_modelo"], hist, ahora=ahora, cuotas_goles=cuotas_goles)
    _anadir_previas(datos)
    _poner_alineaciones(datos, ctx, "co.uk")
    escribir_json_atomico(datos, SALIDA)
    return len(partidos)


def _predecir_espn(comp, ahora, entreno, cfg, modelo=None) -> int:
    from datetime import timedelta

    from frp.datos.espn import cargar
    from frp.modelo.dixon_coles import ajustar
    from frp.prediccion import escribir_json_atomico, predecir_espn

    todos = cargar(ESPN / comp)
    rondas = RONDAS_KICKTIPP[comp]
    proximos = [p for p in todos if p.inicio_utc > ahora - timedelta(hours=2) and not p.terminado
                and p.inicio_utc < ahora + timedelta(days=10) and (rondas is None or p.ronda in rondas)]
    modelo = modelo or ajustar(entreno, fecha_ref=ahora.date(), xi=cfg["xi"])
    from dataclasses import replace
    ctx = _contexto_bsd(comp, proximos)
    proximos = [replace(p, cuotas=ctx[(p.local, p.visitante)]["cuotas"])
                if ctx.get((p.local, p.visitante), {}).get("cuotas") else p for p in proximos]
    datos = predecir_espn(modelo, proximos, todos, cfg["peso_modelo"], entreno[entreno["competicion"] == comp],
                          comp, ahora=ahora)
    _poner_alineaciones(datos, ctx, "espn")
    escribir_json_atomico(datos, SALIDA.with_name(f"{comp.lower()}.json"))
    return len(proximos)


def _anadir_previas(datos: dict) -> None:
    """Previa estilo Flashscore (fase X) en cada partido de LaLiga; si falla, el partido sale sin previa."""
    try:
        from frp.previa import cargar_estadisticas, generar_previa, temporada_csv
        todo = cargar_estadisticas(sorted(RAW.glob("SP1_*.csv")))
        # solo la temporada en curso: si aún no hay CSV de la nueva, mejor sin tabla que con la del año pasado
        temporada = todo[todo["temporada"] == temporada_csv(datetime.now(timezone.utc).date())]
    except Exception as e:
        print(f"Previa: no se han podido cargar los datos ({type(e).__name__}: {e})")
        return
    for p in datos["partidos"]:
        try:
            prob = (p["prob"]["1"], p["prob"]["X"], p["prob"]["2"])
            p["previa"] = generar_previa(p["local"], p["visitante"], todo, temporada, prob)
        except Exception as e:
            print(f"Previa {p['local']}-{p['visitante']}: ERROR {type(e).__name__}: {e}")


def _predecir_bar(ahora, hist, cfg) -> int:
    from frp.bar import construir_bar
    from frp.config import clave
    from frp.datos.fdorg import cuotas_proximas, partidos_de_fixtures, proximos_partidos
    from frp.modelo.dixon_coles import ajustar
    from frp.prediccion import escribir_json_atomico

    from datetime import timedelta
    token = clave("FOOTBALL_DATA_ORG_TOKEN")
    partidos = proximos_partidos(token) if token else partidos_de_fixtures(RAW / "fixtures.csv")
    partidos = [p for p in partidos if p.inicio_utc > ahora - timedelta(hours=2)]
    try:  # si la Primera RFEF falla, Madrid y Barça siguen saliendo
        rfef, df_rfef = datos_rfef()
        modelo_rfef, acierto = ajustar(df_rfef, fecha_ref=ahora.date(), xi=cfg["xi"]), acierto_rfef(cfg["xi"])
    except Exception as e:
        print(f"Bar: sin datos de la Primera RFEF ({type(e).__name__}: {e})")
        rfef, modelo_rfef, acierto = [], None, None
    datos = construir_bar(partidos, ajustar(hist, fecha_ref=ahora.date(), xi=cfg["xi"]),
                          dict(_CUOTAS_LALIGA) or cuotas_proximas(RAW / "fixtures.csv"), cfg["peso_modelo"],
                          rfef, modelo_rfef, ahora, acierto_rfef=acierto)
    escribir_json_atomico(datos, SALIDA.with_name("bar.json"))
    return sum(a["pronostico"] is not None for a in datos["apuestas"])


def cmd_predecir() -> int:
    from frp.config import config_modelo
    ahora = datetime.now(timezone.utc)
    hist = historico()
    cfg = config_modelo(CONFIG)
    fallos = 0
    entreno_cache = {}

    def entreno():  # solo Champions/Copa lo necesitan; si falla, LaLiga ya está escrita
        if "df" not in entreno_cache:
            entreno_cache["df"] = entrenamiento()
        return entreno_cache["df"]

    def modelo_conjunto(xi):  # un solo ajuste para Champions y Copa (mismos datos)
        from frp.modelo.dixon_coles import ajustar
        if xi not in entreno_cache:
            entreno_cache[xi] = ajustar(entreno(), fecha_ref=ahora.date(), xi=xi)
        return entreno_cache[xi]

    tareas = [("LaLiga", lambda: _predecir_laliga(ahora, hist, cfg["LaLiga"])),
              ("Bar", lambda: _predecir_bar(ahora, hist, cfg["LaLiga"]))]
    tareas += [(c, lambda c=c: _predecir_espn(c, ahora, entreno(), cfg[c], modelo_conjunto(cfg[c]["xi"])))
               for c in INICIO_ESPN]
    for comp, tarea in tareas:
        try:
            print(f"{comp}: {tarea()} partidos")
        except Exception as e:  # cada competición por separado: un fallo no tumba las demás
            fallos += 1
            print(f"{comp}: ERROR {type(e).__name__}: {e} (se conserva el JSON anterior)")
    return 1 if fallos else 0


def cmd_avisar() -> int:
    from frp import avisos
    from frp.config import clave
    return avisos.avisar(cmd_predecir, datetime.now(timezone.utc),
                         clave("TELEGRAM_BOT_TOKEN"), clave("TELEGRAM_CHAT_ID"))


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    if args.comando == "actualizar":
        return cmd_actualizar()
    elif args.comando == "predecir":
        return cmd_predecir()
    elif args.comando == "backtest":
        cmd_backtest()
    elif args.comando == "avisar":
        return cmd_avisar()
    return 0
