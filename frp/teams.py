"""Canonical team names. An unknown name is an error: matches are never dropped silently."""
import unicodedata


class UnknownTeam(KeyError):
    def __init__(self, name: str):
        super().__init__(f"Unknown team: '{name}'. Add it to frp/teams.py")
        self.name = name

    def __str__(self) -> str:
        return self.args[0]


# canonical -> variants (co.uk, football-data.org, short names)
_VARIANTS: dict[str, list[str]] = {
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


def _key(name: str) -> str:
    no_accents = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return " ".join(no_accents.lower().split())


ALIASES: dict[str, str] = {}
for _canonical, _vars in _VARIANTS.items():
    for _v in [_canonical, *_vars]:
        ALIASES[_key(_v)] = _canonical


def normalize(name: str) -> str:
    try:
        return ALIASES[_key(name)]
    except KeyError:
        raise UnknownTeam(name.strip()) from None


# Segunda División (co.uk "SP2") -> ESPN Copa name, for clubs that never played LaLiga in our data (those are
# covered by the aliases above). Reserve sides ("Celta B") can't play the Copa and keep their co.uk name.
SEGUNDA_TO_ESPN: dict[str, str] = {
    "Albacete": "Albacete", "Alcorcon": "AD Alcorcón", "Amorebieta": "Amorebieta", "Andorra": "FC Andorra",
    "Burgos": "Burgos", "Cartagena": "FC Cartagena", "Castellon": "Castellón", "Ceuta": "Ceuta",
    "Cordoba": "Córdoba", "Cultural Leonesa": "Cultural Leonesa", "Eibar": "Eibar", "Eldense": "Eldense",
    "Ferrol": "Racing Ferrol", "Huesca": "Huesca", "Mirandes": "Mirandés", "Sabadell": "CD Sabadell",
    "Sp Gijon": "Sporting Gijón", "Tenerife": "Tenerife", "Zaragoza": "Real Zaragoza",
}


def segunda_name(couk_name: str) -> str:
    name = couk_name.strip()
    try:
        return normalize(name)
    except UnknownTeam:
        return SEGUNDA_TO_ESPN.get(name, name)
