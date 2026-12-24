"""Reads keys from the environment or a local .env file. Never prints values."""
import os
from pathlib import Path


def _read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def secret(name: str) -> str | None:
    value = os.environ.get(name) or _read_env_file(Path.cwd() / ".env").get(name)
    return value or None


COMPETITIONS = ("LaLiga", "Champions", "Copa")
# goal_factor / draw_factor: the drift alarm's corrections (frp/drift.py), per competition and never inherited
DRIFT_KEYS = ("goal_factor", "draw_factor")
_DEFAULTS = {"model_weight": 0.5, "xi": 0.0019, "goal_factor": 1.0, "draw_factor": 1.0}


def model_config(path: Path) -> dict[str, dict]:
    """Parameters per competition. Accepts the old format (a single block) and applies it to all of them."""
    import json
    data = json.loads(Path(path).read_text()) if Path(path).exists() else {}
    if "model_weight" in data:
        data = {c: dict(data) for c in COMPETITIONS}
    base = {k: v for k, v in data.get("LaLiga", {}).items() if k not in DRIFT_KEYS}
    return {c: {**_DEFAULTS, **base, **data.get(c, {})} for c in COMPETITIONS}


def write_model_config(path: Path, weight: float, xi: float) -> None:
    """The backtest's choice (weight, ξ) for every competition, keeping each one's drift factors."""
    import json
    path = Path(path)
    old = json.loads(path.read_text()) if path.exists() else {}
    if "model_weight" in old:  # old single-block format: no factors in it
        old = {}
    out = {c: {"model_weight": weight, "xi": xi, **{k: v for k, v in old.get(c, {}).items() if k in DRIFT_KEYS}}
           for c in COMPETITIONS}
    path.write_text(json.dumps(out, indent=2) + "\n")


def set_drift_factors(path: Path, competition: str, goal_factor: float, draw_factor: float) -> None:
    """Writes the drift alarm's factors into one competition's block, keeping everything else."""
    import json
    path = Path(path)
    data = json.loads(path.read_text()) if path.exists() else {}
    if "model_weight" in data:
        data = {c: dict(data) for c in COMPETITIONS}
    block = data.setdefault(competition, {})
    block["goal_factor"], block["draw_factor"] = round(goal_factor, 3), round(draw_factor, 3)
    path.write_text(json.dumps(data, indent=2) + "\n")
