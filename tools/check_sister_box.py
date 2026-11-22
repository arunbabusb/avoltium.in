"""Fetch one AI for Engineering post and one guide; report whether the sister-site box shows."""
import json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace")
for cat in (90, 59):
    link = json.loads(get(f"https://www.avoltium.in/wp-json/wp/v2/posts?categories={cat}&per_page=1&_fields=link"))[0]["link"]
    html = get(link + "?nocache=1")
    print(cat, link, "box:", "id=\"av-sister\"" in html, "| link:", "techjobs360.com/job-category/worldwide-remote-jobs" in html)
