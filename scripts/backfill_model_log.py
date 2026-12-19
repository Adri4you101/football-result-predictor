"""Rebuilds data/model_log.csv from the git history of site/data/ (phase 5): for each match, the last pick
published before kick-off. Run once from the repo root: python scripts/backfill_model_log.py"""
import json
import subprocess
from datetime import datetime

from frp.picklog import LOG, read_log, rows_from, write_log


def _english(d: dict) -> dict:
    """The website JSON had Spanish keys until 10 Dec 2026."""
    if "partidos" not in d:
        return d
    trial = lambda m: {"score": m["en_prueba"]["marcador"]} if m.get("en_prueba") else None  # noqa: E731
    return {"matches": [{"id": m["id"], "start_utc": m["inicio_utc"], "home": m["local"], "away": m["visitante"],
                         "matchday": m.get("jornada"), "prob": m.get("prob"),
                         "best": {"score": (m.get("mejor") or {}).get("marcador")}, "trial": trial(m)}
                        for m in d["partidos"]]}


def _dedupe(log: dict) -> dict:
    """LaLiga ids changed source (fixtures fallback → football-data.org): one row per teams and day, the latest."""
    seen = {}
    for key, r in sorted(log.items(), key=lambda kv: kv[0][1].isdigit() and len(kv[0][1]) < 9):
        seen[(r["competition"], r["home"], r["away"], r["start_utc"][:10])] = key
    return {k: log[k] for k in seen.values()}


def main() -> None:
    commits = subprocess.check_output(["git", "log", "--reverse", "--format=%H %cI", "--", "site/data/"],
                                      text=True).split("\n")
    log = read_log(LOG)
    for line in filter(None, commits):
        sha, when = line.split()
        when = datetime.fromisoformat(when)
        data = {}
        for stem in ("laliga", "champions", "copa"):
            try:
                data[stem] = _english(json.loads(subprocess.check_output(["git", "show", f"{sha}:site/data/{stem}.json"],
                                                                stderr=subprocess.DEVNULL)))
            except (subprocess.CalledProcessError, json.JSONDecodeError):
                continue
        for r in rows_from(data):
            start = datetime.fromisoformat(r["start_utc"].replace("Z", "+00:00"))
            if start > when:
                log[(r["competition"], r["id"])] = r
    log = _dedupe(log)
    write_log(log, LOG)
    print(f"{len(log)} matches in {LOG}")


if __name__ == "__main__":
    main()
