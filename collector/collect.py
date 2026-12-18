#!/usr/bin/env python3
"""Collect, filter, rank and store Egypt economy & banking news.

Runs with the Python standard library only. Writes:
  docs/data/news.json                 rolling store used by the dashboard
  docs/data/archive/YYYY-MM-DD.json   top stories of each Cairo day
  docs/data/archive/index.json        list of archived days
"""
from __future__ import annotations

import email.utils
import hashlib
import html
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
ARCHIVE = DATA / "archive"
CAIRO = timezone(timedelta(hours=2))  # Egypt Standard Time (no DST since 2023 rules vary; +2 is safe for day buckets)
UA = "Mozilla/5.0 (compatible; EgyptEconNewsBot/1.0; +https://github.com)"

AR_CHARS = re.compile(r"[\u0600-\u06FF]")
WORD = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)
STOP = set("the a an of in on to for and or with by at as is are from after over its egypt egypt's egyptian "
           "في من على إلى الى عن مع بعد أن ان التي الذي مصر المصري المصرية".split())


# ---------------------------------------------------------------- fetching
def fetch(url: str, timeout: int = 20) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, */*"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # network errors must never stop the run
            if attempt == 2:
                print(f"  ! failed {url[:90]}: {e}", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
    return None


def domain_of(url: str) -> str:
    host = urllib.parse.urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def match_source(url: str):
    """Return (domain_key, name, tier) if the url belongs to a whitelisted source."""
    host = domain_of(url)
    best = None
    for key, (name, tier) in config.SOURCES.items():
        if host == key or host.endswith("." + key):
            if best is None or len(key) > len(best[0]):
                best = (key, name, tier)
    if best and best[2] > 0:
        return best
    return None


def parse_date(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        d = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def clean(text: str | None) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def parse_rss(raw: bytes, lang_hint: str, fixed_source: str | None = None):
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        src_el = it.find("source")
        if fixed_source:
            src = match_source("https://" + fixed_source)
        else:
            src_url = src_el.get("url") if src_el is not None else link
            src = match_source(src_url or "")
        if not src or not title or not link:
            continue
        # Google News titles end with " - Source Name"; strip it.
        if src_el is not None and src_el.text and title.endswith(" - " + src_el.text.strip()):
            title = title[: -len(src_el.text.strip()) - 3].strip()
        published = parse_date(it.findtext("pubDate")) or datetime.now(timezone.utc)
        out.append({
            "title": title,
            "link": link,
            "summary": clean(it.findtext("description"))[:400] if fixed_source else "",
            "source": src[1],
            "domain": src[0],
            "tier": src[2],
            "lang": "ar" if AR_CHARS.search(title) else "en",
            "published": published.isoformat(),
        })
    return out


def collect_raw():
    items = []
    jobs = [(config.GOOGLE_NEWS_EN.format(q=urllib.parse.quote_plus(q)), "en", None) for q in config.QUERIES_EN]
    jobs += [(config.GOOGLE_NEWS_AR.format(q=urllib.parse.quote_plus(q)), "ar", None) for q in config.QUERIES_AR]
    jobs += [(config.GOOGLE_NEWS_EN.format(q=urllib.parse.quote_plus(q)), "en", None) for q in config.RUMOR_QUERIES_EN]
    jobs += [(config.GOOGLE_NEWS_AR.format(q=urllib.parse.quote_plus(q)), "ar", None) for q in config.RUMOR_QUERIES_AR]
    jobs += [(u, lang, dom) for (u, dom, lang) in config.DIRECT_FEEDS]
    for url, lang, dom in jobs:
        raw = fetch(url)
        if raw:
            got = parse_rss(raw, lang, dom)
            items.extend(got)
        time.sleep(0.7)  # be polite to Google News
    print(f"fetched {len(items)} whitelisted entries from {len(jobs)} feeds")
    return items


# ---------------------------------------------------------------- ranking
def norm(text: str) -> str:
    t = text.lower()
    t = re.sub("[إأآا]", "ا", t)
    t = t.replace("ة", "ه").replace("ى", "ي")
    t = re.sub(r"[\u064B-\u0652]", "", t)  # Arabic diacritics
    return t


NORM_TOPICS = {k: (v["weight"], [norm(t) for t in v["terms"]]) for k, v in config.TOPICS.items()}
NORM_IMPACT = {norm(k): v for k, v in config.IMPACT_TERMS.items()}
NORM_EGYPT = [norm(t) for t in config.EGYPT_TERMS]
NORM_EXCLUDE = [norm(t) for t in config.EXCLUDE_TERMS]
NORM_RUMOR = {k: (b, [norm(t) for t in terms]) for k, (b, terms) in config.RUMOR_KINDS.items()}
NORM_ANALYSTS = [norm(t) for t in config.ANALYST_NAMES]
NORM_IGNORE = {k: [norm(t) for t in v] for k, v in config.TOPIC_IGNORE.items()}
NORM_ROUTINE = {norm(k): v for k, v in config.ROUTINE_TERMS.items()}
DATED_TICKER = re.compile(r"\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{1,2} (يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|"
                          r"أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)")
SECTION_TAIL = re.compile(r"(\s-\s(Economy|Business|Opinion|Egypt|World|Region|Politics|Urban & Transport|Talents|"
                          r"Sports|Africa|Life & Style|Arts & Culture|Folk|Analysis|Markets & Companies))+$")


def contains(text: str, term: str) -> bool:
    # Latin terms: whole-word match. Arabic terms: substring (prefixes like و/ب/ال are common).
    if AR_CHARS.search(term):
        # word start, allowing the attached prefixes و ب ل ف ك and ال (e.g. والبنك، للبنوك، بالجنيه)
        return re.search(r"(?<![\u0621-\u064A])(?:[وفبلك]?(?:ال|لل)?)" + re.escape(term), text) is not None
    return re.search(r"(?<![a-z])" + re.escape(term.strip()) + r"(?:s|es)?(?![a-z])", text) is not None


def analyse(item):
    item["title"] = SECTION_TAIL.sub("", item["title"]).strip()
    text = norm(item["title"] + " " + item.get("summary", ""))
    if item["domain"] not in config.EGYPT_DOMAINS and not any(contains(text, t) for t in NORM_EGYPT):
        return None
    if any(contains(text, t) for t in NORM_EXCLUDE):
        return None
    topics, base = [], 0.0
    for name, (w, terms) in NORM_TOPICS.items():
        t_text = text
        for ign in NORM_IGNORE.get(name, []):
            t_text = t_text.replace(ign, " ")
        if any(contains(t_text, t) for t in terms):
            topics.append(name)
            base += w
    if not topics:
        return None
    impacts = sorted((v for k, v in NORM_IMPACT.items() if contains(text, k)), reverse=True)[:3]
    # Diminishing returns on many topics: the strongest topic counts fully, the rest half.
    weights = sorted((NORM_TOPICS[t][0] for t in topics), reverse=True)
    topic_score = weights[0] + 0.5 * sum(weights[1:3])
    item["topics"] = topics
    item["rumor"] = rumor_kind(text)
    penalty = sum(v for k, v in NORM_ROUTINE.items() if contains(text, k))
    if DATED_TICKER.search(item["title"]):  # "... اليوم 18 ديسمبر 2026" style daily price posts
        penalty += 6
    item["base"] = round(max(1.0, topic_score + sum(impacts) - penalty) * item["tier"], 2)
    return item


def rumor_kind(text: str):
    """Return the rumor kind of a story, or None for confirmed news. First matching kind wins."""
    for kind, (_, terms) in NORM_RUMOR.items():
        if any(contains(text, t) for t in terms):
            return kind
    return None


def plausibility(story, members, text):
    """0-100: how likely an unconfirmed story is to be right, with the reasons shown to the reader."""
    kind = story["rumor"]
    base = NORM_RUMOR[kind][0]
    why = [f"{kind}: base {base}"]
    best_tier = max(m["tier"] for m in members)
    tier_pts = round((best_tier - 1.0) * 100)
    if tier_pts:
        why.append(f"Most trusted outlet reporting it ({story['source']}): +{tier_pts}")
    n = len(story["sources"])
    if n > 1:
        pts = min(24, 8 * (n - 1))
        why.append(f"Reported by {n} independent outlets: +{pts}")
        tier_pts += pts
    if kind in ("Analyst forecast", "Insider leak") and any(contains(text, a) for a in NORM_ANALYSTS):
        why.append("Named bank, rating agency or institution behind it: +10")
        tier_pts += 10
    score = base + tier_pts
    if kind == "Denied by officials":
        score = min(score, 15)
        why.append("Officially denied: capped at 15")
    return max(1, min(95, score)), why


def tokens(title: str):
    return {w for w in WORD.findall(norm(title)) if len(w) > 2 and w not in STOP}


def similar(a: set, b: set) -> bool:
    if not a or not b:
        return False
    inter = len(a & b)
    return inter / len(a | b) >= 0.45 or (inter >= 4 and inter / min(len(a), len(b)) >= 0.6)


def cluster(items):
    """Group near-duplicate stories (same event reported by several outlets)."""
    items.sort(key=lambda x: (-x["tier"], x["published"]))
    clusters = []
    for it in items:
        tk = tokens(it["title"])
        placed = False
        for c in clusters:
            if c["lang"] != it["lang"]:
                continue
            if similar(tk, c["tokens"]):
                c["members"].append(it)
                placed = True
                break
        if not placed:
            clusters.append({"lang": it["lang"], "tokens": tk, "members": [it]})
    return clusters


def buzz_sources(c, clusters):
    """Distinct sources covering a related event (shares 3+ key words) within 36 hours."""
    t0 = datetime.fromisoformat(min(m["published"] for m in c["members"]))
    found = set()
    for o in clusters:
        if o is c or o["lang"] != c["lang"]:
            continue
        if len(c["tokens"] & o["tokens"]) >= 3:
            t1 = datetime.fromisoformat(min(m["published"] for m in o["members"]))
            if abs((t1 - t0).total_seconds()) < 36 * 3600:
                found.update(m["source"] for m in o["members"])
    return found


def score_clusters(clusters, now):
    stories = []
    for c in clusters:
        lead = max(c["members"], key=lambda m: (m["base"], m["tier"]))
        sources = sorted({m["source"] for m in c["members"]})
        first = min(m["published"] for m in c["members"])
        age_h = max(0.0, (now - datetime.fromisoformat(first)).total_seconds() / 3600)
        buzz = buzz_sources(c, clusters) - set(sources)
        coverage = 4.0 * math.log2(1 + len(sources)) + 2.5 * math.log2(1 + len(buzz))  # more outlets => bigger story
        recency = 1.0 if age_h <= 12 else max(0.35, 1 - (age_h - 12) / 72)
        raw = (lead["base"] + coverage) * recency
        stories.append({
            "id": hashlib.sha1(norm(lead["title"]).encode()).hexdigest()[:12],
            "title": lead["title"],
            "link": lead["link"],
            "summary": lead.get("summary", ""),
            "source": lead["source"],
            "lang": lead["lang"],
            "topics": lead["topics"],
            "published": first,
            "sources": sources,
            "also": [{"source": m["source"], "link": m["link"]} for m in c["members"] if m is not lead][:6],
            "raw": round(raw, 2),
            "rumor": next((m["rumor"] for m in c["members"] if m.get("rumor") == "Denied by officials"), lead.get("rumor")),
            "_members": c["members"],
            "base": round(lead["base"] + coverage, 2),
        })
    return stories


def to_score(raw: float) -> int:
    # Map raw points to 0..100 with a soft ceiling.
    return int(round(100 * (1 - math.exp(-raw / 28))))


# ---------------------------------------------------------------- storage
def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def merge_store(path: Path, fresh, now):
    """Merge this run's stories into the stored ones (same event => same id), apply recency and trim."""
    old = {s["id"]: s for s in load_json(path, {"stories": []}).get("stories", [])}
    old_tokens = {k: (v["lang"], tokens(v["title"])) for k, v in old.items()}
    for s in fresh:
        if s["id"] not in old:  # same event seen in an earlier run under another headline?
            tk = tokens(s["title"])
            for k, (lang, otk) in old_tokens.items():
                if lang == s["lang"] and similar(tk, otk):
                    s["id"] = k
                    break
        prev = old.get(s["id"])
        if prev:  # keep earliest time, widest coverage
            s["published"] = min(s["published"], prev["published"])
            s["sources"] = sorted(set(s["sources"]) | set(prev.get("sources", [])))
            s["base"] = max(s["base"], prev.get("base", 0))
            s["first_seen"] = prev.get("first_seen", s["published"])
            if prev.get("rumor") == "Denied by officials":  # a denial sticks
                s["rumor"], s["plausibility"], s["why"] = prev["rumor"], prev["plausibility"], prev["why"]
        else:
            s["first_seen"] = now.isoformat()
        old[s["id"]] = s

    cutoff = now - timedelta(days=config.KEEP_DAYS)
    stories = []
    for s in old.values():
        pub = datetime.fromisoformat(s["published"])
        if pub < cutoff:
            continue
        s["importance"] = to_score(s["base"])          # importance of the event itself
        age_h = max(0.0, (now - pub).total_seconds() / 3600)
        rec = 1.0 if age_h <= 12 else max(0.35, 1 - (age_h - 12) / 72)
        s["rank"] = round(s["base"] * rec, 2)          # what's hot right now
        s.pop("raw", None)
        stories.append(s)
    stories.sort(key=lambda s: -s["rank"])
    return stories[: config.MAX_ITEMS]


def main():
    now = datetime.now(timezone.utc)
    raw_items = collect_raw()
    analysed = [a for a in (analyse(dict(i)) for i in raw_items) if a]
    # drop exact duplicate links
    seen, uniq = set(), []
    for a in analysed:
        if a["link"] not in seen:
            seen.add(a["link"])
            uniq.append(a)
    fresh = score_clusters(cluster(uniq), now)
    print(f"relevant entries: {len(uniq)}, stories after clustering: {len(fresh)}")

    news_fresh = [s for s in fresh if not s["rumor"]]
    rumor_fresh = [s for s in fresh if s["rumor"]]
    for s in rumor_fresh:
        text = norm(" ".join(m["title"] + " " + m.get("summary", "") for m in s["_members"]))
        s["plausibility"], s["why"] = plausibility(s, s["_members"], text)
    for s in fresh:
        s.pop("_members", None)

    stories = merge_store(DATA / "news.json", news_fresh, now)
    rumors = merge_store(DATA / "rumors.json", rumor_fresh, now)
    meta = {"updated": now.isoformat(), "sources": sorted({v[0] for v in config.SOURCES.values() if v[1] > 0})}
    save_json(DATA / "news.json", {**meta, "count": len(stories), "stories": stories})
    save_json(DATA / "rumors.json", {**meta, "count": len(rumors), "stories": rumors})
    print(f"news: {len(stories)}, rumors & expectations: {len(rumors)}")

    # Daily archive (Cairo calendar day), top 60 by importance.
    by_day = {}
    for s in stories:
        day = datetime.fromisoformat(s["published"]).astimezone(CAIRO).date().isoformat()
        by_day.setdefault(day, []).append(s)
    for day, lst in by_day.items():
        path = ARCHIVE / f"{day}.json"
        prev = {s["id"]: s for s in load_json(path, {"stories": []})["stories"]}
        for s in lst:
            prev[s["id"]] = s
        top = sorted(prev.values(), key=lambda s: -s["importance"])[:60]
        save_json(path, {"day": day, "stories": top})
    days = sorted((p.stem for p in ARCHIVE.glob("????-??-??.json")), reverse=True)
    save_json(ARCHIVE / "index.json", {"days": days})
    print(f"saved {len(stories)} stories; archive days: {len(days)}")


if __name__ == "__main__":
    main()
