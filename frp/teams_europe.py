"""Teams from foreign leagues (football-data.co.uk) with the name ESPN uses in the Champions League.

Only needed for clubs that play or have played the Champions League: that way the joint model knows that the
Premier League's "Man City" and the Champions League's "Manchester City" are the same team. Everyone else keeps
their co.uk name. Hand-made table (automatic similarity matching failed: "Sporting CP" → "Porto").
"""

# ESPN name (Champions) -> co.uk name (domestic league)
ESPN_TO_COUK: dict[str, str] = {
    # England (E0)
    "Arsenal": "Arsenal", "Aston Villa": "Aston Villa", "Chelsea": "Chelsea", "Liverpool": "Liverpool",
    "Manchester City": "Man City", "Manchester United": "Man United", "Newcastle United": "Newcastle",
    "Tottenham Hotspur": "Tottenham",
    # Germany (D1)
    "Bayern Munich": "Bayern Munich", "Bayer Leverkusen": "Leverkusen", "Borussia Dortmund": "Dortmund",
    "RB Leipzig": "RB Leipzig", "VfB Stuttgart": "Stuttgart", "Eintracht Frankfurt": "Ein Frankfurt",
    "1. FC Union Berlin": "Union Berlin",
    # Italy (I1)
    "AC Milan": "Milan", "AS Roma": "Roma", "Atalanta": "Atalanta", "Bologna": "Bologna", "Como": "Como",
    "Internazionale": "Inter", "Juventus": "Juventus", "Lazio": "Lazio", "Napoli": "Napoli",
    # France (F1)
    "AS Monaco": "Monaco", "Brest": "Brest", "Lens": "Lens", "Lille": "Lille", "Marseille": "Marseille",
    "Paris Saint-Germain": "Paris SG",
    # Netherlands (N1)
    "Ajax Amsterdam": "Ajax", "Feyenoord Rotterdam": "Feyenoord", "PSV Eindhoven": "PSV Eindhoven",
    # Portugal (P1)
    "Benfica": "Benfica", "Braga": "Sp Braga", "FC Porto": "Porto", "Sporting CP": "Sp Lisbon",
    # Belgium (B1)
    "Antwerp": "Antwerp", "Club Brugge": "Club Brugge", "Union St.-Gilloise": "St. Gilloise",
    # Turkey (T1), Scotland (SC0), Greece (G1)
    "Fenerbahce": "Fenerbahce", "Galatasaray": "Galatasaray", "Celtic": "Celtic",
    "AEK Athens": "AEK", "Olympiacos": "Olympiakos",
}
COUK_TO_ESPN: dict[str, str] = {v: k for k, v in ESPN_TO_COUK.items()}


def european_name(couk_name: str) -> str:
    return COUK_TO_ESPN.get(couk_name.strip(), couk_name.strip())

# Champions League clubs from leagues we do NOT load (Austria, Norway, Czechia, Ukraine, Croatia…): they only have
# their Champions League matches. A Champions League club that is neither in a loaded league nor here makes
# tests/test_europe.py::test_no_champions_team_is_split_in_two fail (possibly a different name on co.uk).
CLUBS_WITHOUT_LEAGUE: set[str] = {
    "Bodo/Glimt", "Dinamo Zagreb", "F.C. København", "FK Qarabag", "Kairat Almaty", "LASK Linz", "Pafos",
    "RB Salzburg", "Red Star Belgrade", "SK Sturm Graz", "Sabah FK", "Shakhtar Donetsk", "Slavia Prague",
    "Slovan Bratislava", "Sparta Prague", "Viking FK", "Young Boys",
}
