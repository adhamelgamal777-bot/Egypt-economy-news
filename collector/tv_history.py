"""Monthly history of the economic indicators from TradingView -> docs/data/econ_history.json

Uses TradingView's public chart data feed (the same one its free embedded charts use),
then builds a year-over-year table -> docs/data/yoy.json:
  latest reading | reading from the same time a year earlier | change.
"""
import json
import random
import re
import string
import sys
from datetime import datetime, timezone
from pathlib import Path

import websocket  # pip install websocket-client

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tradingview import INDICATORS  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
WS = "wss://data.tradingview.com/socket.io/websocket"


def frame(func, args):
    m = json.dumps({"m": func, "p": args}, separators=(",", ":"))
    return f"~m~{len(m)}~m~{m}"


def split(raw):
    return [p for p in re.split(r"~m~\d+~m~", raw) if p]


def history(ws, symbol, n=120):
    cs = "cs_" + "".join(random.choices(string.ascii_lowercase, k=12))
    ws.send(frame("chart_create_session", [cs, ""]))
    ws.send(frame("resolve_symbol", [cs, "sym1", "=" + json.dumps({"symbol": symbol, "adjustment": "splits"})]))
    ws.send(frame("create_series", [cs, "s1", "s1", "sym1", "1M", n, ""]))
    bars = []
    for _ in range(60):
        raw = ws.recv()
        for part in split(raw):
            if part.startswith("~h~"):
                ws.send(f"~m~{len(part)}~m~{part}")
                continue
            try:
                msg = json.loads(part)
            except ValueError:
                continue
            m = msg.get("m")
            if m == "timescale_update":
                s = msg["p"][1].get("s1", {}).get("s", [])
                bars = [(b["v"][0], b["v"][4]) for b in s]
            elif m in ("series_completed",):
                ws.send(frame("chart_delete_session", [cs]))
                return bars
            elif m in ("symbol_error", "series_error", "critical_error", "protocol_error"):
                ws.send(frame("chart_delete_session", [cs]))
                return bars
    return bars


def main():
    ws = websocket.create_connection(WS, header=["Origin: https://www.tradingview.com"], timeout=20)
    ws.send(frame("set_auth_token", ["unauthorized_user_token"]))
    out = {}
    for sym, label, unit, group in INDICATORS:
        try:
            bars = history(ws, sym)
        except Exception as e:
            print(f"  ! tv history {sym}: {e}")
            try:
                ws.close()
            except Exception:
                pass
            ws = websocket.create_connection(WS, header=["Origin: https://www.tradingview.com"], timeout=20)
            ws.send(frame("set_auth_token", ["unauthorized_user_token"]))
            continue
        if bars:
            out[sym] = bars
        print(f"tv history {sym}: {len(bars)} months")
    ws.close()
    if not out:
        return
    now = datetime.now(timezone.utc)
    (DATA / "econ_history.json").write_text(json.dumps({"updated": now.isoformat(), "series": out}), encoding="utf-8")

    now = datetime.now(timezone.utc)
    rows = []
    for sym, label, unit, group in INDICATORS:
        bars = out.get(sym)
        if not bars:
            continue
        t_last, v_last = bars[-1]
        target = t_last - 365 * 86400
        older = [b for b in bars if b[0] <= target + 20 * 86400]
        if not older:
            continue
        t_prev, v_prev = older[-1]
        if not 300 * 86400 <= t_last - t_prev <= 400 * 86400:  # no reading about a year earlier
            continue
        if now.timestamp() - t_last > 730 * 86400:  # series no longer updated
            continue
        rows.append({"symbol": sym, "label": label, "unit": unit, "group": group,
                     "value": v_last, "date": datetime.fromtimestamp(t_last, timezone.utc).date().isoformat(),
                     "year_ago": v_prev, "year_ago_date": datetime.fromtimestamp(t_prev, timezone.utc).date().isoformat(),
                     "change": v_last - v_prev,
                     "change_pct": (v_last / v_prev - 1) * 100 if v_prev else None})
    (DATA / "yoy.json").write_text(json.dumps({"updated": now.isoformat(), "source": "TradingView", "rows": rows,
                                               "latest_dates": {k: datetime.fromtimestamp(v[-1][0], timezone.utc).date().isoformat()
                                                                for k, v in out.items()}},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"yoy: {len(rows)} indicators")


if __name__ == "__main__":
    main()
