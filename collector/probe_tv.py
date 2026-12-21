"""Temporary probe: hot money symbols and year-ago columns on TradingView's scanner."""
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from tradingview import scan
G = "https://scanner.tradingview.com/global/scan"
cands = ["EGFPI", "EGPFI", "EGPI", "EGFII", "EGHM", "EGPIL", "EGFPII", "EGPORT", "EGCFI", "EGNFPI", "EGFOI", "EGTBH",
         "EGFHG", "EGFHGB", "EGPIN", "EGCAP", "EGCFA", "EGFAO", "EGEXTD", "EGED", "EGGTB", "EGTB3M", "EG3MY", "EG10Y", "EGFTB", "EGGBY"]
try:
    got = scan([f"ECONOMICS:{c}" for c in cands], ["close", "description"], G)
    for k, v in got.items():
        print("HOT", k, v)
except Exception as e:
    print("HOT err", e)
for cols in (["close", "Perf.Y"], ["close", "Perf.1Y.MarketCap"], ["close", "change", "Perf.W", "Perf.1M", "Perf.3M", "Perf.6M", "Perf.YTD", "Perf.Y", "Perf.5Y"]):
    try:
        got = scan(["ECONOMICS:EGINTR", "ECONOMICS:EGIRYY", "ECONOMICS:EGFER"], cols, G)
        print("COLS", cols, got)
    except Exception as e:
        print("COLS err", cols, e)
try:
    got = scan(["TVC:EG10Y", "TVC:EG03MY", "TVC:EG01Y", "TVC:EG06MY"], ["close", "description"], G)
    print("BONDS", got)
except Exception as e:
    print("BONDS err", e)
