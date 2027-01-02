"""Build the Health dashboard's "trackers" file from data/log.json.

One row per date from the first weigh-in to the newest: weight, the 7-day
average weight, calories (food + drinks), protein, alcohol units, the daily
number that day, and how the day was logged. Run it at each Sunday review and
upload the output to the dashboard.

Usage: python3 scripts/dashboard_trackers.py data/log.json OUT.json
"""
import json
import sys
from datetime import date, datetime, timedelta, timezone


def main(log_path, out_path):
    log = json.load(open(log_path))
    kg = {w["date"]: w["kg"] for w in log["weighIns"]}
    days = {d["date"]: d for d in log["days"]}
    history = sorted(log["dailyKcalHistory"], key=lambda h: h["date"])

    def number_on(day):
        n = None
        for h in history:
            if h["date"] <= day:
                n = h["kcal"]
        return n

    dates = sorted(set(kg) | set(days))
    last_closed = max(days)
    first, last = date.fromisoformat(dates[0]), date.fromisoformat(dates[-1])
    rows = []
    d = first
    while d <= last:
        key = d.isoformat()
        week = [kg[k] for k in ((d - timedelta(days=i)).isoformat() for i in range(7)) if k in kg]
        day = days.get(key)
        if day is None:
            logged = "open" if key > last_closed else "not logged"
        elif "estimate (his request)" in json.dumps(day.get("items", [])):
            logged = "estimated"
        elif not day.get("complete", True):
            logged = "partial"
        else:
            logged = "logged"
        rows.append({
            "date": key,
            "kg": kg.get(key),
            "kg_avg7": round(sum(week) / len(week), 2) if len(week) >= 3 else None,
            "weighins_in_7": len(week),
            "kcal": day["kcal"] if day else None,
            "protein": day.get("protein") if day else None,
            "units": day.get("alcohol_units") if day else None,
            "number": number_on(key),
            "logged": logged,
        })
        d += timedelta(days=1)

    meta = [
        {"label": "Built from", "value": "data/log.json (Weight Tracker, Food Log and Alcohol Tracker, closed by Claude)"},
        {"label": "Built at", "value": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        {"label": "dashboard_trackers.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
    ]
    json.dump({"rows": rows, "meta": meta}, open(out_path, "w"), indent=1)
    print(f"{len(rows)} rows, {rows[0]['date']} to {rows[-1]['date']}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
