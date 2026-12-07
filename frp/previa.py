"""Previa del partido (estilo Flashscore) generada con nuestros datos y plantillas, sin copiar textos ajenos.

Versión 1: LaLiga, con los CSV de football-data.co.uk (resultados, goles al descanso, tiros, tiros a puerta, córners).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from frp.datos.couk import _fecha, leer_csv_couk
from frp.equipos import normalizar

_COLUMNAS = {"FTHG": "goles_local", "FTAG": "goles_visitante", "HTHG": "ht_local", "HTAG": "ht_visitante",
             "HS": "tiros_local", "AS": "tiros_visitante", "HST": "apuerta_local", "AST": "apuerta_visitante",
             "HC": "corners_local", "AC": "corners_visitante"}


def cargar_estadisticas(rutas: list[Path]) -> pd.DataFrame:
    partes = []
    for ruta in rutas:
        df = leer_csv_couk(Path(ruta).read_bytes()).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        if df.empty:
            continue
        p = pd.DataFrame({"fecha": df["Date"].map(_fecha), "temporada": Path(ruta).stem.split("_")[-1],
                          "local": df["HomeTeam"].map(normalizar), "visitante": df["AwayTeam"].map(normalizar)})
        for orig, dest in _COLUMNAS.items():
            p[dest] = pd.to_numeric(df[orig], errors="coerce") if orig in df else np.nan
        partes.append(p)
    return pd.concat(partes, ignore_index=True).sort_values("fecha", kind="stable").reset_index(drop=True)


# ----------------------------------------------------------------------------------------------- cálculos
def _partidos(df: pd.DataFrame, equipo: str, donde: str | None = None) -> pd.DataFrame:
    casa, fuera = df["local"] == equipo, df["visitante"] == equipo
    mascara = casa if donde == "casa" else fuera if donde == "fuera" else (casa | fuera)
    return df[mascara].sort_values("fecha", kind="stable")


def _resultado(f, equipo: str) -> str:
    propios, ajenos = ((f.goles_local, f.goles_visitante) if f.local == equipo else (f.goles_visitante, f.goles_local))
    return "V" if propios > ajenos else "E" if propios == ajenos else "D"


def forma(df: pd.DataFrame, equipo: str, n: int = 5) -> str:
    return "".join(_resultado(f, equipo) for f in _partidos(df, equipo).tail(n).itertuples())


def racha(df: pd.DataFrame, equipo: str, tipo: str, donde: str | None = None) -> int:
    """Partidos seguidos (los más recientes) de `tipo`: "victorias", "sin_ganar" o "sin_perder"."""
    cumple = {"victorias": {"V"}, "sin_ganar": {"E", "D"}, "sin_perder": {"V", "E"}}[tipo]
    n = 0
    for f in reversed(list(_partidos(df, equipo, donde).itertuples())):
        if _resultado(f, equipo) not in cumple:
            break
        n += 1
    return n


def clasificacion(df: pd.DataFrame) -> pd.DataFrame:
    filas = {}
    for f in df.itertuples():
        for equipo, gf, gc in ((f.local, f.goles_local, f.goles_visitante), (f.visitante, f.goles_visitante, f.goles_local)):
            e = filas.setdefault(equipo, {"equipo": equipo, "pj": 0, "pts": 0, "gf": 0, "gc": 0})
            e["pj"] += 1
            e["gf"] += gf
            e["gc"] += gc
            e["pts"] += 3 if gf > gc else 1 if gf == gc else 0
    t = pd.DataFrame(filas.values())
    t["dg"] = t["gf"] - t["gc"]
    t = t.sort_values(["pts", "dg", "gf"], ascending=False, kind="stable").reset_index(drop=True)
    t["pos"] = t.index + 1
    return t


def h2h(df: pd.DataFrame, a: str, b: str, n: int = 5) -> list[dict]:
    m = df[((df["local"] == a) & (df["visitante"] == b)) | ((df["local"] == b) & (df["visitante"] == a))]
    return m.sort_values("fecha", ascending=False, kind="stable").head(n).to_dict("records")


def _plural(n: int, singular: str, plural: str | None = None) -> str:
    return f"{n} {singular if n == 1 else (plural or singular + 's')}"


def _num(x: float, dec: int = 1) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


# Artículo de cada equipo ("la Real Sociedad"); por defecto masculino ("el Sevilla").
_FEMENINOS = {"Real Sociedad"}


def el(e: str, mayuscula: bool = False) -> str:
    a = "la" if e in _FEMENINOS else "el"
    return f"{a.capitalize() if mayuscula else a} {e}"


def del_(e: str) -> str:
    return f"de la {e}" if e in _FEMENINOS else f"del {e}"


def al(e: str) -> str:
    return f"a la {e}" if e in _FEMENINOS else f"al {e}"


def temporada_csv(d) -> str:
    """Código de temporada de co.uk ("2627") de una fecha (la temporada empieza en julio)."""
    a = d.year if d.month >= 7 else d.year - 1
    return f"{a % 100:02d}{(a + 1) % 100:02d}"


def datos_destacados(df: pd.DataFrame, equipo: str, donde: str, maximo: int = 2) -> list[str]:
    """Las estadísticas más llamativas del equipo (en casa o fuera) frente a la media de la liga en ese mismo papel
    (los locales con los locales, los visitantes con los visitantes)."""
    ps = _partidos(df, equipo, donde)
    if len(ps) < 2:
        return []
    lugar = "en casa" if donde == "casa" else "fuera de casa"
    propio = "local" if donde == "casa" else "visitante"
    ajeno = "visitante" if donde == "casa" else "local"
    papel = "los locales" if donde == "casa" else "los visitantes"
    rival = "los visitantes" if donde == "casa" else "los locales"
    El, del_eq = el(equipo, True), del_(equipo)
    peso_muestra = min(1.0, len(ps) / 4)  # con 2-3 partidos los datos "raros" pesan menos
    total = df["goles_local"] + df["goles_visitante"]
    tot_eq = ps["goles_local"] + ps["goles_visitante"]
    candidatos = []  # (rareza, frase)
    media, eq = total.mean(), tot_eq.mean()
    candidatos.append((abs(eq - media) / max(total.std(), 0.5),
                       f"En los partidos {del_eq} {lugar} se marcan {_num(eq)} goles de media (liga: {_num(media)})."))
    mas25_liga, mas25 = (total > 2.5).mean(), (tot_eq > 2.5).mean()
    candidatos.append((abs(mas25 - mas25_liga) * 2.5,
                       f"{El}: {round(mas25 * len(ps))} de sus {len(ps)} partidos {lugar} con más de 2,5 goles."))
    ambos_liga = ((df["goles_local"] > 0) & (df["goles_visitante"] > 0)).mean()
    ambos = ((ps["goles_local"] > 0) & (ps["goles_visitante"] > 0)).mean()
    candidatos.append((abs(ambos - ambos_liga) * 2.5,
                       f"En los partidos {del_eq} {lugar} marcaron los dos equipos {round(ambos * len(ps))} de "
                       f"{len(ps)} veces."))
    if ps[["ht_local", "ht_visitante"]].notna().all().all() and tot_eq.sum() >= 4:
        frac = (tot_eq.sum() - (ps["ht_local"] + ps["ht_visitante"]).sum()) / tot_eq.sum()
        validos = df[["ht_local", "ht_visitante"]].notna().all(axis=1)
        tot_liga = total[validos].sum()
        liga = (tot_liga - (df.loc[validos, "ht_local"] + df.loc[validos, "ht_visitante"]).sum()) / max(tot_liga, 1)
        candidatos.append((abs(frac - liga) * 3,
                           f"En los partidos {del_eq} {lugar}, el {round(frac * 100)}% de los goles llegan en la "
                           f"segunda parte (liga: {round(liga * 100)}%)."))
    for col, texto in (("apuerta", "tiros a puerta"), ("corners", "córners")):
        valores = ps[f"{col}_{propio}"]
        if valores.notna().all():
            liga = df[f"{col}_{propio}"].mean()
            candidatos.append((abs(valores.mean() - liga) / max(liga, 1) * 2.5,
                               f"{El} promedia {_num(valores.mean())} {texto} por partido {lugar} "
                               f"(media de {papel}: {_num(liga)})."))
        rivales = ps[f"{col}_{ajeno}"]
        if col == "apuerta" and rivales.notna().all():
            liga = df[f"{col}_{ajeno}"].mean()
            candidatos.append((abs(rivales.mean() - liga) / max(liga, 1) * 2.5,
                               f"{El} concede {_num(rivales.mean())} tiros a puerta por partido {lugar} "
                               f"(media de {rival}: {_num(liga)})."))
    candidatos.sort(key=lambda c: c[0] * peso_muestra, reverse=True)
    return [frase for _, frase in candidatos[:maximo]]


# ------------------------------------------------------------------------------------------------ textos
def _texto_forma(df: pd.DataFrame, equipo: str, donde: str, tabla: pd.DataFrame) -> str:
    fila = tabla.set_index("equipo").loc[equipo] if equipo in set(tabla["equipo"]) else None
    El = el(equipo, True)
    partes = []
    if fila is not None:
        pos = int(fila["pos"])
        partes.append(f"{El} es {'líder' if pos == 1 else f'{pos}º'} con {_plural(int(fila['pts']), 'punto')} en "
                      f"{_plural(int(fila['pj']), 'partido')} ({_plural(int(fila['gf']), 'gol', 'goles')} a favor y "
                      f"{int(fila['gc'])} en contra).")
    f = forma(df, equipo)
    if f:
        v, e, d = f.count("V"), f.count("E"), f.count("D")
        ultimos = "su último partido" if len(f) == 1 else f"sus últimos {len(f)} partidos"
        partes.append(f"En {ultimos} suma {_plural(v, 'victoria')}, {_plural(e, 'empate')} y "
                      f"{_plural(d, 'derrota')} ({f}).")
    lugar = "en casa" if donde == "casa" else "fuera"
    for tipo, plantilla in (("victorias", "Lleva {n} victorias seguidas{l}."),
                            ("sin_ganar", "Encadena {n} partidos sin ganar{l}."),
                            ("sin_perder", "Acumula {n} partidos sin perder{l}.")):
        for d, l in ((None, ""), (donde, f" {lugar}")):
            n = racha(df, equipo, tipo, d)
            if n >= 3 and not (tipo == "sin_perder" and racha(df, equipo, "victorias", d) == n):
                partes.append(plantilla.format(n=n, l=l))
                break
    return " ".join(partes)


def _texto_h2h(df_todo: pd.DataFrame, local: str, visitante: str) -> str | None:
    hs = h2h(df_todo, local, visitante)
    if not hs:
        return None
    ultimo = hs[0]
    marcador = (f"{ultimo['local']} {int(ultimo['goles_local'])}-{int(ultimo['goles_visitante'])} "
                f"{ultimo['visitante']}")
    if len(hs) == 1:
        return f"Solo se han enfrentado una vez en las últimas temporadas: {marcador}."

    def gana(x, equipo):
        propios, ajenos = ((x["goles_local"], x["goles_visitante"]) if x["local"] == equipo
                           else (x["goles_visitante"], x["goles_local"]))
        return propios > ajenos
    gana_l = sum(gana(x, local) for x in hs)
    gana_v = sum(gana(x, visitante) for x in hs)
    texto = (f"En sus últimos {len(hs)} enfrentamientos, {el(local)} ganó {gana_l}, {el(visitante)} {gana_v} y hubo "
             f"{_plural(len(hs) - gana_l - gana_v, 'empate')}. El más reciente: {marcador}.")
    en_casa = [x for x in hs if x["local"] == local]
    if len(en_casa) >= 2 and all(x["goles_local"] > x["goles_visitante"] for x in en_casa):
        texto += f" {el(local, True)} ganó los {len(en_casa)} últimos disputados en su campo."
    return texto


def generar_previa(local: str, visitante: str, df_todo: pd.DataFrame, df_temporada: pd.DataFrame,
                   prob_1x2: tuple[float, float, float]) -> dict:
    tabla = clasificacion(df_temporada) if len(df_temporada) else pd.DataFrame(columns=["equipo"])
    pos = tabla.set_index("equipo")["pos"].to_dict() if len(tabla) else {}
    if local in pos and visitante in pos:
        titular = f"{el(local, True)} ({pos[local]}º) recibe {al(visitante)} ({pos[visitante]}º)"
        favorito = local if prob_1x2[0] > prob_1x2[2] else visitante
        titular += f"; {el(favorito)} parte como favorito." if abs(prob_1x2[0] - prob_1x2[2]) > 0.15 else \
            "; partido muy igualado."
    else:
        titular = f"{el(local, True)} recibe {al(visitante)}."
    p1, px, p2 = prob_1x2
    return {
        "titular": titular,
        "forma": [_texto_forma(df_temporada, local, "casa", tabla), _texto_forma(df_temporada, visitante, "fuera", tabla)],
        "h2h": _texto_h2h(df_todo, local, visitante),
        "datos": datos_destacados(df_temporada, local, "casa") + datos_destacados(df_temporada, visitante, "fuera"),
        "probabilidad": f"Victoria {del_(local)} {round(p1 * 100)}%, empate {round(px * 100)}%, "
                        f"victoria {del_(visitante)} {round(p2 * 100)}%.",
    }
