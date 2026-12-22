"""Phase 5: Adrián vs the model vs the "on trial" model, per week and competition.

Adrián's picks are private: a CSV (`competition,home,away,prediction[,date]`, names as on the website) kept in a
private repo that the workflow checks out into `data/private/` (gitignored). Only aggregates are printed or sent.
The model's picks come from `data/model_log.csv` (the last pick before kick-off) and the results from the same
sources as the backtest (co.uk for LaLiga, ESPN for the Champions League and Copa, scored as in Kicktipp).
"""
import csv
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from frp.kicktipp import points

MINE = Path("data/private/my_predictions.csv")


@dataclass(frozen=True)
class Row:
    competition: str
    start: datetime
    actual: tuple[int, int]
    you: tuple[int, int] | None
    model: tuple[int, int]
    trial: tuple[int, int] | None


def score(s: str) -> tuple[int, int] | None:
    try:
        a, b = (int(x) for x in s.strip().replace(":", "-").split("-"))
        return a, b
    except (ValueError, AttributeError):
        return None


def _name(s: str) -> str:
    from frp.teams import UnknownTeam, normalize
    try:
        s = normalize(s)
    except UnknownTeam:
        pass
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def _start(r: dict) -> datetime:
    return datetime.fromisoformat(r["start_utc"].replace("Z", "+00:00"))


def read_mine(path: Path = MINE) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r.get("home") and r.get("prediction")]


def build_rows(log: dict, results: dict[tuple[str, str], tuple[int, int]], mine: list[dict],
               now: datetime) -> tuple[list[Row], int]:
    """Finished matches of the log with a result, each with Adrián's pick if he logged it. Also returns how many
    of his rows didn't match any finished match (wrong name or date, or not played yet)."""
    finished = [r for r in log.values() if _start(r) < now and (r["competition"], r["id"]) in results]
    index: dict[tuple, list[dict]] = {}
    for r in finished:
        index.setdefault((r["competition"].lower(), _name(r["home"]), _name(r["away"])), []).append(r)
    yours: dict[tuple[str, str], tuple[int, int]] = {}
    unmatched = 0
    for m in mine:
        candidates = index.get(((m.get("competition") or "LaLiga").strip().lower(), _name(m["home"]),
                                _name(m["away"])), [])
        if m.get("date"):
            d = date.fromisoformat(m["date"].strip())
            candidates = [r for r in candidates if abs((_start(r).date() - d).days) <= 1]
        pick = score(m["prediction"])
        if not candidates or pick is None:
            unmatched += 1
            continue
        r = max(candidates, key=_start)  # without a date: the latest meeting
        yours[(r["competition"], r["id"])] = pick
    rows = [Row(r["competition"], _start(r), results[(r["competition"], r["id"])], yours.get((r["competition"], r["id"])),
                score(r["pick"]), score(r["trial_pick"])) for r in finished if score(r["pick"])]
    return sorted(rows, key=lambda x: x.start), unmatched


@dataclass
class Tally:
    matches: int = 0
    you: int = 0
    model: int = 0
    trial: int = 0
    trial_model: int = 0  # model points on the matches the trial model also has
    trial_matches: int = 0
    you_exact: int = 0
    model_exact: int = 0

    def add(self, r: Row) -> None:
        self.matches += 1
        self.you += points(r.you, r.actual)
        self.model += points(r.model, r.actual)
        self.you_exact += r.you == r.actual
        self.model_exact += r.model == r.actual
        if r.trial:
            self.trial_matches += 1
            self.trial += points(r.trial, r.actual)
            self.trial_model += points(r.model, r.actual)


def tally(rows: list[Row]) -> Tally:
    t = Tally()
    for r in rows:
        if r.you is not None:  # compared only where Adrián logged his pick
            t.add(r)
    return t


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _line(label: str, t: Tally) -> str:
    diff = t.you - t.model
    return (f"{label}: you {t.you} · model {t.model} ({'+' if diff > 0 else ''}{diff} for you) · "
            f"{t.matches} matches · exact {t.you_exact} vs {t.model_exact}")


def report(rows: list[Row], unmatched: int, week: date | None = None) -> str:
    """Text summary: the given week (Monday), the season per competition and the trial model."""
    logged = [r for r in rows if r.you is not None]
    if not logged:
        return "📒 Prediction log: no logged picks of finished matches yet."
    lines = ["📒 You vs the model"]
    if week:
        wk = [r for r in logged if _monday(r.start.date()) == week]
        lines.append(_line(f"Week {week:%d %b}", tally(wk)) if wk else f"Week {week:%d %b}: no logged matches")
    for comp in ("LaLiga", "Champions", "Copa"):
        t = tally([r for r in logged if r.competition == comp])
        if t.matches:
            lines.append(_line(comp, t))
    total = tally(logged)
    lines.append(_line("Total", total))
    if total.matches:
        lines.append(f"Per match: you {total.you / total.matches:.2f} · model {total.model / total.matches:.2f}")
    if total.trial_matches:
        lines.append(f"Other model (on trial until 22 Dec: 1X2 odds + o/u 2.5; since: the previous Dixon-Coles blend): {total.trial} vs model {total.trial_model} "
                     f"on {total.trial_matches} matches")
    missing = sum(r.you is None for r in rows)
    if missing:
        lines.append(f"Finished matches without your pick: {missing}")
    if unmatched:
        lines.append(f"Your rows not matched (name/date, or not played yet): {unmatched}")
    return "\n".join(lines)
