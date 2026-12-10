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
_DEFAULTS = {"model_weight": 0.5, "xi": 0.0019}


def model_config(path: Path) -> dict[str, dict]:
    """Parameters per competition. Accepts the old format (a single block) and applies it to all of them."""
    import json
    data = json.loads(Path(path).read_text()) if Path(path).exists() else {}
    if "model_weight" in data:
        data = {c: dict(data) for c in COMPETITIONS}
    base = data.get("LaLiga", _DEFAULTS)
    return {c: {**_DEFAULTS, **base, **data.get(c, {})} for c in COMPETITIONS}
