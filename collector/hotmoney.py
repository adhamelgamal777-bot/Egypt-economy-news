"""Hot money tracker -> docs/data/hotmoney.json

TradingView has no series for Egypt's hot money (foreign holdings of local-currency
treasury bills and bonds), so this reads the figures that reliable outlets on the
dashboard report: every stored Egypt story from the last 60 days that talks about
hot money / foreign buying or selling of Egyptian debt, with the amount and direction.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
DAYS = 60

TOPIC = re.compile(r"الأموال الساخنة|الاموال الساخنة|أدوات الدين|ادوات الدين|أذون الخزانة|أذون خزانة|سندات الخزانة|"
                   r"استثمارات الأجانب في|محافظ الأجانب|hot money|portfolio (?:inflows?|outflows?|investment)|"
                   r"foreign (?:holdings|investors?|inflows?|outflows?)|treasury bills|t-bills|carry trade", re.I)
FOREIGN = re.compile(r"الأجانب|الأجنبي|الساخنة|أجنبية|foreign|hot money|portfolio|carry", re.I)
IN_TERMS = re.compile(r"يشترون|اشترى|اشتروا|شراء|مشتريات|تدفق|دخول|عودة|تعزز|ارتفاع|زيادة|صافي شراء|"
                      r"inflow|bought|buy|buying|purchases|return|rise|increase|surge", re.I)
OUT_TERMS = re.compile(r"يبيعون|باع|باعوا|بيع|مبيعات|خروج|تخارج|نزوح|تراجع|انخفاض|سحب|صافي بيع|"
                       r"outflow|sold|sell|selling|exit|exodus|decline|drop|fall|pull", re.I)
AMOUNT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(مليارات|مليار|ملايين|مليون|billion|million|bn|mn|m)\b\s*(دولار|\$|usd|dollars?)?", re.I)
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def amount_usd(text):
    for m in AMOUNT.finditer(text.translate(AR_DIGITS)):
        cur = (m.group(3) or "").lower()
        near = text.translate(AR_DIGITS)[m.end():m.end() + 12].lower()
        if not cur and "دولار" not in near and "$" not in text[max(0, m.start() - 3):m.start()]:
            continue  # only US-dollar amounts
        n = float(m.group(1).replace(",", "."))
        unit = m.group(2).lower()
        return n * (1e9 if unit in ("مليار", "مليارات", "billion", "bn") else 1e6)
    return None


def main():
    now = datetime.now(timezone.utc)
    files = [p for p in sorted((DATA / "archive").glob("20*.json"))] + [DATA / "news.json", DATA / "rumors.json"]
    seen, items = set(), []
    for f in files:
        try:
            stories = json.loads(f.read_text("utf-8")).get("stories", [])
        except Exception:
            continue
        for s in stories:
            title = s.get("title", "")
            text = title + " " + (s.get("summary") or "")
            if not TOPIC.search(text) or not FOREIGN.search(text):
                continue
            key = s.get("link") or title
            if key in seen or title in seen:
                continue
            try:
                pub = datetime.fromisoformat(s["published"])
            except Exception:
                continue
            if (now - pub).days > DAYS:
                continue
            seen.update([key, title])
            ins, outs = bool(IN_TERMS.search(title)), bool(OUT_TERMS.search(title))
            direction = "inflow" if ins and not outs else "outflow" if outs and not ins else "mixed"
            items.append({"title": title, "link": s.get("link"), "source": s.get("source"), "lang": s.get("lang"),
                          "published": s["published"], "direction": direction, "amount_usd": amount_usd(title),
                          "rumor": bool(s.get("rumor"))})
    items.sort(key=lambda x: x["published"], reverse=True)
    latest = next((i for i in items if i["amount_usd"] and i["direction"] != "mixed" and not i["rumor"]), None)
    ins = sum(1 for i in items if i["direction"] == "inflow")
    outs = sum(1 for i in items if i["direction"] == "outflow")
    (DATA / "hotmoney.json").write_text(json.dumps({
        "updated": now.isoformat(), "window_days": DAYS, "latest": latest,
        "inflow_reports": ins, "outflow_reports": outs, "items": items[:25]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"hot money: {len(items)} reports, {ins} inflow, {outs} outflow, latest {latest and latest['title'][:70]}")


if __name__ == "__main__":
    main()
