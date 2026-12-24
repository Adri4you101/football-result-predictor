from datetime import date, timedelta

import numpy as np
import pytest

from frp import drift
from frp.model.dixon_coles import matrix
from frp.model.knockout import adjust_draws
from frp.model.market import prob_1x2


def _season(n=300, goals=1.0, draws=1.0, seed=1):
    """Simulated season: the model says matrix(lh, la, rho); results are drawn from a (possibly biased) truth."""
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n):
        lh, la = rng.uniform(1.1, 1.8), rng.uniform(0.8, 1.4)
        model = matrix(lh, la, -0.05)
        truth = matrix(lh * goals, la * goals, -0.05)
        if draws != 1.0:
            truth = adjust_draws(truth, draws)
        flat = truth.ravel() / truth.sum()
        i, j = np.unravel_index(rng.choice(flat.size, p=flat), truth.shape)
        rows.append(drift.Row(date(2026, 8, 15) + timedelta(days=k // 3), lh, la, -0.05, prob_1x2(model),
                              (int(i), int(j))))
    return rows


NONE = {"goal_factor": 1.0, "draw_factor": 1.0}


def test_row_matrix_follows_the_production_order():
    r = drift.Row(date(2026, 9, 1), 1.4, 1.1, -0.05, (0.5, 0.25, 0.25), (1, 0))
    from frp.model.market import blend
    expected = adjust_draws(blend(matrix(1.4 * 1.1, 1.1 * 1.1, -0.05), (0.5, 0.25, 0.25), 0.5), 1.2)
    assert np.allclose(drift.row_matrix(r, 1.1, 1.2), expected)


def test_an_unbiased_season_changes_nothing():
    d = drift.decide(_season(), NONE)
    assert (d.goal_factor, d.draw_factor, d.changed) == (1.0, 1.0, False)


def test_too_few_goals_lowers_the_goal_factor():
    rows = _season(goals=0.85)
    b = drift.biases(rows)
    assert b["goals"]["hi"] < 0  # fewer goals than predicted, clearly
    d = drift.decide(rows, NONE)
    assert 0.85 <= d.goal_factor < 1.0 and d.changed


def test_more_draws_raise_the_draw_factor():
    d = drift.decide(_season(draws=1.4), NONE)
    assert 1.0 < d.draw_factor <= 1.15 and d.changed


def test_too_few_matches_resets_to_one():
    d = drift.decide(_season(n=40, goals=0.85), {"goal_factor": 0.95, "draw_factor": 1.0})
    assert (d.goal_factor, d.draw_factor, d.changed) == (1.0, 1.0, True)
    assert "too few matches" in " ".join(d.reasons)


def test_a_bias_that_went_away_goes_back_to_one():
    d = drift.decide(_season(), {"goal_factor": 0.95, "draw_factor": 1.0})
    assert (d.goal_factor, d.changed) == (1.0, True)


def test_report_explains_in_plain_numbers():
    rows = _season(goals=0.85)
    d = drift.decide(rows, NONE)
    text = drift.report(d, drift.biases(rows), {"Champions": {"n": 18, "draws_expected": 0.22, "draws_actual": 0.28,
                                                              "home_expected": 0.45, "home_actual": 0.5}})
    assert "300 matches" in text and "goals per match" in text and "×" in text
    assert "Champions" in text and "18 matches" in text


@pytest.mark.parametrize("current", [NONE, {"goal_factor": 1.1, "draw_factor": 0.9}])
def test_factors_stay_in_bounds(current):
    d = drift.decide(_season(goals=0.6, draws=2.0), current)
    assert 0.85 <= d.goal_factor <= 1.15 and 0.85 <= d.draw_factor <= 1.15


def test_cmd_drift_writes_config_and_telegram_only_on_change(tmp_path, monkeypatch):
    import json
    from datetime import datetime, timezone

    from frp import cli
    cfg, doc, res = tmp_path / "config.json", tmp_path / "DRIFT.md", tmp_path / "results.json"
    cfg.write_text(json.dumps({"LaLiga": {"model_weight": 0.5, "xi": 0.0019}}))
    res.write_text(json.dumps({"rounds": [{"matches": [
        {"competition": "Champions", "result": "1-1", "p": [0.5, 0.25, 0.25]},
        {"competition": "LaLiga", "result": "2-0", "p": [0.5, 0.25, 0.25]}]}]}))
    sent = []
    monkeypatch.setattr("frp.alerts.send_telegram", lambda token, chat, text, client=None: sent.append(text))
    monkeypatch.setattr("frp.config.secret", lambda name: "x")
    monkeypatch.setattr("frp.evaluation.predictions", lambda *a, **k: [])
    now = datetime(2026, 12, 28, 6, 17, tzinfo=timezone.utc)
    kw = dict(now=now, config_path=cfg, drift_doc=doc, results_path=res)

    monkeypatch.setattr(drift, "season_rows", lambda preds: _season(goals=0.85))
    assert cli.cmd_drift(telegram=True, **kw) == 0
    laliga = json.loads(cfg.read_text())["LaLiga"]
    assert laliga["goal_factor"] < 1.0 and laliga["model_weight"] == 0.5
    assert len(sent) == 1 and "From today" in sent[0] and "Champions (1 matches" in sent[0]
    assert doc.read_text().startswith("# Drift alarm") and "2026-12-28" in doc.read_text()

    monkeypatch.setattr(drift, "season_rows", lambda preds: _season(goals=0.85))
    cli.cmd_drift(telegram=True, **kw)  # same bias, same factor: nothing new to say
    assert len(sent) == 1 and doc.read_text().count("## 2026-12-28") == 2
