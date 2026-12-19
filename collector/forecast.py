"""Rule-based forecasts of Egypt's next indicator readings -> docs/data/forecast.json

Free, no AI service. For each indicator:
  1. Start from the latest official reading (TradingView, econ.json / fx.json).
  2. Add half of the last move (momentum).
  3. Read every stored Egypt story from the last WINDOW_DAYS days (news + rumors archive),
     keep those about the indicator, and count which direction each one points to.
     Each story counts by its importance score and fades with age (half weight after 10 days).
  4. The balance of those signals moves the forecast up or down by up to one typical step.
The IMF's own projection for the year is shown beside it for reference.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
WINDOW_DAYS = 30
HALF_LIFE_DAYS = 10

# key: label, target, unit, step, history key, subject terms, up terms, down terms, hold terms
RULES = {
    "interest": dict(
        label="Interest rate", target="Next CBE rate decision", unit="%", step=1.0,
        subject=["interest rate", "policy rate", "rate cut", "rate hike", "rates", "monetary policy", "mpc",
                 "الفائدة", "السياسة النقدية"],
        up=["hike", "raise", "raises", "raised", "tighten", "رفع", "زيادة"],
        down=["cut", "cuts", "lower", "lowers", "reduce", "easing", "eases", "خفض", "تخفيض", "يخفض", "تيسير"],
        hold=["hold", "holds", "unchanged", "keeps", "maintain", "تثبيت", "يثبت", "الإبقاء", "يبقي"]),
    "inflation": dict(
        label="Inflation rate", target="Next monthly inflation reading (annual %)", unit="%", step=1.0,
        subject=["inflation", "consumer prices", "التضخم", "أسعار المستهلكين"],
        up=["rise", "rises", "rising", "accelerat", "jump", "higher", "surge", "ارتفاع", "يرتفع", "قفز", "تسارع"],
        down=["ease", "eases", "easing", "slow", "falls", "decline", "lower", "تراجع", "انخفاض", "تباطؤ", "يتراجع", "ينخفض"],
        hold=["stable", "steady", "unchanged", "استقرار", "مستقر"]),
    "reserves": dict(
        label="Foreign exchange reserves", target="Next monthly reserves reading", unit="usd", step=0.6e9,
        subject=["reserves", "الاحتياطي", "احتياطي"],
        up=["rise", "rises", "increase", "record", "higher", "ارتفاع", "زيادة", "قياسي", "يرتفع"],
        down=["fall", "falls", "decline", "drop", "lower", "تراجع", "انخفاض", "ينخفض"],
        hold=["stable", "steady", "استقرار"]),
    "gdp_growth": dict(
        label="Real GDP growth", target="Next quarterly GDP growth reading", unit="%", step=0.3,
        subject=["growth", "gdp", "economy grew", "النمو", "الناتج المحلي", "معدل نمو"],
        up=["accelerat", "higher", "rise", "faster", "expand", "ارتفاع", "تسارع", "يرتفع", "زيادة"],
        down=["slow", "contract", "lower", "weaker", "تباطؤ", "انكماش", "تراجع", "ينخفض"],
        hold=["stable", "steady", "استقرار"]),
    "usd_egp": dict(
        label="USD to EGP", target="Exchange rate in about one month", unit="egp_rate", step=0.015,
        subject=["pound", "egp", "exchange rate", "الجنيه", "سعر الصرف", "الدولار"],
        # "up" = more pounds per dollar (pound weakens)
        up=["weaken", "slump", "depreciat", "devalu", "record low", "ارتفاع الدولار", "تراجع الجنيه",
            "انخفاض الجنيه", "تخفيض الجنيه", "السوق الموازية"],
        down=["strengthen", "appreciat", "gains against", "تراجع الدولار", "انخفاض الدولار", "تحسن الجنيه",
              "ارتفاع الجنيه", "صعود الجنيه"],
        hold=["stable", "steady", "استقرار"]),
}
# Stories about other countries or about gold prices would mislead the Egypt signals.
FOREIGN = ["europe", "ecb", "federal reserve", " fed ", "russia", "china", "france", "french", "britain", "japan",
           "turkey", "أوروبا", "الأوروبي", "روسيا", "الصين", "الفرنسي", "فرنسا", "الفيدرالي", "الأمريكي", "الأمريكية",
           "بريطانيا", "اليابان", "تركيا", "المغاربي", "المغرب", "السعودية", "الإمارات", "الكويت", "قطر"]
GOLD = ["gold", "الذهب", "ذهب"]
TV = {"interest": "ECONOMICS:EGINTR", "inflation": "ECONOMICS:EGIRYY", "reserves": "ECONOMICS:EGFER",
      "gdp_growth": "ECONOMICS:EGGDPYY"}


def norm(t):
    return " " + re.sub(r"\s+", " ", (t or "").lower()) + " "


def has(text, terms):
    return [t for t in terms if (t in text if any(ord(c) > 127 for c in t) else re.search(r"\b" + re.escape(t), text))]


def load_stories(now):
    seen, out = set(), []
    files = sorted((DATA / "archive").glob("20*.json"))[-WINDOW_DAYS - 1:]
    for f, w in [(p, 1.0) for p in files] + [(DATA / "news.json", 1.0), (DATA / "rumors.json", 0.5)]:
        try:
            stories = json.loads(f.read_text("utf-8")).get("stories", [])
        except Exception:
            continue
        for s in stories:
            key = s.get("id") or s.get("link")
            if key in seen:
                continue
            try:
                pub = datetime.fromisoformat(s["published"])
            except Exception:
                continue
            age = (now - pub).total_seconds() / 86400
            if age > WINDOW_DAYS or age < -1:
                continue
            seen.add(key)
            weight = w * (s.get("importance", 40) / 100) * 0.5 ** (max(age, 0) / HALF_LIFE_DAYS)
            if s.get("rumor"):
                weight *= 0.5
            out.append((s, weight, age))
    return out


def signal_for(rule, stories):
    up = down = hold = 0.0
    ev = []
    for s, w, age in stories:
        text = norm(s.get("title", "") + " " + s.get("summary", "")[:300])
        if not has(text, rule["subject"]) or has(text, FOREIGN) or has(text, GOLD):
            continue
        u, d, h = has(text, rule["up"]), has(text, rule["down"]), has(text, rule["hold"])
        if not (u or d or h):
            continue
        if u and not d:
            up += w; dirn = "up"
        elif d and not u:
            down += w; dirn = "down"
        elif h:
            hold += w; dirn = "steady"
        else:
            continue  # mixed wording, ignore
        ev.append({"title": s.get("title"), "link": s.get("link"), "source": s.get("source"),
                   "published": s.get("published"), "dir": dirn, "weight": round(w, 3)})
    ev.sort(key=lambda e: -e["weight"])
    sig = (up - down) / (up + down + hold + 1.5)
    return sig, up, down, hold, ev


def build():
    now = datetime.now(timezone.utc)
    stories = load_stories(now)
    econ, fx, hist = {}, {}, {}
    try:
        econ = {r["symbol"]: r for r in json.loads((DATA / "econ.json").read_text("utf-8"))["rows"]}
    except Exception:
        pass
    try:
        fx = {r["code"]: r for r in json.loads((DATA / "fx.json").read_text("utf-8"))["rows"]}
    except Exception:
        pass
    try:
        hist = {i["key"]: i for i in json.loads((DATA / "history.json").read_text("utf-8"))["indicators"]}
    except Exception:
        pass

    items = []
    ir = econ.get(TV["inflation"]) or {}
    infl_move = (ir.get("value") or 0) - (ir.get("previous") or ir.get("value") or 0)
    for key, rule in RULES.items():
        if key == "usd_egp":
            r = fx.get("USD")
            if not r:
                continue
            latest = r["price"]
            prev = latest / (1 + (r["changes"].get("month") or 0) / 100)
        else:
            r = econ.get(TV[key])
            if not r:
                continue
            latest, prev = r["value"], r.get("previous")
        if prev is None:
            prev = latest
        sig, up, down, hold, ev = signal_for(rule, stories)
        step = rule["step"] * (latest if rule["unit"] == "egp_rate" else 1)
        why = []
        if key == "interest":
            # Rising inflation makes a cut less likely, falling inflation makes it more likely.
            if infl_move:
                sig += 0.15 if infl_move > 0 else -0.15
                why.append(f"Inflation's last move was {'up' if infl_move > 0 else 'down'}, which makes a "
                           f"{'cut less' if infl_move > 0 else 'cut more'} likely.")
            sig = max(-1, min(1, sig))
            move = 0.0
            if sig <= -0.6: move = -2.0
            elif sig <= -0.25: move = -1.0
            elif sig >= 0.6: move = 2.0
            elif sig >= 0.25: move = 1.0
            fc = latest + move
            low, high = (fc - 1.0, fc) if move < 0 else (fc, fc + 1.0) if move > 0 else (latest - 1.0, latest)
            call = "Cut" if move < 0 else "Hike" if move > 0 else "Hold"
            why.insert(0, f"Current rate {latest:g}%. Expected: {call.lower()}"
                          + (f" of {abs(move) * 100:.0f} basis points" if move else "") + ".")
        else:
            momentum = 0.5 * (latest - prev)
            fc = latest + momentum + sig * step
            spread = step * (1 - 0.4 * abs(sig))
            low, high = fc - spread, fc + spread
            call = "Up" if fc > latest + step * 0.1 else "Down" if fc < latest - step * 0.1 else "Steady"
            why.append(f"Last move was {'+' if latest - prev >= 0 else ''}{(latest - prev) / (1e9 if rule['unit'] == 'usd' else 1):.2f}"
                       f"{' bn USD' if rule['unit'] == 'usd' else ' pts' if rule['unit'] == '%' else ' EGP'}; half of it is carried forward as momentum.")
        n = len(ev)
        why.append(f"News in the last {WINDOW_DAYS} days: {sum(e['dir'] == 'up' for e in ev)} stories point up, "
                   f"{sum(e['dir'] == 'down' for e in ev)} down, {sum(e['dir'] == 'steady' for e in ev)} steady "
                   f"(weighted by importance and age). Net signal {sig:+.2f} on a -1 to +1 scale.")
        conf = "Medium" if n >= 8 and abs(sig) >= 0.3 else "Low" if n < 3 else "Low to medium"
        h = hist.get(key, {})
        imf_next = next((p for p in h.get("imf_projection", []) if p["year"] == now.year + (1 if now.month >= 10 else 0)), None)
        items.append({"key": key, "label": rule["label"], "target": rule["target"], "unit": rule["unit"],
                      "latest": latest, "previous": prev, "forecast": fc, "low": low, "high": high,
                      "call": call, "signal": round(sig, 3), "confidence": conf, "stories": n,
                      "reasoning": why, "evidence": ev[:6], "imf": imf_next})
        print(f"forecast {key}: {latest:g} -> {fc:g} ({call}, signal {sig:+.2f}, {n} stories)")
    (DATA / "forecast.json").write_text(json.dumps({"updated": now.isoformat(), "window_days": WINDOW_DAYS,
                                                    "stories_read": len(stories), "items": items},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    build()
