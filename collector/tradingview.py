"""Data from TradingView for the dashboard: the exchange-rate heat map and the economic indicators.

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


def scan(tickers, cols=COLS, url=URL):
    body = json.dumps({"symbols": {"tickers": tickers, "query": {"types": []}}, "columns": cols}).encode()
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA, "Content-Type": "application/json",
                                                          "Origin": "https://www.tradingview.com",
                                                          "Referer": "https://www.tradingview.com/"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read())
    return {row["s"]: dict(zip(cols, row["d"])) for row in data.get("data", [])}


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
    usd_rows = build_usd()
    if rows:
        out_path.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(), "source": "TradingView",
                                        "rows": rows, "usd_rows": usd_rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fx: {len(rows)} currencies, usd table {len(usd_rows)}")


# Other currencies against the US dollar (EUR to USD, EGP to USD, ...). "up" = that currency got stronger.
USD_VS = [("EUR", "Euro"), ("GBP", "British pound"), ("JPY", "Japanese yen"), ("CHF", "Swiss franc"),
          ("CNY", "Chinese yuan"), ("EGP", "Egyptian pound"), ("SAR", "Saudi riyal"), ("AED", "UAE dirham"),
          ("KWD", "Kuwaiti dinar"), ("QAR", "Qatari riyal"), ("TRY", "Turkish lira")]


# TradingView prices "EGPUSD" separately from "USDEGP", at the edge of the spread: it came out about 2% away from
# the main rate (lira and dinar too). Only these two are normally quoted against the dollar; the rest are turned round.
USD_DIRECT = {"EUR", "GBP"}


def build_usd():
    pair = {c: f"FX_IDC:{c}USD" if c in USD_DIRECT else f"FX_IDC:USD{c}" for c, _ in USD_VS}
    try:
        got = scan(list(pair.values()))
    except Exception as e:
        print(f"  ! usd: {e}")
        return []
    rows = []
    for code, name in USD_VS:
        d = got.get(pair[code])
        if not d or not d.get("close"):
            print(f"  ! usd: no data for {code}")
            continue
        price, ch, symbol = d["close"], {lab: d.get(col) for lab, col in zip(LABELS, COLS[1:])}, pair[code]
        if code not in USD_DIRECT:
            price, symbol = 1 / price, "1/" + symbol
            ch = {lab: None if v is None else round((1 / (1 + v / 100) - 1) * 100, 2) for lab, v in ch.items()}
        rows.append({"code": code, "name": name, "price": price, "changes": ch, "symbol": symbol})
    return rows


# Economic indicators: (TradingView symbol, label, unit, group). Symbols TradingView doesn't have are skipped.
INDICATORS = [
    ("ECONOMICS:EGINTR", "Interest rate (CBE overnight deposit)", "%", "Egypt"),
    ("ECONOMICS:EGIRYY", "Inflation rate (annual)", "%", "Egypt"),
    ("ECONOMICS:EGCIR", "Core inflation (annual)", "%", "Egypt"),
    ("ECONOMICS:EGIRMM", "Inflation rate (monthly)", "%", "Egypt"),
    ("ECONOMICS:EGGDPYY", "GDP growth (annual)", "%", "Egypt"),
    ("ECONOMICS:EGGDP", "GDP", "usd", "Egypt"),
    ("ECONOMICS:EGUR", "Unemployment rate", "%", "Egypt"),
    ("ECONOMICS:EGFER", "Foreign exchange reserves", "usd", "Egypt"),
    ("ECONOMICS:EGCA", "Current account", "usd", "Egypt"),
    ("ECONOMICS:EGBOT", "Balance of trade", "usd", "Egypt"),
    ("ECONOMICS:EGEXP", "Exports", "usd", "Egypt"),
    ("ECONOMICS:EGIMP", "Imports", "usd", "Egypt"),
    ("ECONOMICS:EGGDG", "Government debt to GDP", "%", "Egypt"),
    ("ECONOMICS:EGGBVL", "Government budget (% of GDP)", "%", "Egypt"),
    ("ECONOMICS:EGM2", "Money supply M2", "egp", "Egypt"),
    ("ECONOMICS:EGMPMI", "Manufacturing PMI", "pts", "Egypt"),
    ("ECONOMICS:EGRMTNC", "Remittances", "usd", "Egypt"),
    ("ECONOMICS:EGFDI", "Foreign direct investment", "usd", "Egypt"),
    ("ECONOMICS:EGTA", "Tourist arrivals", "num", "Egypt"),
    ("ECONOMICS:USINTR", "US Fed interest rate", "%", "US & Gulf"),
    ("ECONOMICS:USIRYY", "US inflation rate (annual)", "%", "US & Gulf"),
    ("ECONOMICS:USGDPYY", "US GDP growth (annual)", "%", "US & Gulf"),
    ("ECONOMICS:USUR", "US unemployment rate", "%", "US & Gulf"),
    ("ECONOMICS:SAINTR", "Saudi interest rate", "%", "US & Gulf"),
    ("ECONOMICS:SAIRYY", "Saudi inflation rate", "%", "US & Gulf"),
    ("ECONOMICS:SAGDPYY", "Saudi GDP growth", "%", "US & Gulf"),
    ("ECONOMICS:AEINTR", "UAE interest rate", "%", "US & Gulf"),
    ("ECONOMICS:AEIRYY", "UAE inflation rate", "%", "US & Gulf"),
]


def build_econ(out_path: Path):
    try:
        got = scan([s for s, *_ in INDICATORS], ["close", "change", "description"],
                   "https://scanner.tradingview.com/global/scan")
    except Exception as e:
        print(f"  ! econ: {e}")
        return
    rows = []
    for sym, label, unit, group in INDICATORS:
        d = got.get(sym)
        if not d or d.get("close") is None:
            continue
        ch = d.get("change")
        prev = d["close"] / (1 + ch / 100) if ch not in (None, -100) else None
        rows.append({"symbol": sym, "label": label, "unit": unit, "group": group, "value": d["close"],
                     "previous": prev, "change_pct": ch, "description": d.get("description")})
    if rows:
        out_path.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(), "source": "TradingView",
                                        "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"econ: {len(rows)} indicators")


if __name__ == "__main__":
    data = Path(__file__).resolve().parent.parent / "docs" / "data"
    build(data / "fx.json")
    build_econ(data / "econ.json")
