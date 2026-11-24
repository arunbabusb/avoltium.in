"""Warm the LiteSpeed page cache: visit the site's main pages as a phone and as a laptop.

LiteSpeed keeps separate phone and laptop copies of each page. After a purge or an
expiry, the first visitor waits 2.5-8 s while WordPress builds the page; everyone after
gets the cached copy in about a second. This script is that first visitor, so real
readers and Google's crawler get the fast copy. It only reads pages.

    python warm_cache.py [--max 150]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.request

SITE = "https://www.avoltium.in"
ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"
UAS = {
    "phone": "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Mobile Safari/537.36",
    "laptop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Safari/537.36",
}


def get(url: str, ua: str, timeout: int = 60):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": ACCEPT})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        r.read()
        return r.status, r.headers.get("x-litespeed-cache", "-"), time.time() - t


def sitemap_urls() -> list[str]:
    ua = UAS["laptop"]
    idx = urllib.request.urlopen(urllib.request.Request(f"{SITE}/sitemap_index.xml", headers={"User-Agent": ua}), timeout=60).read().decode()
    urls = [SITE + "/"]
    for sm in re.findall(r"<loc>([^<]+)</loc>", idx):
        if not re.search(r"(post|page|category)-sitemap", sm):
            continue
        body = urllib.request.urlopen(urllib.request.Request(sm, headers={"User-Agent": ua}), timeout=60).read().decode()
        urls += [u for u in re.findall(r"<loc>([^<]+)</loc>", body) if not u.endswith((".jpg", ".png", ".webp"))]
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=150)
    args = ap.parse_args()
    urls = sitemap_urls()[: args.max]
    print(f"{len(urls)} pages to warm")
    tally = {"hit": 0, "miss": 0, "other": 0, "error": 0}
    slow = 0.0
    for u in urls:
        for name, ua in UAS.items():
            try:
                st, cache, secs = get(u, ua)
                key = cache if cache in ("hit", "miss") else "other"
                tally[key] += 1
                if key == "miss":
                    slow += secs
                    print(f"  warmed {name:<6} {secs:4.1f}s {u}")
            except Exception as exc:  # keep going; one bad page must not stop the rest
                tally["error"] += 1
                print(f"  ERROR  {name:<6} {u}: {exc}")
            time.sleep(0.4)
    print(f"done: {tally['hit']} already cached, {tally['miss']} warmed ({slow:.0f}s of waiting taken off readers), "
          f"{tally['other']} not cacheable, {tally['error']} errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
