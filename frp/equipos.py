"""Nombres canónicos de equipos. Un nombre desconocido es un error: nunca se pierden partidos en silencio."""
import unicodedata


class EquipoDesconocido(KeyError):
    def __init__(self, nombre: str):
        super().__init__(f"Equipo desconocido: '{nombre}'. Añádelo a frp/equipos.py")
        self.nombre = nombre

    def __str__(self) -> str:
        return self.args[0]


# canónico -> variantes (co.uk, football-data.org, nombres cortos)
_VARIANTES: dict[str, list[str]] = {
    "Alavés": ["Alaves", "Deportivo Alavés", "Deportivo Alaves"],
    "Almería": ["Almeria", "UD Almería"],
    "Athletic Club": ["Ath Bilbao", "Athletic Bilbao", "Athletic"],
    "Atlético de Madrid": ["Ath Madrid", "Club Atlético de Madrid", "Atletico Madrid", "Atleti"],
    "Barcelona": ["FC Barcelona", "Barça"],
    "Betis": ["Real Betis", "Real Betis Balompié"],
    "Cádiz": ["Cadiz", "Cádiz CF"],
    "Celta": ["RC Celta de Vigo", "RC Celta", "Celta Vigo", "Celta de Vigo"],
    "Elche": ["Elche CF"],
    "Espanyol": ["Espanol", "RCD Espanyol de Barcelona", "RCD Espanyol"],
    "Getafe": ["Getafe CF"],
    "Girona": ["Girona FC"],
    "Granada": ["Granada CF"],
    "Las Palmas": ["UD Las Palmas"],
    "Leganés": ["Leganes", "CD Leganés"],
    "Levante": ["Levante UD"],
    "Deportivo de La Coruña": ["La Coruna", "RC Deportivo La Coruña", "RC Deportivo", "Deportivo La Coruña", "Deportivo",
                               "Deportivo de A Coruña"],
    "Málaga": ["Malaga", "Málaga CF", "Malaga CF"],
    "Mallorca": ["RCD Mallorca"],
    "Osasuna": ["CA Osasuna"],
    "Oviedo": ["Real Oviedo"],
    "Racing de Santander": ["Santander", "Real Racing Club de Santander", "Racing Santander", "Racing Club",
                            "Real Racing Club"],
    "Rayo Vallecano": ["Vallecano", "Rayo Vallecano de Madrid", "Rayo"],
    "Real Madrid": ["Real Madrid CF"],
    "Real Sociedad": ["Sociedad", "Real Sociedad de Fútbol"],
    "Sevilla": ["Sevilla FC"],
    "Valencia": ["Valencia CF"],
    "Valladolid": ["Real Valladolid CF", "Real Valladolid"],
    "Villarreal": ["Villarreal CF"],
}


def _clave(nombre: str) -> str:
    sin_acentos = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return " ".join(sin_acentos.lower().split())


ALIAS: dict[str, str] = {}
for _canonico, _vars in _VARIANTES.items():
    for _v in [_canonico, *_vars]:
        ALIAS[_clave(_v)] = _canonico


def normalizar(nombre: str) -> str:
    try:
        return ALIAS[_clave(nombre)]
    except KeyError:
        raise EquipoDesconocido(nombre.strip()) from None
