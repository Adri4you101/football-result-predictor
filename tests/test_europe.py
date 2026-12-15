from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from synthetic import simulate

from frp.sources.europe import load_europe
from frp.teams import ALIASES, _key
from frp.teams_europe import ESPN_TO_COUK, european_name

FIX = Path(__file__).parent / "fixtures"


def test_load_europe_uses_espn_names():
    df = load_europe([FIX / "E0_mini.csv"])
    assert list(df.home) == ["Manchester City", "Newcastle United"]
    assert list(df.away) == ["Burnley", "Tottenham Hotspur"]  # Burnley don't play the Champions League: unchanged
    assert set(df.competition) == {"E0"} and not df.neutral.any()
    assert df.iloc[0].odds_1 == 1.21 and df.iloc[0].odds_over25 == 1.5


def test_european_names_do_not_clash_with_spanish_ones():
    for espn in ESPN_TO_COUK:
        assert _key(espn) not in ALIASES, espn
    assert european_name("Paris SG") == "Paris Saint-Germain"
    assert european_name("Sp Lisbon") == "Sporting CP"


def test_copa_filter_does_not_remove_foreign_leagues():
    from frp.model.dixon_coles import fit
    league = simulate().assign(competition="LaLiga", neutral=False)
    day = league.date.max()
    extra = pd.DataFrame([(day + timedelta(days=k), f"X{k % 3}", f"Y{k % 2}", 2, 1) for k in range(1, 7)],
                         columns=["date", "home", "away", "home_goals", "away_goals"]).assign(
        odds_1=np.nan, odds_x=np.nan, odds_2=np.nan, competition="E0", neutral=False)
    m = fit(pd.concat([league, extra], ignore_index=True), ref_date=day + timedelta(days=10), xi=0.0)
    assert "X0" in m.attack and "E0" in m.level
    # a foreign-league team doesn't get the Copa lower-division prior
    assert abs(m.attack["X0"] - m.attack["Y0"]) < 1.0 and m.attack["X0"] > -0.3


def test_no_champions_team_is_split_in_two():
    """Every ESPN Champions League team is either in a loaded league (through the table) or in the list of clubs
    from leagues not included. A new club with another name on co.uk ("Nottingham Forest" / "Nott'm Forest")
    would make this fail."""
    from frp.cli import ESPN, EUROPE, history
    from frp.sources.espn import load
    from frp.teams_europe import CLUBS_WITHOUT_LEAGUE
    domestic = set(load_europe(sorted(EUROPE.glob("*.csv"))).home) | set(history().home)
    champions = {n for p in load(ESPN / "Champions") for n in (p.home, p.away)}
    loose = champions - domestic
    assert loose <= CLUBS_WITHOUT_LEAGUE, f"Neither in a league nor in the list: {sorted(loose - CLUBS_WITHOUT_LEAGUE)}"


def _client(responses):
    import httpx

    def respond(req):
        for key, (code, body) in responses.items():
            if key in str(req.url):
                return httpx.Response(code, content=body)
        return httpx.Response(404, content=b"no")
    return httpx.Client(transport=httpx.MockTransport(respond))


def test_download_does_not_overwrite_with_garbage(tmp_path):
    import pytest

    from frp.sources.couk import download
    path = tmp_path / "E0_2627.csv"
    good = (FIX / "E0_mini.csv").read_bytes()
    download("https://x/2627/E0.csv", path, client=_client({"E0": (200, good)}))
    with pytest.raises(ValueError):
        download("https://x/2627/E0.csv", path, client=_client({"E0": (200, b"<html>maintenance</html>")}))
    assert path.read_bytes() == good and not path.with_suffix(".tmp").exists()


def test_download_europe_carries_on_if_a_league_fails(tmp_path):
    from frp.sources.europe import download_europe
    good = (FIX / "E0_mini.csv").read_bytes()
    failures = download_europe(tmp_path, seasons=["2627"], leagues=["E0", "D1", "I1"],
                               client=_client({"/E0.csv": (200, good), "/I1.csv": (200, good)}))
    assert failures == ["D1_2627"]
    assert (tmp_path / "E0_2627.csv").exists() and (tmp_path / "I1_2627.csv").exists()


def test_load_europe_skips_unreadable_files(tmp_path, capsys):
    bad = tmp_path / "D1_2627.csv"
    bad.write_text("<html>error</html>")
    df = load_europe([FIX / "E0_mini.csv", bad])
    assert len(df) == 2 and "D1_2627" in capsys.readouterr().out


