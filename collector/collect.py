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
import os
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
import regions  # noqa: E402
import verify  # noqa: E402
from linkcheck import fix as fix_link  # noqa: E402

for _k, _v in regions.EXTRA_SOURCES.items():
    config.SOURCES.setdefault(_k, _v)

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
def fetch(url: str, timeout: int = 20, tries: int = 3) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, */*"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # network errors must never stop the run
            if attempt == tries - 1:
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
    for key, (name, tier) in config.RUMOR_SOURCES.items():
        if host == key or host.endswith("." + key):
            return (key, name, tier, "rumor_only")
    return None


SOURCE_BY_NAME = {}


def match_source_name(name: str):
    if not SOURCE_BY_NAME:
        for key, (n, tier) in list(config.SOURCES.items()) + list(config.RUMOR_SOURCES.items()):
            SOURCE_BY_NAME.setdefault(n.lower(), (key, n, tier) if key in config.SOURCES else (key, n, tier, "rumor_only"))
        SOURCE_BY_NAME.update({"reuters": ("reuters.com", "Reuters", 1.25), "asharq al-awsat": ("aawsat.com", "الشرق الأوسط", 1.05),
                               "the national": ("thenationalnews.com", "The National", 1.10), "bloomberg": ("bloomberg.com", "Bloomberg", 1.25),
                               "enterpriseam": ("enterprise.press", "Enterprise", 1.20), "zawya": ("zawya.com", "Zawya (LSEG)", 1.15)})
    src = SOURCE_BY_NAME.get(re.sub(r"\s+on msn$", "", name.strip().lower()))
    return src if src and src[2] > 0 else None


def parse_bing(raw: bytes, lang_hint: str):
    """Bing News RSS: real article URL is in the link's url= parameter."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        url = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url", [link])[0]
        name = next((c.text or "" for c in it if c.tag.lower().endswith("source")), "")
        src = match_source(url)
        if not src and domain_of(url).endswith("msn.com"):
            src = match_source_name(name)
        published = parse_date(it.findtext("pubDate"))
        if not src or not title or not url.startswith("http") or not published:
            continue
        msn_fresh = domain_of(url).endswith("msn.com") and datetime.now(timezone.utc) - published < timedelta(hours=36)
        url = fix_link(url)
        out.append({"title": title, "link": url, "url": url, "summary": clean(it.findtext("description"))[:300],
                    "trusted_date": msn_fresh,
                    "source": src[1], "domain": src[0], "tier": src[2], "rumor_only": len(src) > 3,
                    "lang": "ar" if AR_CHARS.search(title) else "en", "published": published.isoformat()})
    return out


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
        rumor_only = len(src) > 3
        # Google News titles end with " - Source Name"; strip it.
        if src_el is not None and src_el.text and title.endswith(" - " + src_el.text.strip()):
            title = title[: -len(src_el.text.strip()) - 3].strip()
        published = parse_date(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date"))
        if not published:
            continue  # no date, no entry
        link = fix_link(link)
        out.append({
            "title": title,
            "link": link,
            "url": link,
            "summary": clean(it.findtext("description"))[:400] if fixed_source else "",
            "source": src[1],
            "domain": src[0],
            "tier": src[2],
            "lang": "ar" if AR_CHARS.search(title) else "en",
            "published": published.isoformat(),
            "rumor_only": rumor_only,
            "trusted_date": bool(fixed_source),  # publisher's own feed: its date is the real one
        })
    return out


ATOM = "{http://www.w3.org/2005/Atom}"


def parse_atom_social(raw: bytes):
    """Reddit search feeds (Atom). Every post becomes a social-media rumor candidate."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    out = []
    for e in root.iter(ATOM + "entry"):
        title = clean(e.findtext(ATOM + "title"))
        link_el = e.find(ATOM + "link")
        link = link_el.get("href") if link_el is not None else ""
        published = parse_date(e.findtext(ATOM + "published") or e.findtext(ATOM + "updated"))
        if not title or not link or not published:
            continue
        name, tier = config.SOURCES["reddit.com"]
        out.append({"title": title, "link": link, "url": link, "summary": clean(e.findtext(ATOM + "content"))[:300],
                    "source": name, "domain": "reddit.com", "tier": tier, "social": True,
                    "lang": "ar" if AR_CHARS.search(title) else "en", "published": published.isoformat()})
    return out


FEED_LINK = re.compile(r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]*>', re.I)
HREF = re.compile(r'href=["\']([^"\']+)', re.I)


def discover_feeds():
    """Find each FEED_SITES homepage's own RSS feeds (cached for a week in docs/data/feeds.json)."""
    path = DATA / "feeds.json"
    cache = load_json(path, {})
    now = datetime.now(timezone.utc)
    out = []
    for home, dom, lang in config.FEED_SITES:
        entry = cache.get(home)
        if not entry or now - datetime.fromisoformat(entry["checked"]) > timedelta(days=7):
            raw = fetch(home, tries=1)
            feeds = []
            if raw:
                for tag in FEED_LINK.findall(raw.decode("utf-8", "ignore")):
                    h = HREF.search(tag)
                    if h:
                        feeds.append(urllib.parse.urljoin(home, html.unescape(h[1])))
            entry = {"checked": now.isoformat(), "feeds": list(dict.fromkeys(feeds))[:3]}
            cache[home] = entry
        out += [(f, dom, lang) for f in entry["feeds"]]
    save_json(path, cache)
    return out


def collect_raw():
    """One pool of entries for every tab: Bing News searches + publishers' own feeds."""
    q_en = config.QUERIES_EN + config.RUMOR_QUERIES_EN
    q_ar = config.QUERIES_AR + config.RUMOR_QUERIES_AR
    for r in regions.REGIONS.values():
        q_en += r["queries_en"]
        q_ar += r["queries_ar"]
    jobs = [(config.SEARCH_EN.format(q=urllib.parse.quote_plus(q)), "en", None) for q in dict.fromkeys(q_en)]
    jobs += [(config.SEARCH_AR.format(q=urllib.parse.quote_plus(q)), "ar", None) for q in dict.fromkeys(q_ar)]
    items = []
    for url, lang, _ in jobs:
        raw = fetch(url)
        if raw:
            items.extend(parse_bing(raw, lang))
        time.sleep(0.6)
    print(f"search entries from reliable sources: {len(items)} ({len(jobs)} searches)")
    for url, dom, lang in config.DIRECT_FEEDS + discover_feeds():
        raw = fetch(url, tries=2)
        got = parse_rss(raw, lang, dom) if raw else []
        print(f"  feed {dom}: {len(got)} entries")
        items.extend(got)
    social = 0
    feeds = [] if os.environ.get("SKIP_SOCIAL") else config.SOCIAL_FEEDS
    for feed in feeds:
        for term in config.SOCIAL_TERMS:
            raw = fetch(feed.format(q=urllib.parse.quote_plus(term)), tries=1)
            if raw is None:
                break  # site refused us: skip the rest of this feed
            got = parse_atom_social(raw)
            social += len(got)
            items.extend(got)
            time.sleep(1.5)
    print(f"social media posts fetched: {social}")
    # drop exact duplicates, keep the earliest-seen
    seen, uniq = set(), []
    for it in items:
        if it["url"] not in seen:
            seen.add(it["url"])
            uniq.append(it)
    # quick date screen before opening any article
    now = datetime.now(timezone.utc)
    uniq = [i for i in uniq if now - datetime.fromisoformat(i["published"]) <= timedelta(hours=config.MAX_AGE_HOURS)
            and not stale_title(i["title"])]
    print(f"entries to verify: {len(uniq)}")
    V = verify.Verifier(DATA / "verified.json", config.MAX_AGE_HOURS)
    if os.environ.get("SKIP_VERIFY"):  # local testing only: never set on GitHub
        return uniq
    kept = V.filter(uniq)
    V.save()
    print(f"freshness check: {V.stats}")
    return kept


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
    if is_stale(item):
        return None
    text = norm(item["title"] + " " + item.get("summary", ""))
    if item["domain"] not in config.EGYPT_DOMAINS and item["domain"] != "reddit.com" and not any(contains(text, t) for t in NORM_EGYPT):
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
    if item.get("social") and item["rumor"] != "Denied by officials":
        item["rumor"] = "Social media post"
    if item.get("rumor_only") and not item["rumor"]:
        return None  # wider media: only their unconfirmed reports are used
    penalty = sum(v for k, v in NORM_ROUTINE.items() if contains(text, k))
    if DATED_TICKER.search(item["title"]):  # "... اليوم 18 ديسمبر 2026" style daily price posts
        penalty += 6
    item["base"] = round(max(1.0, topic_score + sum(impacts) - penalty) * item["tier"], 2)
    return item


YEAR = re.compile(r"(?<!\d)(20\d\d)(?:\s*/\s*(\d\d)(?!\d))?")


