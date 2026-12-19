from datetime import datetime, timezone

from frp.picklog import read_log, update_log


def _data(pick, start="2026-12-20T20:00:00Z"):
    m = {"id": 7, "start_utc": start, "home": "Deportivo de La Coruña", "away": "Real Madrid", "matchday": 17,
         "prob": {"1": 0.2, "X": 0.25, "2": 0.55}, "best": {"score": pick}, "trial": {"score": "0-2"}}
    return {"laliga": {"matches": [m]}, "copa": {"matches": []}}


def test_log_keeps_the_last_pick_before_kick_off(tmp_path):
    path = tmp_path / "model_log.csv"
    assert update_log(_data("1-2"), datetime(2026, 12, 19, tzinfo=timezone.utc), path) == 1
    update_log(_data("0-2"), datetime(2026, 12, 20, 19, tzinfo=timezone.utc), path)  # updated before kick-off
    update_log(_data("1-1"), datetime(2026, 12, 20, 21, tzinfo=timezone.utc), path)  # after: frozen
    r = read_log(path)[("LaLiga", "7")]
    assert r["pick"] == "0-2" and r["trial_pick"] == "0-2" and r["round"] == "17" and r["p2"] == "0.5500"
