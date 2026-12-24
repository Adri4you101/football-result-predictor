import json

from frp import crests

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50


def _teams(*teams):
    return {"sports": [{"leagues": [{"teams": [{"team": {"id": i, "displayName": d, "shortDisplayName": s,
                                                         "logos": [{"href": f"https://a.espncdn.com/i/teamlogos/soccer/500/{i}.png"}]}}
                                               for i, d, s in teams]}]}]}


def _site(tmp_path, home, away, opponents):
    games = [{"date": "2026-12-01", "opponent": o, "venue": "H", "score": "1-0"} for o in opponents]
    data = {"matches": [{"home": home, "away": away,
                         "profile": {"home": {"streaks": [{"label": "Last 5", "games": games}]},
                                     "away": {"streaks": [{"label": "Last 5", "games": []}]}}}]}
    path = tmp_path / "laliga.json"
    path.write_text(json.dumps(data))
    return path


def test_names_on_site_reads_teams_and_opponents(tmp_path):
    path = _site(tmp_path, "Betis", "Man City", ["Sevilla", "Nott'm Forest"])
    assert crests.names_on_site([path, tmp_path / "missing.json"]) == {"Betis", "Man City", "Sevilla", "Nott'm Forest"}


def test_espn_names_reach_ours():
    assert {"Betis", "Real Betis"} <= crests.candidates({"displayName": "Real Betis", "shortDisplayName": "Betis"})
    assert "Man City" in crests.candidates({"displayName": "Manchester City", "shortDisplayName": "Man City"})
    assert "Man United" in crests.candidates({"displayName": "Manchester United", "shortDisplayName": "Man Utd"})
    assert "Nott'm Forest" in crests.candidates({"displayName": "Nottingham Forest", "shortDisplayName": "Nottm Forest"})
    assert "Sp Gijon" in crests.candidates({"displayName": "Sporting Gijón", "shortDisplayName": "Sporting"})


def test_update_downloads_only_what_is_missing(tmp_path):
    path = _site(tmp_path, "Betis", "Man City", ["Sevilla", "Atlantis FC"])
    folder = tmp_path / "crests"
    leagues = {"esp.1": _teams(("244", "Real Betis", "Betis"), ("243", "Sevilla", "Sevilla")),
               "eng.1": _teams(("382", "Manchester City", "Man City"))}
    got = []

    def download(url):
        got.append(url)
        return PNG

    have, missing = crests.update([path], folder, fetch=lambda lg: leagues.get(lg, _teams()), download=download)
    assert (have, missing) == (3, ["Atlantis FC"])
    index = json.loads((folder.parent / "crests.json").read_text())
    assert index == {"Betis": "data/crests/244.png", "Man City": "data/crests/382.png", "Sevilla": "data/crests/243.png"}
    assert (folder / "244.png").read_bytes() == PNG
    assert all("h=64" in u and "/i/teamlogos/soccer/500/" in u for u in got) and len(got) == 3

    got.clear()  # second run: nothing new to fetch
    crests.update([path], folder, fetch=lambda lg: leagues.get(lg, _teams()), download=download)
    assert got == []


def test_a_bad_download_is_not_saved(tmp_path):
    path = _site(tmp_path, "Betis", "Sevilla", [])
    folder = tmp_path / "crests"
    leagues = {"esp.1": _teams(("244", "Real Betis", "Betis"), ("243", "Sevilla", "Sevilla"))}
    bad = {"244": b"<html>not an image</html>", "243": PNG}
    have, missing = crests.update([path], folder, fetch=lambda lg: leagues.get(lg, _teams()),
                                  download=lambda url: bad[url.split("/500/")[1].split(".png")[0]])
    assert (have, missing) == (1, ["Betis"])
    assert not (folder / "244.png").exists()


def test_a_league_that_fails_does_not_stop_the_rest(tmp_path):
    path = _site(tmp_path, "Betis", "Sevilla", [])

    def fetch(lg):
        if lg == "esp.1":
            raise RuntimeError("ESPN down")
        return _teams(("243", "Sevilla", "Sevilla")) if lg == "esp.2" else _teams()

    have, missing = crests.update([path], tmp_path / "crests", fetch=fetch, download=lambda url: PNG)
    assert (have, missing) == (1, ["Betis"])


def test_names_on_site_reads_the_results_tab(tmp_path):
    path = tmp_path / "results.json"
    path.write_text(json.dumps({"rounds": [{"matches": [{"home": "Zamora CF", "away": "Betis"}]}]}))
    assert crests.names_on_site([path]) == {"Zamora CF", "Betis"}
