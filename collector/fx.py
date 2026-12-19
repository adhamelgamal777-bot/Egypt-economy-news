"""Exchange-rate heat map data from TradingView (price and % change over several periods).

Uses the same public market data TradingView shows on its Forex page. Runs with every update.
Writes docs/data/fx.json. SAR, AED and KWD have no direct EGP pair on TradingView, so they are
calculated as USD/EGP divided by USD/SAR (etc.), exactly like TradingView's own cross-rate charts.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DIRECT = [("USD", "US dollar"), ("EUR", "Euro"), ("JPY", "Japanese yen"), ("GBP", "British pound"),
          ("CHF", "Swiss franc"), ("CNY", "Chinese yuan")]
CROSS = [("SAR", "Saudi riyal"), ("AED", "UAE dirham"), ("KWD", "Kuwaiti dinar")]
COLS = ["close", "change", "Perf.W", "Perf.1M", "Perf.6M", "Perf.Y", "Perf.5Y"]
LABELS = ["today", "week", "month", "6 months", "year", "5 years"]
URL = "https://scanner.tradingview.com/forex/scan"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def scan(tickers):
    body = json.dumps({"symbols": {"tickers": tickers, "query": {"types": []}}, "columns": COLS}).encode()
    req = urllib.request.Request(URL, data=body, headers={"User-Agent": UA, "Content-Type": "application/json",
                                                          "Origin": "https://www.tradingview.com",
                                                          "Referer": "https://www.tradingview.com/"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read())
    return {row["s"]: dict(zip(COLS, row["d"])) for row in data.get("data", [])}


def build(out_path: Path):
    tickers = [f"FX_IDC:{c}EGP" for c, _ in DIRECT] + [f"FX_IDC:USD{c}" for c, _ in CROSS]
    try:
        got = scan(tickers)
    except Exception as e:
        print(f"  ! fx: {e}")
        return
    rows = []
    for code, name in DIRECT:
        d = got.get(f"FX_IDC:{code}EGP")
        if d and d.get("close"):
            rows.append({"code": code, "name": name, "price": d["close"],
                         "changes": dict(zip(LABELS, [d.get(c) for c in COLS[1:]])),
                         "symbol": f"FX_IDC:{code}EGP"})
    usd = got.get("FX_IDC:USDEGP")
    for code, name in CROSS:
        d = got.get(f"FX_IDC:USD{code}")
        if not (usd and d and d.get("close")):
            continue
        ch = {}
        for lab, col in zip(LABELS, COLS[1:]):
            a, b = usd.get(col), d.get(col)
            ch[lab] = None if a is None or b is None else round(((1 + a / 100) / (1 + b / 100) - 1) * 100, 2)
        rows.append({"code": code, "name": name, "price": usd["close"] / d["close"], "changes": ch,
                     "symbol": f"FX_IDC:USDEGP/FX_IDC:USD{code}"})
    if rows:
        out_path.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(), "source": "TradingView",
                                        "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fx: {len(rows)} currencies")


if __name__ == "__main__":
    build(Path(__file__).resolve().parent.parent / "docs" / "data" / "fx.json")
