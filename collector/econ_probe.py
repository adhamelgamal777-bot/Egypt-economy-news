"""Temporary probe: which TradingView economics endpoints answer for Egypt (removed after testing)."""
import json, urllib.request
UA = "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
syms = ["ECONOMICS:EGINTR", "ECONOMICS:EGIRYY", "ECONOMICS:EGGDPYY", "ECONOMICS:EGUR", "ECONOMICS:EGFER", "ECONOMICS:EGCA"]
for market in ["economics", "economics2", "global"]:
    body = json.dumps({"symbols": {"tickers": syms}, "columns": ["close", "change", "description", "update_time"]}).encode()
    req = urllib.request.Request(f"https://scanner.tradingview.com/{market}/scan", data=body,
                                 headers={"User-Agent": UA, "Content-Type": "application/json",
                                          "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(market, r.read()[:1500])
    except Exception as e:
        print(market, "ERR", e)
