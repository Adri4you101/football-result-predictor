"""Equipos de las ligas extranjeras (football-data.co.uk) con el nombre que usa ESPN en la Champions.

Solo hace falta para los que juegan o han jugado Champions: así el modelo conjunto reconoce que el
"Man City" de la Premier y el "Manchester City" de la Champions son el mismo equipo. El resto conserva su
nombre de co.uk. Tabla hecha a mano (el emparejado automático por similitud fallaba: "Sporting CP" → "Porto").
"""

# Nombre ESPN (Champions) -> nombre co.uk (liga doméstica)
ESPN_A_COUK: dict[str, str] = {
    # Inglaterra (E0)
    "Arsenal": "Arsenal", "Aston Villa": "Aston Villa", "Chelsea": "Chelsea", "Liverpool": "Liverpool",
    "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle",
    "Tottenham Hotspur": "Tottenham",
    # Alemania (D1)
    "Bayern Munich": "Bayern Munich", "Bayer Leverkusen": "Leverkusen", "Borussia Dortmund": "Dortmund",
    "RB Leipzig": "RB Leipzig", "VfB Stuttgart": "Stuttgart", "Eintracht Frankfurt": "Ein Frankfurt",
    "1. FC Union Berlin": "Union Berlin",
    # Italia (I1)
    "AC Milan": "Milan", "AS Roma": "Roma", "Atalanta": "Atalanta", "Bologna": "Bologna", "Como": "Como",
    "Internazionale": "Inter", "Juventus": "Juventus", "Lazio": "Lazio", "Napoli": "Napoli",
    # Francia (F1)
    "AS Monaco": "Monaco", "Brest": "Brest", "Lens": "Lens", "Lille": "Lille", "Marseille": "Marseille",
    "Paris Saint-Germain": "Paris SG",
    # Países Bajos (N1)
    "Ajax Amsterdam": "Ajax", "Feyenoord Rotterdam": "Feyenoord", "PSV Eindhoven": "PSV Eindhoven",
    # Portugal (P1)
    "Benfica": "Benfica", "Braga": "Sp Braga", "FC Porto": "Porto", "Sporting CP": "Sp Lisbon",
    # Bélgica (B1)
    "Antwerp": "Antwerp", "Club Brugge": "Club Brugge", "Union St.-Gilloise": "St. Gilloise",
    # Turquía (T1), Escocia (SC0), Grecia (G1)
    "Fenerbahce": "Fenerbahce", "Galatasaray": "Galatasaray", "Celtic": "Celtic",
    "AEK Athens": "AEK", "Olympiacos": "Olympiakos",
}
COUK_A_ESPN: dict[str, str] = {v: k for k, v in ESPN_A_COUK.items()}


def nombre_europeo(nombre_couk: str) -> str:
    return COUK_A_ESPN.get(nombre_couk.strip(), nombre_couk.strip())

# Clubes de Champions de ligas que NO cargamos (Austria, Noruega, Chequia, Ucrania, Croacia…): solo tienen sus
# partidos de Champions. Un club de Champions que no esté en ninguna liga cargada ni aquí hace fallar
# tests/test_europa.py::test_ningun_equipo_de_champions_se_parte_en_dos (posible nombre distinto en co.uk).
CLUBES_SIN_LIGA: set[str] = {
    "Bodo/Glimt", "Dinamo Zagreb", "F.C. København", "FK Qarabag", "Kairat Almaty", "LASK Linz", "Pafos",
    "RB Salzburg", "Red Star Belgrade", "SK Sturm Graz", "Sabah FK", "Shakhtar Donetsk", "Slavia Prague",
    "Slovan Bratislava", "Sparta Prague", "Viking FK", "Young Boys",
}
