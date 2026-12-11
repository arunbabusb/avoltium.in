#!/usr/bin/env python3
"""Read-only probe: which free course catalogues answer from GitHub's runners.
Prints status, type and a short sample for each. Changes nothing anywhere."""
import json
import sys
import urllib.request

UA = {"User-Agent": "AvoltiumCourseLibrary/1.0 (+https://www.avoltium.in)", "Accept": "application/json, text/html;q=0.8"}
URLS = sys.argv[1:] or [
    "https://api.learn.mit.edu/api/v1/learning_resources/?offered_by=mitx&resource_type=course&limit=2",
    "https://api.learn.mit.edu/api/v1/learning_resources/?offered_by=ocw&resource_type=course&department=10&limit=1",
    "https://learn.microsoft.com/api/learn/catalog/?locale=en-us&type=learningPaths",
    "https://open.hpi.de/api/v2/courses",
    "https://ocw.tudelft.nl/wp-json/wp/v2/courses?per_page=2",
    "https://ocw.tudelft.nl/robots.txt",
    "https://www.open.edu/openlearn/robots.txt",
    "https://www.open.edu/openlearn/science-maths-technology/engineering-technology/free-courses",
    "https://www.open.edu/openlearn/free-courses/full-catalogue",
    "https://nptel.ac.in/robots.txt",
    "https://nptel.ac.in/courses",
    "https://nptel.ac.in/api/courses",
    "https://openstax.org/apps/cms/api/v2/pages/?type=books.Book&fields=title,book_subjects,cover_url&limit=200",
    "https://learn.saylor.org/robots.txt",
    "https://learn.saylor.org/course/index.php",
    "https://www.mooc.fi/robots.txt",
    "https://www.mooc.fi/en/",
    "https://www.edx.org/robots.txt",
    "https://pll.harvard.edu/robots.txt",
    "https://online.stanford.edu/robots.txt",
    "https://www.kaggle.com/learn",
    "https://www.freecodecamp.org/learn/",
]
for u in URLS:
    try:
        req = urllib.request.Request(u, headers=UA)
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read(400000).decode("utf-8", "replace")
            ct = r.headers.get("content-type", "")
            print(f"=== {r.status} {ct} {len(body)}B {u}")
            if "json" in ct:
                try:
                    d = json.loads(body)
                    if isinstance(d, dict):
                        print("keys:", list(d)[:15])
                        for k in ("results", "data", "learningPaths", "items", "courses", "modules"):
                            if isinstance(d.get(k), list) and d[k]:
                                print(f"{k}[0]:", json.dumps(d[k][0])[:1500])
                                print(f"{k} count:", len(d[k]), "total:", d.get("count") or d.get("meta"))
                                break
                    elif isinstance(d, list) and d:
                        print("list len", len(d), "first:", json.dumps(d[0])[:1500])
                except Exception as e:
                    print("json err", e, body[:500])
            elif u.endswith("robots.txt"):
                print(body[:1500])
            else:
                import re
                links = re.findall(r'href="([^"]+)"', body)
                print("title:", (re.search(r"<title>(.*?)</title>", body, re.S) or [None, ""])[1].strip()[:120])
                print("links sample:", [l for l in links if "course" in l.lower()][:25])
    except Exception as e:
        print(f"=== FAIL {u}: {e}")