def test_download_europe_also_refreshes_previous_season(tmp_path):
    from frp.sources.europe import download_europe
    good = (FIX / "E0_mini.csv").read_bytes()
    requested = []

    def respond(req):
        import httpx
        requested.append(req.url.path)
        return httpx.Response(200, content=good)
    import httpx
    c = httpx.Client(transport=httpx.MockTransport(respond))
    download_europe(tmp_path, seasons=["2425", "2526", "2627"], leagues=["E0"], client=c)
    download_europe(tmp_path, seasons=["2425", "2526", "2627"], leagues=["E0"], client=c)
    assert requested[3:] == ["/mmz4281/2526/E0.csv", "/mmz4281/2627/E0.csv"]


def test_copa_only_team_gets_the_prior_and_foreign_league_teams_do_not():
    from frp.model.dixon_coles import LOWER_DIVISION_PRIOR, fit
    league = simulate().assign(competition="LaLiga", neutral=False)
    day = league.date.max()
    rows = [(day + timedelta(days=k), f"X{k % 4}", f"X{(k + 1) % 4}", 1, 1, "E0") for k in range(1, 13)]
    rows.append((day + timedelta(days=20), "Minnow", "C", 1, 1, "Copa"))
    extra = pd.DataFrame(rows, columns=["date", "home", "away", "home_goals", "away_goals", "competition"]
                         ).assign(odds_1=np.nan, odds_x=np.nan, odds_2=np.nan, neutral=False)
    m = fit(pd.concat([league, extra], ignore_index=True), ref_date=day + timedelta(days=30), xi=0.0)
    assert m.attack["Minnow"] < LOWER_DIVISION_PRIOR[0] + 0.3  # pulled towards the lower-division prior
    assert all(abs(m.attack[f"X{k}"]) < 0.3 for k in range(4))  # foreign league: towards the mean, not the prior


def test_segunda_uses_canonical_and_espn_names():
    df = load_europe([FIX / "SP2_mini.csv"])
    assert set(df.competition) == {"SP2"}
    assert list(df.home) == ["Cádiz", "Sporting Gijón", "Sporting Gijón"]  # canonical (LaLiga) and ESPN Copa names
    assert list(df.away) == ["Celta B", "CD Sabadell", "Burgos"]  # reserve sides keep their co.uk name


def test_no_segunda_team_is_split_from_its_copa_name():
    """Every first-team Segunda side of the last two seasons appears with the same name in the ESPN Copa data
    (all of them enter the Copa). A new club with another name on co.uk would make this fail."""
    from frp.cli import ESPN, EUROPE
    from frp.sources.espn import load
    paths = sorted(EUROPE.glob("SP2_*.csv"))[-2:]
    assert paths, "no Segunda files downloaded"
    df = load_europe(paths)
    segunda = {n for n in set(df.home) | set(df.away) if not n.endswith(" B")}
    copa = {n for p in load(ESPN / "Copa") for n in (p.home, p.away)}
    assert segunda <= copa, f"Segunda names not in the Copa data: {sorted(segunda - copa)}"


def test_copa_matches_against_segunda_sides_are_kept():
    """A Copa match between a Segunda side and a minnow says how the minnow does against a rated team: kept."""
    from frp.model.dixon_coles import fit
    league = simulate().assign(competition="LaLiga", neutral=False)
    day = league.date.max()
    segunda = pd.DataFrame([(day + timedelta(days=k), f"S{k % 4}", f"S{(k + 1) % 4}", 1, 1) for k in range(1, 9)],
                           columns=["date", "home", "away", "home_goals", "away_goals"])
    copa = pd.DataFrame([(day + timedelta(days=20 + k), "Minnow", f"S{k}", 0, 0) for k in range(3)],
                        columns=["date", "home", "away", "home_goals", "away_goals"])
    data = pd.concat([league, segunda.assign(competition="SP2"), copa.assign(competition="Copa")], ignore_index=True)
    data = data.assign(neutral=False)
    m = fit(data, ref_date=day + timedelta(days=30), xi=0.0)
    assert "Minnow" in m.attack


def test_segunda_only_trains_the_copa_model():
    """Measured: the Segunda improves the Copa (log-loss 0.610 → 0.583) and adds nothing to the Champions League."""
    from frp.cli import training_for
    assert "SP2" in set(training_for("Copa").competition)
    assert "SP2" not in set(training_for("Champions").competition)
    assert "E0" in set(training_for("Champions").competition)
