"""Real 2025/26 knockout ties replayed as if upcoming (experiments/knockouts/dry_run.py): single matches, first and
second legs, a second leg with extra time and both finals must produce the JSON the website expects."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_knockout_dry_run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    spec = importlib.util.spec_from_file_location("dry_run", ROOT / "experiments/knockouts/dry_run.py")
    dry_run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dry_run)
    assert dry_run.main(tmp_path) == 0, capsys.readouterr().out
    copa = json.loads((tmp_path / "copa.json").read_text())["matches"]
    assert {m["knockout"]["type"] for m in copa} == {"single", "first_leg", "second_leg", "final"}
