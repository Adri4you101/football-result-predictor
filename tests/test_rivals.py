import json

import numpy as np

from frp import rivals
from frp.pool import RivalPicks


def _model():
    # 4 past matches: home favourites (P1 0.6) where "c" picked 2-1, 2-1, 1-0 and an away favourite where c picked 1-2;
    # "d" missed one pick (-1) in a home-favourite match
    probs = np.array([[0.6, 0.15], [0.61, 0.14], [0.59, 0.16], [0.15, 0.6]])
    picks = np.array([
        [[2, 1], [2, 1]],
        [[2, 1], [-1, -1]],
        [[1, 0], [3, 1]],
        [[1, 2], [0, 2]],
    ])
    return RivalPicks(probs, picks, ["c", "d"])


def test_likely_gives_the_most_common_picks_of_the_nearest_matches():
    got = rivals.likely(_model(), (0.6, 0.25, 0.15), k=3)
    assert got["c"] == [("2-1", 2 / 3), ("1-0", 1 / 3)]
    assert got["d"] == [("2-1", 0.5), ("3-1", 0.5)]  # the missing pick isn't counted


def test_likely_keeps_two_at_most():
    got = rivals.likely(_model(), (0.6, 0.25, 0.15), k=4)
    assert [s for s, _ in got["c"]] == ["2-1", "1-0"]


def test_annotate_adds_the_rivals_by_pair_with_aliases():
    pairs = {"us": ["a", "b"], "rivals": {"cd": ["c", "d"]}, "aliases": {"d": "Dee"}}
    data = {"matches": [
        {"home": "X", "away": "Y", "prob": {"1": 0.6, "X": 0.25, "2": 0.15}, "scored_after": "90"},
        {"home": "Z", "away": "W", "prob": {"1": 0.6, "X": 0.25, "2": 0.15}, "scored_after": "120"},
        {"home": "V", "away": "U", "rivals": [{"name": "old"}]},
    ]}
    n = rivals.annotate(data, _model(), pairs, k=3)
    assert n == 1
    first = data["matches"][0]["rivals"]
    assert [r["name"] for r in first] == ["c", "Dee"]
    assert first[0]["picks"] == [{"score": "2-1", "share": 0.67}, {"score": "1-0", "share": 0.33}]
    assert "rivals" not in data["matches"][1]  # scored after extra time: not the 90' Kicktipp result
    assert "rivals" not in data["matches"][2]  # no odds: an old guess is removed


def test_annotate_never_writes_our_pair():
    pairs = {"us": ["c", "b"], "rivals": {"cd": ["d"]}}
    data = {"matches": [{"home": "X", "away": "Y", "prob": {"1": 0.6, "X": 0.25, "2": 0.15}}]}
    rivals.annotate(data, RivalPicks(_model().probs, _model().picks[:, 1:], ["d"]), pairs, k=3)
    assert [r["name"] for r in data["matches"][0]["rivals"]] == ["d"]


def test_update_without_private_data_does_nothing(tmp_path):
    path = tmp_path / "laliga.json"
    path.write_text(json.dumps({"matches": [{"home": "X", "away": "Y", "prob": {"1": 0.6, "X": 0.25, "2": 0.15}}]}))
    assert rivals.update([path], picks_path=tmp_path / "none.csv", pairs_path=tmp_path / "none.json") == 0
    assert "rivals" not in json.loads(path.read_text())["matches"][0]


def test_telegram_lines():
    got = rivals.lines({"c": [("2-1", 0.6), ("1-0", 0.2)], "d": [("1-1", 1.0)]}, {"d": "Dee"})
    assert got == "Rivals (likely): c 2-1 (or 1-0) · Dee 1-1"
