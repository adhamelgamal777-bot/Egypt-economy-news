"""Hot money in Egypt -> docs/data/hotmoney.json

TradingView has no hot money series for Egypt, so this follows what reliable outlets report:
  * total foreign holdings of Egyptian debt (the stock of hot money, e.g. "$40 bln"), and
  * flows: money coming in or leaving over a week or a few days (e.g. "outflows of $1.67 bn").
Sources: the stories already on the dashboard plus targeted Bing News searches, from the
whitelisted outlets only. Every figure found is kept in docs/data/hotmoney_log.json,
so the history grows with each run.
"""
import json
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect  # noqa: E402
import config  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
KEEP_DAYS = 400
SEARCHES = [
    ("استثمارات الأجانب في أدوات الدين المحلية مليار دولار", "ar-XA"),
    ("الأموال الساخنة في مصر مليار دولار", "ar-XA"),
    ("تخارجات الأموال الساخنة من مصر", "ar-XA"),
    ("تدفقات الأموال الساخنة مصر", "ar-XA"),
    ("حيازات الأجانب أذون الخزانة المصرية", "ar-XA"),
    ("الأجانب يشترون أدوات دين حكومية", "ar-XA"),
    ("Egypt hot money billion", "en-US"),
    ("Egypt foreign holdings treasury bills billion", "en-US"),
    ("Egypt portfolio outflows billion", "en-US"),
]
HOT = re.compile(r"الأموال الساخنة|الاموال الساخنة|أدوات الدين|ادوات الدين|أدوات دين|أذون الخزانة|أذون خزانة|سندات الخزانة|"
                 r"محافظ الأجانب|استثمارات الأجانب|حيازات الأجانب|hot money|portfolio|foreign (?:debt )?holdings|"
                 r"debt holdings|treasury bills|t-bills|local debt|carry trade", re.I)
EGYPT = re.compile(r"مصر|المصري|المصرية|egypt", re.I)
ELSEWHERE = re.compile(r"آسيا|الآسيوية|asia|turkey|تركيا|nigeria|نيجيريا|pakistan|باكستان", re.I)
TOTAL = re.compile(r"حيازات|رصيد|إجمالي|اجمالي|محفظة|holdings|stock of|total", re.I)
INFLOW = re.compile(r"يشترون|اشترى|اشتروا|مشتريات|تدفقات|تدفق|دخول|عودة|عادت|تعزز|صافي شراء|inflows?|bought|buy|buying|purchases|return", re.I)
OUTFLOW = re.compile(r"يبيعون|باعوا|مبيعات|خروج|تخارجات|تخارج|نزوح|هروب|سحب|صافي بيع|outflows?|sold|sell|selling|exit|exodus|flee", re.I)
AMOUNT = re.compile(r"(?:\$\s*)?(\d+(?:[.,]\d+)?)\s*(مليارات|مليارا|ملياري|مليار|ملايين|مليون|billion|bln|bn|million|mln|mn)(?![a-z])", re.I)
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
DUAL = re.compile(r"(مليارا|ملياري)\s*دولار")


def usd_amount(title):
    t = title.translate(AR_DIGITS)
    m = AMOUNT.search(t)
    if m:
        after = t[m.end():m.end() + 10].lower()
        before = t[max(0, m.start() - 2):m.start()]
        if not ("دولار" in after or "$" in before or "$" in m.group(0) or "dollar" in after or "usd" in after):
            return None
        n = float(m.group(1).replace(",", "."))
        return n * (1e9 if m.group(2).lower().startswith(("مليار", "billion", "bln", "bn")) else 1e6)
    if DUAL.search(t):  # "ملياري دولار" = two billion dollars
        return 2e9
    return None


def classify(s):
    title = s.get("title", "")
    if not HOT.search(title) or ELSEWHERE.search(title):
        return None
    if not (EGYPT.search(title) or s.get("domain") in config.EGYPT_DOMAINS or s.get("lang") == "ar"):
        return None
    amt = usd_amount(title)
    ins, outs = bool(INFLOW.search(title)), bool(OUTFLOW.search(title))
    if amt and amt >= 5e9 and TOTAL.search(title) and not (ins or outs):
        kind = "total"
    elif amt and ins != outs:
        kind = "inflow" if ins else "outflow"
    elif ins != outs:
        kind = ("inflow" if ins else "outflow") + "_noamount"
    else:
        kind = "comment"
    return {"title": title, "link": s.get("link") or s.get("url"), "source": s.get("source"), "lang": s.get("lang"),
            "published": s["published"], "kind": kind, "amount_usd": amt}


def main():
    now = datetime.now(timezone.utc)
    found = []
    for f in sorted((DATA / "archive").glob("20*.json")) + [DATA / "news.json"]:
        try:
            found += json.loads(f.read_text("utf-8")).get("stories", [])
        except Exception:
            pass
    for q, mkt in SEARCHES:
        raw = collect.fetch(f"https://www.bing.com/news/search?q={urllib.parse.quote(q)}&format=rss&mkt={mkt}&count=50")
        found += collect.parse_bing(raw or b"", "ar")
    log_path = DATA / "hotmoney_log.json"
    try:
        log = {e["link"]: e for e in json.loads(log_path.read_text("utf-8"))}
    except Exception:
        log = {}
    for s in found:
        try:
            pub = datetime.fromisoformat(s["published"])
        except Exception:
            continue
        if now - pub > timedelta(days=KEEP_DAYS) or pub > now + timedelta(days=1):
            continue
        c = classify(s)
        if c and c["link"] and c["link"] not in log:
            log[c["link"]] = c
    items = sorted(log.values(), key=lambda e: e["published"], reverse=True)
    items = [e for e in items if now - datetime.fromisoformat(e["published"]) <= timedelta(days=KEEP_DAYS)]
    seen, uniq = set(), []
    for e in items:  # one entry per report (the same story syndicated)
        k = re.sub(r"\W+", "", e["title"])[:60]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(e)
    log_path.write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")

    totals = [e for e in uniq if e["kind"] == "total"]
    flows = [e for e in uniq if e["kind"] in ("inflow", "outflow")]
    d90 = now - timedelta(days=90)
    recent = [e for e in flows if datetime.fromisoformat(e["published"]) >= d90]
    net = sum(e["amount_usd"] * (1 if e["kind"] == "inflow" else -1) for e in recent)
    (DATA / "hotmoney.json").write_text(json.dumps({
        "updated": now.isoformat(),
        "total": totals[0] if totals else None,
        "totals": totals[:12],
        "latest_flow": flows[0] if flows else None,
        "flows": flows[:30],
        "net_90d": net, "flows_90d": len(recent),
        "reports": uniq[:30]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"hot money: {len(uniq)} reports, {len(totals)} totals, {len(flows)} flows, net 90d {net / 1e9:+.2f} bn")


if __name__ == "__main__":
    main()
