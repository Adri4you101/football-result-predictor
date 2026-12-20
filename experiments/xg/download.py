"""Downloads BSD's per-match xG of finished LaLiga matches (for experiments/xg/compare.py). Runs in GitHub Actions,
where the key is: the raw data stays in the private Actions cache (data/raw/bsd/xg/), never in the repo.
Usage: python experiments/xg/download.py [first_date]"""
import csv
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from frp.cli import bsd_client

FOLDER = Path("data/raw/bsd/xg")


def main() -> None:
    client = bsd_client()
    if client is None:
        sys.exit("BZZOIRO_API_KEY missing")
    start = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2023, 8, 1)
    today = datetime.now(timezone.utc).date()
    events, d = [], start
    while d < today:  # 60-day windows (pagination inside each)
        end = min(d + timedelta(days=60), today)
        events += client.events("LaLiga", d, end, status="finished")
        d = end + timedelta(days=1)
    events = list({e["id"]: e for e in events}.values())
    rows, failed = [], 0
    for e in sorted(events, key=lambda e: e["event_date"]):
        try:
            s = client.match_xg(e["id"], cache=FOLDER / "LaLiga")
        except Exception as err:
            failed += 1
            print(f"{e['id']}: {type(err).__name__}")
            continue
        rows.append({"date": e["event_date"][:10], "home": e["home_team"], "away": e["away_team"],
                     "xg_home": s["xg"][0], "xg_away": s["xg"][1], "estimated": s["estimated"],
                     "shots_home": s["shots"][0], "shots_away": s["shots"][1]})
    client.close()
    with open(FOLDER / "LaLiga.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["date"])
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    import re

    def shape(v):  # the format of the field, never its values (BSD's licence)
        if isinstance(v, dict):
            return f"dict{sorted(v)}"
        if isinstance(v, str):
            return "str:" + re.sub(r"[0-9]", "9", v)[:20]
        return type(v).__name__
    print("xG field formats:", Counter(shape(r["xg_home"]) for r in rows).most_common(5),
          "| estimated by BSD:", Counter(r["estimated"] for r in rows))
    with_xg = sum(r["xg_home"] is not None for r in rows)
    print(f"{len(events)} finished matches since {start}, {with_xg} with xG, {failed} failed")


if __name__ == "__main__":
    main()