def is_stale(item) -> bool:
    """Old articles re-surfaced by search: too old a date, or a headline only about past years."""
    now = datetime.now(timezone.utc)
    if now - datetime.fromisoformat(item["published"]) > timedelta(hours=config.MAX_AGE_HOURS):
        return True
    return stale_title(item["title"])


EN_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
             "november", "december"]
AR_MONTHS = ["يناير", "فبراير", "مارس", "ابريل", "مايو", "يونيو", "يوليو", "اغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر"]
MONTH_RE = re.compile(r"\b(?:in|since|from|starting|by|for|during|of)\s+(" + "|".join(EN_MONTHS[:4] + EN_MONTHS[5:]) + r")\b"
                      r"|(?:في|خلال|منذ|بدايه|مطلع|شهر|حتي|من)\s+(" + "|".join(AR_MONTHS) + ")", re.I)


def stale_title(title: str) -> bool:
    now = datetime.now(timezone.utc)
    # A headline that names a month far from now ("inflation in June" in December) is an old story.
    for en, ar in MONTH_RE.findall(norm(title)):
        m = EN_MONTHS.index(en.lower()) + 1 if en else AR_MONTHS.index(ar) + 1
        if min((now.month - m) % 12, (m - now.month) % 12) > 1:
            return True
    years = []
    for y, y2 in YEAR.findall(title):
        years.append(int(y))
        if y2:
            years.append(2000 + int(y2))
    # Early in the year, last year's results are still news.
    limit = now.year if now.month > 3 else now.year - 1
    return bool(years) and max(years) < limit


