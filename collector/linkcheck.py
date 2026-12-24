"""Make sure every story link on the dashboard opens.

Runs after collect.py on news.json, rumors.json, us.json, gulf.json and world.json:
  1. Fixes known wrong host names that some publisher feeds put in their links.
  2. Drops stories whose site name does not exist (DNS lookup fails).
  3. Opens each link once and drops stories whose page is gone (404 / 410).
     Pages that block robots (403, 429) or time out are kept, since they open in a browser.
Results are cached in docs/data/links.json so each link is only checked once.
"""
import json
import socket
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse

DATA = Path(__file__).resolve().parent.parent / "docs" / "data"
FILES = ["news.json", "rumors.json", "us.json", "gulf.json", "world.json"]
# Wrong host names seen in publishers' own feeds -> the real site.
HOST_FIX = {"alborsaanews.com": "alborsanews.com", "www.alborsaanews.com": "alborsanews.com"}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "ar,en;q=0.8"}


def fix(link):
    u = urlparse(link)
    host = HOST_FIX.get(u.netloc.lower())
    return urlunparse(u._replace(netloc=host, scheme="https")) if host else link


def resolves(host):
    try:
        socket.getaddrinfo(host, 443)
        return True
    except OSError:
        return False


def status(link):
    req = urllib.request.Request(link, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0  # timeout / TLS problems: unknown, keep


def main():
    cache_path = DATA / "links.json"
    try:
        cache = json.loads(cache_path.read_text("utf-8"))
    except Exception:
        cache = {}
    now = datetime.now(timezone.utc)
    docs = {}
    for f in FILES:
        try:
            docs[f] = json.loads((DATA / f).read_text("utf-8"))
        except Exception:
            continue
        for s in docs[f].get("stories", []):
            s["link"] = fix(s["link"])
            for a in s.get("also", []) or []:
                if isinstance(a, dict) and a.get("link"):
                    a["link"] = fix(a["link"])
    # fix host names in the daily archive too
    for p in (DATA / "archive").glob("20*.json"):
        try:
            a = json.loads(p.read_text("utf-8"))
        except Exception:
            continue
        changed = False
        for s in a.get("stories", []):
            n = fix(s.get("link", ""))
            if n != s.get("link"):
                s["link"], changed = n, True
        if changed:
            p.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
    # and in the impact sheet and forecast evidence
    for name in ("impact.json", "forecast.json"):
        p = DATA / name
        if p.exists():
            t = p.read_text("utf-8")
            for bad, good in HOST_FIX.items():
                t = t.replace("//" + bad + "/", "//" + good + "/")
            p.write_text(t, encoding="utf-8")
    links = {s["link"] for d in docs.values() for s in d.get("stories", [])}
    hosts = {urlparse(l).netloc for l in links}
    with ThreadPoolExecutor(16) as ex:
        host_ok = dict(zip(hosts, ex.map(resolves, hosts)))
    todo = [l for l in links if host_ok.get(urlparse(l).netloc) and l not in cache]
    with ThreadPoolExecutor(16) as ex:
        for l, code in zip(todo, ex.map(status, todo)):
            cache[l] = {"code": code, "checked": now.isoformat()}
    dropped = 0
    for f, d in docs.items():
        keep = []
        for s in d.get("stories", []):
            host = urlparse(s["link"]).netloc
            code = cache.get(s["link"], {}).get("code")
            if not host_ok.get(host) or code in (404, 410):
                dropped += 1
                print(f"  - broken link dropped ({'no such site' if not host_ok.get(host) else code}): {s['link'][:100]}")
                continue
            keep.append(s)
        d["stories"] = keep
        if "count" in d:
            d["count"] = len(keep)
        (DATA / f).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    # forget links older than 10 days
    cutoff = (now - timedelta(days=10)).isoformat()
    cache = {k: v for k, v in cache.items() if v.get("checked", "") >= cutoff}
    cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    bad_hosts = [h for h, ok in host_ok.items() if not ok]
    codes = {}
    for l in links:
        c = cache.get(l, {}).get("code")
        codes[c] = codes.get(c, 0) + 1
    print(f"links: {len(links)} checked, {dropped} dropped, unknown sites {bad_hosts}, status counts {codes}")


if __name__ == "__main__":
    main()
