"""World economy data for the Global economy presentation -> docs/data/global.json

Free sources, no API keys, same approach as tradingview.py and history.py:
  * TradingView chart feed (needs websocket-client): policy rate, inflation, growth, unemployment
    and debt of the main economies with the month of each reading, and the history behind the charts.
    The quick quote service is not used for these: it sometimes answers with last month's reading.
  * TradingView quotes: stock indices, commodities, bond yields, the dollar index and volatility.
  * World Bank: yearly growth of the world, high-income and developing economies.
  * IMF World Economic Outlook: growth projections. The IMF refuses automatic downloads, so the table
    below is typed in from the report and must be updated when a new edition comes out.
Anything a source does not return is kept from the previous run for up to a week, otherwise left out.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from history import get_json  # noqa: E402
from tradingview import COLS, LABELS, scan  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
OUT = DATA / "global.json"
GLOBAL_SCAN = "https://scanner.tradingview.com/global/scan"
KEEP_DAYS = 7

# TradingView country code, name, group
ECONOMIES = [
    ("US", "United States", "Advanced"), ("EU", "Euro area", "Advanced"), ("GB", "United Kingdom", "Advanced"),
    ("JP", "Japan", "Advanced"), ("CA", "Canada", "Advanced"), ("KR", "South Korea", "Advanced"),
    ("CN", "China", "Emerging"), ("IN", "India", "Emerging"), ("BR", "Brazil", "Emerging"),
    ("TR", "Turkey", "Emerging"), ("ZA", "South Africa", "Emerging"), ("SA", "Saudi Arabia", "Emerging"),
    ("AE", "UAE", "Emerging"), ("EG", "Egypt", "Emerging"),
]
MEASURES = {"rate": "INTR", "inflation": "IRYY", "growth": "GDPYY", "unemployment": "UR", "debt": "GDG"}

# key, name, group, unit, TradingView symbols in order of preference
MARKETS = [
    ("spx", "S&P 500 (US)", "Stocks", "pts", ["SP:SPX", "TVC:SPX"]),
    ("ndx", "Nasdaq 100 (US)", "Stocks", "pts", ["NASDAQ:NDX", "TVC:NDX"]),
    ("sx5e", "Euro Stoxx 50", "Stocks", "pts", ["TVC:SX5E", "STOXX:SX5E"]),
    ("ukx", "FTSE 100 (UK)", "Stocks", "pts", ["TVC:UKX", "FTSE:UKX"]),
    ("nky", "Nikkei 225 (Japan)", "Stocks", "pts", ["TVC:NI225", "INDEX:NKY"]),
    ("hsi", "Hang Seng (Hong Kong)", "Stocks", "pts", ["TVC:HSI", "HSI:HSI"]),
    ("shcomp", "Shanghai Composite", "Stocks", "pts", ["SSE:000001", "TVC:SHCOMP"]),
    ("tasi", "Tadawul (Saudi)", "Stocks", "pts", ["TADAWUL:TASI"]),
    ("egx30", "EGX 30 (Egypt)", "Stocks", "pts", ["EGX:EGX30"]),
    ("brent", "Brent crude", "Commodities", "$/bbl", ["TVC:UKOIL", "ICEEUR:BRN1!"]),
    ("wti", "WTI crude", "Commodities", "$/bbl", ["TVC:USOIL", "NYMEX:CL1!"]),
    ("gas", "Natural gas (US)", "Commodities", "$/MMBtu", ["NYMEX:NG1!", "TVC:NATGAS"]),
    ("gold", "Gold", "Commodities", "$/oz", ["TVC:GOLD", "COMEX:GC1!"]),
    ("silver", "Silver", "Commodities", "$/oz", ["TVC:SILVER", "COMEX:SI1!"]),
    ("copper", "Copper", "Commodities", "$/lb", ["COMEX:HG1!"]),
    ("wheat", "Wheat (Chicago)", "Commodities", "c/bu", ["CBOT:ZW1!"]),
    ("us2y", "US 2-year", "Bonds", "%", ["TVC:US02Y"]),
    ("us10y", "US 10-year", "Bonds", "%", ["TVC:US10Y"]),
    ("de10y", "Germany 10-year", "Bonds", "%", ["TVC:DE10Y"]),
    ("gb10y", "UK 10-year", "Bonds", "%", ["TVC:GB10Y"]),
    ("jp10y", "Japan 10-year", "Bonds", "%", ["TVC:JP10Y"]),
    ("dxy", "US dollar index", "Risk", "pts", ["TVC:DXY"]),
    ("vix", "VIX volatility", "Risk", "pts", ["TVC:VIX", "CBOE:VIX"]),
]

# Monthly history used by the charts
HISTORY_ECONOMIES = [f"ECONOMICS:{c}{m}" for m in ("INTR", "IRYY") for c in ("US", "EU", "GB", "JP", "CN")]
HISTORY_MARKETS = ["spx", "sx5e", "nky", "brent", "gold", "us2y", "us10y", "de10y", "dxy"]
HISTORY_MONTHS = 60

CURRENCIES = [("EUR", "Euro"), ("GBP", "British pound"), ("JPY", "Japanese yen"), ("CHF", "Swiss franc"),
              ("CNY", "Chinese yuan"), ("INR", "Indian rupee"), ("BRL", "Brazilian real"), ("TRY", "Turkish lira"),
              ("SAR", "Saudi riyal"), ("AED", "UAE dirham"), ("EGP", "Egyptian pound")]

# World Bank code to ask for, code in the answer, name
WB_GROUPS = [("WLD", "1W", "World"), ("HIC", "XD", "High-income economies"), ("LMY", "XO", "Developing economies")]
# Real GDP growth and world inflation, %, from Table 1.1 of the report. Not shown after "use_until",
# when the next edition is out.
IMF_WEO = {
    "edition": "October 2026", "use_until": "2027-04-30", "years": [2025, 2026, 2027],
    "url": "https://www.imf.org/en/Publications/WEO",
    "growth": [
        ("World", [3.5, 3.1, 3.4]), ("Advanced economies", [2.0, 2.1, 1.8]), ("United States", [2.3, 2.3, 2.3]),
        ("Euro area", [1.2, 1.1, 1.2]), ("Japan", [1.2, 0.7, 0.7]), ("United Kingdom", [1.2, 1.3, 1.2]),
        ("Emerging and developing", [4.5, 3.7, 4.4]), ("China", [5.0, 4.5, 4.0]), ("India (fiscal year)", [7.8, 7.0, 7.0]),
        ("Middle East and Central Asia", [3.7, -0.3, 6.3]), ("Saudi Arabia", [4.6, -3.3, 7.9]),
    ],
    "world_inflation": [4.1, 4.7, 4.1],
}


def connect():
    import websocket
    from tv_history import WS, frame
    ws = websocket.create_connection(WS, header=["Origin: https://www.tradingview.com"], timeout=20)
    ws.send(frame("set_auth_token", ["unauthorized_user_token"]))
    return ws


def monthly_bars(wanted, months):
    """{key: [[time, value], ...]} for (key, symbol) pairs, reconnecting after an error."""
    from tv_history import history
    out, ws = {}, connect()
    for key, sym in wanted:
        try:
            bars = history(ws, sym, months + 12)
        except Exception as e:
            print(f"  ! global history {sym}: {e}")
            ws.close()
            ws = connect()
            continue
        if bars:
            out[key] = bars[-months:]
        else:
            print(f"  ! global history {sym}: empty")
    ws.close()
    return out


def economies(bars):
    rows = []
    for code, name, group in ECONOMIES:
        row = {"code": code, "name": name, "group": group}
        for key, suffix in MEASURES.items():
            b = bars.get(f"ECONOMICS:{code}{suffix}")
            if b:
                row[key] = {"value": b[-1][1], "previous": b[-2][1] if len(b) > 1 else None,
                            "date": datetime.fromtimestamp(b[-1][0], timezone.utc).date().isoformat()}
        if len(row) > 3:
            rows.append(row)
    return rows


def markets():
    got = scan([s for *_, syms in MARKETS for s in syms], COLS, GLOBAL_SCAN)
    rows = []
    for key, name, group, unit, syms in MARKETS:
        sym = next((s for s in syms if got.get(s, {}).get("close") is not None), None)
        if not sym:
            print(f"  ! global: no quote for {name}")
            continue
        d = got[sym]
        rows.append({"key": key, "name": name, "group": group, "unit": unit, "symbol": sym, "price": d["close"],
                     "changes": dict(zip(LABELS, [d.get(c) for c in COLS[1:]]))})
    return rows


def currencies():
    """Units per US dollar. Changes are turned round, so plus means the currency gained on the dollar."""
    got = scan([f"FX_IDC:USD{c}" for c, _ in CURRENCIES], COLS)
    rows = []
    for code, name in CURRENCIES:
        d = got.get(f"FX_IDC:USD{code}")
        if d and d.get("close"):
            rows.append({"code": code, "name": name, "per_usd": d["close"],
                         "changes": {lab: None if d.get(c) is None else (1 / (1 + d[c] / 100) - 1) * 100
                                     for lab, c in zip(LABELS, COLS[1:])}})
    return rows


def world_growth():
    codes = ";".join(c for c, *_ in WB_GROUPS)
    year = datetime.now(timezone.utc).year
    d = get_json(f"https://api.worldbank.org/v2/country/{codes}/indicator/NY.GDP.MKTP.KD.ZG"
                 f"?format=json&per_page=200&date={year - 12}:{year}")
    names = {i: n for _, i, n in WB_GROUPS}
    series = {}
    for r in d[1] or []:
        if r.get("value") is not None and r["country"]["id"] in names:
            series.setdefault(names[r["country"]["id"]], {})[r["date"]] = round(r["value"], 2)
    return {name: dict(sorted(series[name].items())) for *_, name in WB_GROUPS if name in series}


def imf_outlook():
    return IMF_WEO if datetime.now(timezone.utc).date().isoformat() <= IMF_WEO["use_until"] else None


def build():
    now = datetime.now(timezone.utc)
    try:
        old = json.loads(OUT.read_text("utf-8"))
    except Exception:
        old = {}
    out = {"updated": now.isoformat(), "source": "TradingView, World Bank, IMF", "fetched": {}}
    try:
        bars = monthly_bars([(s, s) for s in (f"ECONOMICS:{c}{m}" for c, *_ in ECONOMIES for m in MEASURES.values())], HISTORY_MONTHS)
    except Exception as e:
        print(f"  ! global economies: {e}")
        bars = {}

    def chart_history():
        wanted = [(r["key"], r["symbol"]) for r in out.get("markets", []) if r["key"] in HISTORY_MARKETS]
        return {**{s: bars[s] for s in HISTORY_ECONOMIES if s in bars}, **monthly_bars(wanted, HISTORY_MONTHS)}

    jobs = [("economies", lambda: economies(bars), KEEP_DAYS), ("markets", markets, KEEP_DAYS),
            ("currencies", currencies, KEEP_DAYS), ("history", chart_history, KEEP_DAYS),
            # yearly figures do not go stale in a week
            ("world_growth", world_growth, 120), ("imf_outlook", imf_outlook, 0)]
    for key, job, keep in jobs:
        try:
            got = job()
        except Exception as e:
            print(f"  ! global {key}: {e}")
            got = None
        if got:
            out[key], out["fetched"][key] = got, now.isoformat()
            continue
        stamp = old.get("fetched", {}).get(key)
        if old.get(key) and stamp and now - datetime.fromisoformat(stamp) < timedelta(days=keep):
            out[key], out["fetched"][key] = old[key], stamp
    if not out.get("economies") and not out.get("markets"):
        print("global: nothing collected, keeping the previous file")
        return
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("global: " + ", ".join(f"{k} {len(out[k])}" for k, *_ in jobs if k in out))


if __name__ == "__main__":
    build()
