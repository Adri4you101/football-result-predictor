import math
from datetime import date
from pathlib import Path

from frp.sources.couk import load_matches

MINI = Path(__file__).parent / "fixtures" / "SP1_mini.csv"


def test_load_matches_dates_and_odds():
    df = load_matches([MINI])
    assert list(df.columns) == ["date", "home", "away", "home_goals", "away_goals",
                                "odds_1", "odds_x", "odds_2", "odds_over25", "odds_under25"]
    assert (df.iloc[0].odds_over25, df.iloc[0].odds_under25) == (1.80, 2.05)
    assert math.isnan(df.iloc[1].odds_over25)
    assert len(df) == 4  # the row without goals is dropped
    assert df["date"].tolist()[:2] == [date(2025, 8, 15), date(2025, 8, 16)]
    a = df.iloc[0]
    assert (a.home, a.away, a.home_goals, a.away_goals) == ("Atlético de Madrid", "Athletic Club", 2, 1)
    # pre-match average, the same one available in production (never Pinnacle closing odds)
    assert (a.odds_1, a.odds_x, a.odds_2) == (1.92, 3.45, 4.4)
    assert df.iloc[1].odds_1 == 1.32
    assert df.iloc[2].odds_1 == 1.5  # B365 only
    assert math.isnan(df.iloc[3].odds_1)


def test_download_seasons_only_fetches_current_if_others_exist(tmp_path):
    import httpx

    from frp.sources.couk import download_seasons
    requested = []

    def respond(req):
        requested.append(req.url.path)
        return httpx.Response(200, content=MINI.read_bytes())
    client = httpx.Client(transport=httpx.MockTransport(respond))
    download_seasons(["2425", "2526", "2627"], tmp_path, client=client)
    assert len(requested) == 3
    download_seasons(["2425", "2526", "2627"], tmp_path, client=client)
    # the current and the previous one (in case, after a season change, it's still missing its last matchdays)
    assert requested[3:] == ["/mmz4281/2526/SP1.csv", "/mmz4281/2627/SP1.csv"]


def test_previous_season_failure_does_not_abort(tmp_path, capsys):
    import httpx

    from frp.sources.couk import download_seasons

    def respond(req):
        if "/2526/" in req.url.path:
            return httpx.Response(503, content=b"")
        return httpx.Response(200, content=MINI.read_bytes())
    paths = download_seasons(["2526", "2627"], tmp_path, client=httpx.Client(transport=httpx.MockTransport(respond)))
    assert (tmp_path / "SP1_2627.csv").exists() and len(paths) == 2
    assert "2526" in capsys.readouterr().out


def test_truncated_download_does_not_replace_the_saved_copy(tmp_path):
    import httpx
    import pytest

    from frp.sources.couk import download
    full = MINI.read_bytes()
    lines = full.split(b"\n")
    truncated = b"\n".join(lines[:3]) + b"\n"
    dest = tmp_path / "SP1_2627.csv"
    dest.write_bytes(full)
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, content=truncated)))
    with pytest.raises(ValueError, match="truncated"):
        download("https://x/SP1.csv", dest, client=client)
    assert dest.read_bytes() == full
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, content=full)))
    download("https://x/SP1.csv", dest, client=client)  # same size: fine
