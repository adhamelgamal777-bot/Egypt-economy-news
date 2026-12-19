"""Exchange rates against the Egyptian pound, with changes over several periods.

Source: Yahoo Finance's public chart data (free, no key). Runs with every news update.
Writes docs/data/fx.json.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

PAIRS = [
    ("USD", "US dollar"), ("EUR", "Euro"), ("JPY", "Japanese yen"), ("GBP", "British pound"),
    ("CHF", "Swiss franc"), ("CNY", "Chinese yuan"),
    ("SAR", "Saudi riyal"), ("AED", "UAE dirham"), ("KWD", "Kuwaiti dinar"),
]
PERIODS = [("today", 1), ("week", 7), ("month", 30), ("6 months", 182), ("year", 365), ("5 years", 1826)]
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5y&interval=1d"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def history(code):
    data = _get(URL.format(sym=f"{code}EGP=X"))["chart"]["result"][0]
    meta = data["meta"]
    closes = data["indicators"]["quote"][0]["close"]
    series = [(datetime.fromtimestamp(t, timezone.utc), c) for t, c in zip(data["timestamp"], closes) if c]
    return series, meta


def value_at(series, when):
    """Last close on or before `when`."""
    best = None
    for t, c in series:
        if t <= when:
            best = c
        else:
            break
    return best


def build(out_path: Path):
    now = datetime.now(timezone.utc)
    rows = []
    for code, name in PAIRS:
        try:
            series, meta = history(code)
        except Exception as e:  # one failed pair must not stop the update
            print(f"  ! fx {code}: {e}")
            continue
        if not series:
            continue
        price = meta.get("regularMarketPrice") or series[-1][1]
        last_t = datetime.fromtimestamp(meta.get("regularMarketTime", series[-1][0].timestamp()), timezone.utc)
        changes = {}
        for label, days in PERIODS:
            if label == "today":
                ref = meta.get("chartPreviousClose") if len(series) < 2 else series[-2][1]
                # if today's bar is already in the series, compare with the bar before it
                if series[-1][0].date() < last_t.date():
                    ref = series[-1][1]
            else:
                ref = value_at(series, last_t - timedelta(days=days))
            changes[label] = round((price / ref - 1) * 100, 2) if ref else None
        rows.append({"code": code, "name": name, "price": round(price, 4), "changes": changes,
                     "as_of": last_t.isoformat(), "spark": [round(c, 4) for _, c in series[-30:]]})
    if rows:
        out_path.write_text(json.dumps({"updated": now.isoformat(), "source": "Yahoo Finance", "rows": rows},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fx: {len(rows)} currencies")


if __name__ == "__main__":
    build(Path(__file__).resolve().parent.parent / "docs" / "data" / "fx.json")
