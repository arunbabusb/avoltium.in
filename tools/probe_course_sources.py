#!/usr/bin/env python3
"""Read-only probe: which free course catalogues answer from GitHub's runners.
Prints status, type and a short sample for each. Changes nothing anywhere."""
import json
import re
import sys
import urllib.request

UA = {"User-Agent": "AvoltiumCourseLibrary/1.0 (+https://www.avoltium.in)", "Accept": "application/json, text/html;q=0.8"}


def get(u, accept=None, n=3_000_000):
    h = dict(UA)
    if accept:
        h["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60) as r:
        return r.status, r.headers.get("content-type", ""), r.read(n).decode("utf-8", "replace")


def show(u, accept=None, html_pat=None, n=1500):
    try:
        s, ct, b = get(u, accept)
        print(f"=== {s} {ct} {len(b)}B {u}")
        if "json" in ct:
            d = json.loads(b)
            if isinstance(d, dict):
                print("keys:", list(d)[:15])
                for k in ("results", "data", "items", "courses", "objects"):
                    if isinstance(d.get(k), list) and d[k]:
                        print(f"{k} count:", len(d[k]), "| meta:", str(d.get("meta") or d.get("count") or d.get("links"))[:300])
                        print(f"{k}[0]:", json.dumps(d[k][0])[:n])
                        break
            elif isinstance(d, list) and d:
                print("list len", len(d), "first:", json.dumps(d[0])[:n])
        else:
            if html_pat:
                m = re.search(html_pat, b, re.S)
                print("snippet:", (b[m.start():m.start() + n] if m else "PATTERN NOT FOUND")[:n])
            else:
                print(b[:n])
    except Exception as e:
        print(f"=== FAIL {u}: {e}")


show("https://nptel.ac.in/courses?discipline=112", html_pat=r'(?i)112\d{6}', n=2500)
s, ct, b = get("https://nptel.ac.in/courses?discipline=112")
ids = re.findall(r'/courses/(\d{9})', b)
print("NPTEL mech course ids on page:", len(set(ids)), list(dict.fromkeys(ids))[:10])
print("has __NEXT_DATA__/json blob:", "__NEXT_DATA__" in b, "svelte" in b.lower(), b.count("application/json"))
m = re.search(r'<script[^>]*>\s*(?:window\.__|__sveltekit|const data)', b)
print("script blob at:", m.start() if m else None)
i = b.find(ids[0]) if ids else -1
print("context around first id:", b[max(0, i - 1200):i + 800] if i > 0 else "-")
show("https://nptel.ac.in/courses/112105183", html_pat=r'(?i)<h1|course-title|Fluid', n=2000)
show("https://learn.saylor.org/course/category/9/computer+science", html_pat=r'coursebox', n=2500)
show("https://learn.saylor.org/course/category/84/science+and+mathematics", html_pat=r'coursebox', n=800)
for u in ["https://open.hpi.de/bridges/moochub/courses", "https://imoox.at/mooc/local/moochubs/classes/webservice.php",
          "https://moochub.ki-campus.org/courses", "https://ki-campus.org/moochub/courses",
          "https://www.fun-mooc.fr/api/v1.0/courses/?limit=2", "https://learning.edx.org/robots.txt"]:
    show(u, accept="application/vnd.api+json, application/json")
show("https://ocw.tudelft.nl/courses/", html_pat=r'(?i)course-?card|<article', n=1500)
try:
    s, ct, b = get("https://learn.microsoft.com/api/learn/catalog/?locale=en-us&type=learningPaths,courses", n=40_000_000)
    d = json.loads(b)
    from collections import Counter
    lp = d.get("learningPaths", [])
    print("MS learningPaths", len(lp), "courses", len(d.get("courses", [])))
    print("subjects:", Counter(s for x in lp for s in x.get("subjects", [])).most_common(40))
    print("levels:", Counter(s for x in lp for s in x.get("levels", [])).most_common())
    print("sample:", json.dumps(lp[0])[:1200])
except Exception as e:
    print("MS FAIL", e)
try:
    s, ct, b = get("https://openstax.org/apps/cms/api/v2/pages/?type=books.Book&fields=title,book_subjects,book_state,description,cover_url,webview_rex_link&limit=200")
    d = json.loads(b)
    print("OpenStax:", [(x["title"], [s["subject_name"] for s in x["book_subjects"]], x.get("book_state")) for x in d["items"]][:200])
except Exception as e:
    print("OpenStax FAIL", e)
