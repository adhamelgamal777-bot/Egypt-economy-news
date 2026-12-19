"""Yearly history for Egypt's key indicators -> docs/data/history.json

Free official sources, no API keys:
  * IMF World Economic Outlook (DataMapper API): GDP, real GDP growth, inflation,
    unemployment, government debt, current account. It also carries the IMF's own
    projections for the coming years, kept separately as "imf_projection".
  * World Bank: total reserves.
  * CBE overnight deposit rate: year-end values of the Central Bank of Egypt's
    decisions (fixed table below, extended each year by the live TradingView reading).
The latest live reading from TradingView (econ.json) is added as the "latest" point.
"""
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9"}
# World Bank fallback when the IMF refuses the request
WB_FALLBACK = {"NGDPD": ("NY.GDP.MKTP.CD", 1e-9), "NGDP_RPCH": ("NY.GDP.MKTP.KD.ZG", 1), "PCPIPCH": ("FP.CPI.TOTL.ZG", 1),
               "LUR": ("SL.UEM.TOTL.ZS", 1), "GGXWDG_NGDP": ("GC.DOD.TOTL.GD.ZS", 1), "BCA_NGDPD": ("BN.CAB.XOKA.GD.ZS", 1)}
DATA = Path(__file__).resolve().parent.parent / "docs" / "data"

# Year-end CBE overnight deposit rate (%), from the CBE's MPC decisions.
CBE_RATE_YEAR_END = {2015: 9.25, 2016: 14.75, 2017: 18.75, 2018: 16.75, 2019: 12.25, 2020: 8.25,
                     2021: 8.25, 2022: 16.25, 2023: 19.25, 2024: 27.25, 2025: 20.0}

# key, label, unit, source spec, TradingView symbol for the live "latest" point, short note
INDICATORS = [
    ("gdp", "GDP", "usd", ("imf", "NGDPD", 1e9), "ECONOMICS:EGGDP", "Current US dollars, yearly"),
    ("gdp_growth", "Real GDP growth", "%", ("imf", "NGDP_RPCH", 1), "ECONOMICS:EGGDPYY", "Yearly % change; latest is the newest quarter"),
    ("interest", "Interest rate", "%", ("cbe", None, 1), "ECONOMICS:EGINTR", "CBE overnight deposit rate, year-end; latest is today"),
    ("inflation", "Inflation rate", "%", ("imf", "PCPIPCH", 1), "ECONOMICS:EGIRYY", "Yearly average; latest is the newest monthly reading"),
    ("unemployment", "Unemployment rate", "%", ("imf", "LUR", 1), "ECONOMICS:EGUR", "Yearly; latest is the newest quarter"),
    ("reserves", "Total reserves", "usd", ("wb", "FI.RES.TOTL.CD", 1), None, "Incl. gold, year-end (World Bank)"),
    ("debt", "Government debt to GDP", "%", ("imf", "GGXWDG_NGDP", 1), "ECONOMICS:EGGDG", "Yearly"),
    ("current_account", "Current account (% of GDP)", "%", ("imf", "BCA_NGDPD", 1), None, "Yearly"),
]


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def imf(code):
    d = get_json(f"https://www.imf.org/external/datamapper/api/v1/{code}/EGY")
    vals = d.get("values", {}).get(code, {}).get("EGY", {})
    return {int(y): float(v) for y, v in vals.items() if v is not None}


def worldbank(code):
    d = get_json(f"https://api.worldbank.org/v2/country/EGY/indicator/{code}?format=json&per_page=80")
    rows = d[1] if isinstance(d, list) and len(d) > 1 and d[1] else []
    return {int(r["date"]): float(r["value"]) for r in rows if r.get("value") is not None}


def build():
    now = datetime.now(timezone.utc)
    this_year = now.year
    old = {}
    try:
        old = {i["key"]: i for i in json.loads((DATA / "history.json").read_text("utf-8"))["indicators"]}
    except Exception:
        pass
    try:
        econ = {r["symbol"]: r for r in json.loads((DATA / "econ.json").read_text("utf-8"))["rows"]}
    except Exception:
        econ = {}

    out = []
    for key, label, unit, (src, code, mult), tv, note in INDICATORS:
        try:
            if src == "imf":
                try:
                    series = imf(code)
                except Exception as e:
                    print(f"  ! IMF {code}: {e}; using World Bank")
                    wb_code, f = WB_FALLBACK[code]
                    series = {y: v * f for y, v in worldbank(wb_code).items()}
                    src = "wb"
            elif src == "wb":
                series = worldbank(code)
            else:
                series = dict(CBE_RATE_YEAR_END)
            source = {"imf": "IMF World Economic Outlook", "wb": "World Bank", "cbe": "Central Bank of Egypt"}[src]
        except Exception as e:
            print(f"  ! history {key}: {e}")
            if key in old:  # keep last good copy
                out.append(old[key])
            continue
        # IMF marks the current and later years as projections.
        actual = [{"year": y, "value": v * mult} for y, v in sorted(series.items()) if y < this_year and y >= 2000]
        proj = [{"year": y, "value": v * mult} for y, v in sorted(series.items()) if src == "imf" and this_year <= y <= this_year + 3]
        item = {"key": key, "label": label, "unit": unit, "source": source, "note": note,
                "history": actual, "imf_projection": proj}
        if actual and actual[-1]["year"] < this_year - 6:
            actual = []  # too out of date to chart
        item["history"] = actual
        r = econ.get(tv) if tv else None
        if key == "gdp" and r and actual and abs(r.get("value", 0) - actual[-1]["value"]) < 1e-6 * max(1, abs(actual[-1]["value"])):
            r = None  # the "latest" reading is just last year's figure again
        if r and r.get("value") is not None:
            item["latest"] = {"value": r["value"], "previous": r.get("previous"), "date": now.date().isoformat(),
                              "source": "TradingView"}
        out.append(item)
        print(f"history {key}: {len(actual)} years, {len(proj)} projections")
    if out:
        (DATA / "history.json").write_text(json.dumps({"updated": now.isoformat(), "indicators": out},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    build()