def rumor_kind(text: str):
    """Return the rumor kind of a story, or None for confirmed news. First matching kind wins."""
    for kind, (_, terms) in NORM_RUMOR.items():
        if any(contains(text, t) for t in terms):
            return kind
    return None


def plausibility(story, members, text, news_index=()):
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
    if kind in ("Social media post", "Unverified rumor") and news_index:
        tk = tokens(story["title"])
        match = next((n for n in news_index if n[0] == story["lang"] and len(tk & n[1]) >= 3), None)
        if match:
            why.append(f"Same subject also reported by news outlets ({match[2]}): +25")
            tier_pts += 25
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
            if c["lang"] != it["lang"] or c["social"] != bool(it.get("social")):
                continue
            if similar(tk, c["tokens"]):
                c["members"].append(it)
                placed = True
                break
        if not placed:
            clusters.append({"lang": it["lang"], "social": bool(it.get("social")), "tokens": tk, "members": [it]})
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
            "verified": all(m.get("verified") for m in c["members"]),
            "also": [{"source": m["source"], "link": m["link"]} for m in c["members"] if m is not lead][:6],
            "raw": round(raw, 2),
            "rumor": next((m["rumor"] for m in c["members"] if m.get("rumor") == "Denied by officials"), lead.get("rumor")),
            "_members": c["members"],
            "base": round(lead["base"] + coverage, 2),
        })
    return stories


def to_score(raw: float) -> int:
    # Map raw points to 0..100 with a soft ceiling.
    return int(round(100 * (1 - math.exp(-raw / 22))))


# ---------------------------------------------------------------- storage
def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def merge_store(path: Path, fresh, now, keep_days=None):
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

    cutoff = now - timedelta(days=keep_days or config.KEEP_DAYS)
    stories = []
    for s in old.values():
        pub = datetime.fromisoformat(s["published"])
        if pub < cutoff or stale_title(s["title"]) or not (s.get("verified") or os.environ.get("SKIP_VERIFY")):
            continue
        s["importance"] = to_score(s["base"])          # importance of the event itself
        age_h = max(0.0, (now - pub).total_seconds() / 3600)
        rec = max(0.12, 0.5 ** (age_h / 24))            # importance halves every 24 hours
        s["rank"] = round(s["base"] * rec, 2)          # smart order: important AND new
        s.pop("raw", None)
        stories.append(s)
    stories.sort(key=lambda s: -s["rank"])
    return stories[: config.MAX_ITEMS]


def compile_region(r):
    return {
        "relevance": [norm(t) for t in r["relevance"]],
        "topics": {k: (w, [norm(t) for t in terms]) for k, (w, terms) in r["topics"].items()},
    }


