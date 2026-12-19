"""Freshness check: open each article and read its real publish date.

Search feeds sometimes label old articles as new. Every story is checked here before it can appear:
  1. a date written in the article URL (e.g. /2024/05/ or 2010-03-14) must be recent;
  2. the article page's own publish date (meta tags, JSON-LD, <time>) must be recent;
  3. a story whose real date cannot be confirmed is dropped.
Results are cached in docs/data/verified.json so each article is fetched only once.
"""
from __future__ import annotations

import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")

URL_YMD = re.compile(r"(?<!\d)(20\d\d|19\d\d)[/\-_.]?(0[1-9]|1[0-2])[/\-_.]?(0[1-9]|[12]\d|3[01])(?!\d)")
URL_YEAR = re.compile(r"/(20\d\d|19\d\d)/")

DATE_PATTERNS = [
    r'property=["\']article:published_time["\'][^>]*content=["\']([^"\']+)',
    r'content=["\']([^"\']+)["\'][^>]*property=["\']article:published_time',
    r'itemprop=["\']datePublished["\'][^>]*content=["\']([^"\']+)',
    r'content=["\']([^"\']+)["\'][^>]*itemprop=["\']datePublished',
    r'"datePublished"\s*:\s*"([^"]+)"',
    r'name=["\'](?:pubdate|publishdate|publish-date|date|dc\.date|sailthru\.date|parsely-pub-date)["\'][^>]*content=["\']([^"\']+)',
    r'property=["\']og:published_time["\'][^>]*content=["\']([^"\']+)',
    r'"dateCreated"\s*:\s*"([^"]+)"',
    r'<time[^>]*datetime=["\']([^"\']+)',
    r'property=["\'](?:og:updated_time|article:modified_time)["\'][^>]*content=["\']([^"\']+)',
]
DATE_RE = [re.compile(p, re.I) for p in DATE_PATTERNS]


def _parse_iso(text: str):
    text = text.strip()
    for cand in (text, text.replace("Z", "+00:00"), text[:19], text[:10]):
        try:
            d = datetime.fromisoformat(cand)
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
            return d.astimezone(timezone.utc)
        except ValueError:
            continue
    m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})", text)
    if m:
        return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc)
    return None


def url_date(url: str):
    """(date or None, year or None) found in the URL path."""
    path = url.split("?")[0]
    m = URL_YMD.search(path)
    if m:
        try:
            return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc), int(m[1])
        except ValueError:
            pass
    y = URL_YEAR.search(path)
    return None, int(y[1]) if y else None


def page_date(url: str, timeout: int = 15):
    """Publish date read from the article page, or None."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,ar;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(600_000)
    except Exception:
        return None
    text = raw.decode("utf-8", "ignore")
    found = []
    for rx in DATE_RE:
        for m in rx.findall(text)[:3]:
            d = _parse_iso(m)
            if d and d.year >= 1995:
                found.append(d)
        if found:
            break  # patterns are in order of reliability
    return found[0] if found else None


class Verifier:
    def __init__(self, cache_path: Path, max_age_hours: int):
        self.path = cache_path
        self.max_age = timedelta(hours=max_age_hours)
        try:
            self.cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.cache = {}
        self.stats = {"checked": 0, "ok": 0, "old": 0, "unconfirmed": 0}

    def _check(self, url: str):
        if url in self.cache:
            return self.cache[url]
        d = page_date(url)
        res = {"date": d.isoformat() if d else None, "checked": datetime.now(timezone.utc).isoformat()}
        self.cache[url] = res
        return res

    def filter(self, items):
        """Keep only items whose real date is confirmed recent. Sets item['published'] to the real date."""
        now = datetime.now(timezone.utc)
        todo = []
        for it in items:
            if it.get("trusted_date"):  # publisher's own feed date, or a fresh syndication copy
                continue
            ud, uy = url_date(it["url"])
            if (ud and now - ud > self.max_age + timedelta(days=1)) or (uy and uy < now.year - (1 if now.month == 1 else 0)):
                it["_verdict"] = "old"
            else:
                todo.append(it)
        urls = sorted({it["url"] for it in todo if it["url"] not in self.cache})
        with ThreadPoolExecutor(max_workers=12) as ex:
            list(ex.map(self._check, urls))
        self.stats["checked"] += len(urls)
        kept = []
        for it in items:
            if it.get("_verdict") == "old":
                self.stats["old"] += 1
                continue
            if it.get("trusted_date"):
                d = datetime.fromisoformat(it["published"])
            else:
                res = self.cache.get(it["url"], {})
                d = datetime.fromisoformat(res["date"]) if res.get("date") else None
            ud, _ = url_date(it["url"])
            real = d or ud
            if real is None:
                self.stats["unconfirmed"] += 1
                continue
            if now - real > self.max_age:
                self.stats["old"] += 1
                continue
            # page dates without a time (midnight) are less precise than the feed time: keep the feed time then
            feed = datetime.fromisoformat(it["published"])
            if abs((feed - real).total_seconds()) > 36 * 3600:
                it["published"] = real.isoformat()
            it["verified"] = True
            self.stats["ok"] += 1
            kept.append(it)
        return kept

    def save(self):
        cutoff = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        self.cache = {k: v for k, v in self.cache.items() if v.get("checked", "") >= cutoff}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.cache, ensure_ascii=False), encoding="utf-8")
