"""Log of the model's picks (phase 5): the last pick published before each match started.

Every `predict` run upserts the matches that haven't started yet, so once a match kicks off its row is frozen with
the pick Adrián saw last (alerts included). It's public (no personal data): `data/model_log.csv`.
"""
import csv
import os
from datetime import datetime
from pathlib import Path

LOG = Path("data/model_log.csv")
FIELDS = ["competition", "id", "start_utc", "round", "home", "away", "pick", "trial_pick", "p1", "px", "p2"]
# Premier League: Boxing Day only, but its rows stay after 27 Dec (the results tab reads them).
COMPETITIONS = {"laliga": "LaLiga", "champions": "Champions", "copa": "Copa", "premier": "Premier"}


def _start(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def read_log(path: Path = LOG) -> dict[tuple[str, str], dict]:
    if not Path(path).exists():
        return {}
    with open(path, newline="") as f:
        return {(r["competition"], r["id"]): r for r in csv.DictReader(f)}


def rows_from(data: dict[str, dict]) -> list[dict]:
    """One row per match of the website JSONs (keyed by file stem: laliga, champions, copa, premier)."""
    out = []
    for stem, comp in COMPETITIONS.items():
        for p in (data.get(stem) or {}).get("matches", []):
            if not (p.get("best") or {}).get("score"):
                continue
            prob = p.get("prob") or {}
            out.append({"competition": comp, "id": str(p["id"]), "start_utc": p["start_utc"],
                        "round": p.get("matchday") or (p.get("knockout") or {}).get("round") or p.get("round") or "",
                        "home": p["home"], "away": p["away"], "pick": p["best"]["score"],
                        "trial_pick": (p.get("trial") or {}).get("score") or "",
                        **{k: f"{prob.get(x, 0):.4f}" for k, x in (("p1", "1"), ("px", "X"), ("p2", "2"))}})
    return out


def update_log(data: dict[str, dict], now: datetime, path: Path = LOG) -> int:
    """Upserts the matches that haven't started yet; started ones keep their last pre-match pick."""
    log = read_log(path)
    n = 0
    for r in rows_from(data):
        if _start(r["start_utc"]) > now:
            log[(r["competition"], r["id"])] = r
            n += 1
    write_log(log, path)
    return n


def write_log(log: dict, path: Path = LOG) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(log.values(), key=lambda r: (r["start_utc"], r["competition"], r["id"])))
    os.replace(tmp, path)