def analyse_region(item, R):
    item["title"] = SECTION_TAIL.sub("", item["title"]).strip()
    if is_stale(item) or item.get("rumor_only"):
        return None
    text = norm(item["title"] + " " + item.get("summary", ""))
    if not any(contains(text, t) for t in R["relevance"]) or any(contains(text, t) for t in NORM_EXCLUDE):
        return None
    topics = [name for name, (w, terms) in R["topics"].items() if any(contains(text, t) for t in terms)]
    if not topics:
        return None
    weights = sorted((R["topics"][t][0] for t in topics), reverse=True)
    impacts = sorted((v for k, v in NORM_IMPACT.items() if contains(text, k)), reverse=True)[:3]
    penalty = sum(v for k, v in NORM_ROUTINE.items() if contains(text, k))
    item["topics"] = topics
    item["rumor"] = None
    item["base"] = round(max(1.0, weights[0] + 0.5 * sum(weights[1:3]) + sum(impacts) - penalty) * item["tier"], 2)
    return item


def run_region(key, r, now, items):
    R = compile_region(r)
    seen, uniq = set(), []
    for a in (analyse_region(dict(i), R) for i in items):
        if a and a["link"] not in seen:
            seen.add(a["link"])
            uniq.append(a)
    fresh = score_clusters(cluster(uniq), now)
    for s in fresh:
        s.pop("_members", None)
    stories = merge_store(DATA / f"{key}.json", fresh, now)
    save_json(DATA / f"{key}.json", {"updated": now.isoformat(), "title": r["title"], "count": len(stories),
                                     "stories": stories})
    print(f"{key}: {len(stories)} stories")
    return stories


def impact_sheet(region_stories, now):
    """Rule-based 'how this may affect Egypt' sheet from the last 3 days of US and Gulf news."""
    cutoff = now - timedelta(days=3)
    rows = []
    for ch in regions.CHANNELS:
        pool = []
        for key in (["us", "gulf"] if ch["region"] == "both" else [ch["region"]]):
            pool += [s for s in region_stories.get(key, [])
                     if datetime.fromisoformat(s["published"]) >= cutoff and set(s["topics"]) & set(ch["topics"])]
        good_t = [norm(t) for t in ch["good"]]
        bad_t = [norm(t) for t in ch["bad"]]
        good = bad = 0.0
        evidence = []
        for s in sorted(pool, key=lambda s: -s["rank"]):
            text = norm(s["title"])
            g = any(contains(text, t) for t in good_t)
            b = any(contains(text, t) for t in bad_t)
            w = s["importance"] / 100
            if g and not b:
                good += w
            elif b and not g:
                bad += w
            if len(evidence) < 4:
                evidence.append({"title": s["title"], "link": s["link"], "source": s["source"], "lang": s["lang"],
                                 "published": s["published"], "signal": "good" if g and not b else "bad" if b and not g else "neutral"})
        if not pool:
            direction, text = "quiet", "No significant news on this channel in the last 3 days."
        elif good > bad * 1.3:
            direction, text = "positive", ch["if_good"]
        elif bad > good * 1.3:
            direction, text = "negative", ch["if_bad"]
        else:
            direction, text = "mixed", "Signals are mixed or neutral; watch the headlines below for the direction."
        strength = min(100, int(round(15 * len(pool) ** 0.5 + 40 * max(good, bad))))
        rows.append({"channel": ch["name"], "region": ch["region"], "why": ch["why"], "direction": direction,
                     "assessment": text, "strength": strength if pool else 0, "stories": len(pool),
                     "evidence": evidence})
    score = sum((1 if r["direction"] == "positive" else -1 if r["direction"] == "negative" else 0) * r["strength"]
                for r in rows)
    total = sum(r["strength"] for r in rows) or 1
    net = round(100 * score / total)
    overall = ("Overall, outside news is supportive for Egypt's economy." if net > 15 else
               "Overall, outside news is putting pressure on Egypt's economy." if net < -15 else
               "Overall, outside news is balanced for Egypt's economy.")
    save_json(DATA / "impact.json", {"updated": now.isoformat(), "net": net, "overall": overall, "channels": rows})
    print(f"impact sheet: net {net}")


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
    news_index = [(n["lang"], tokens(n["title"]), n["source"]) for n in news_fresh]
    for s in rumor_fresh:
        text = norm(" ".join(m["title"] + " " + m.get("summary", "") for m in s["_members"]))
        s["plausibility"], s["why"] = plausibility(s, s["_members"], text, news_index)
        s["social"] = any(m.get("social") for m in s["_members"])
    for s in fresh:
        s.pop("_members", None)

    stories = merge_store(DATA / "news.json", news_fresh, now)
    rumors = merge_store(DATA / "rumors.json", rumor_fresh, now, keep_days=config.RUMOR_DAYS)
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

    region_stories = {key: run_region(key, r, now, raw_items) for key, r in regions.REGIONS.items()}
    impact_sheet(region_stories, now)


if __name__ == "__main__":
    main()
