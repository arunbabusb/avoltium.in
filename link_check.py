#!/usr/bin/env python3
"""Weekly link check for the Avoltium learning-path pages.

Reads every course URL from learning_paths.PAGES (the source of truth) and
tests it. Results:
  ok          2xx, same place
  moved       redirected to a different address (review; the page still works)
  dead        404/410 or the host does not answer (needs fixing)
  unverified  403/429/5xx/timeouts: big course sites often block scripts, so
              this is NOT counted as dead
Writes link_report.md and link_report.json. Exit code 1 only when a link is dead.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

os.environ.setdefault("SITE", "avoltium")
from learning_paths import PAGES  # noqa: E402

UA = "Mozilla/5.0 (compatible; AvoltiumLinkCheck/1.0; +https://www.avoltium.in)"


def norm(u):
    p = urllib.parse.urlsplit(u)
    return (p.netloc.lower().removeprefix("www."), p.path.rstrip("/"))


def check(url):
    last = ""
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
            with urllib.request.urlopen(req, timeout=30) as r:
                final = r.geturl()
                r.read(2048)
                if norm(final) != norm(url):
                    return "moved", f"{r.status} -> {final}"
                return "ok", str(r.status)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return "dead", str(e.code)
            last = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            reason = str(e.reason)
            if "Name or service not known" in reason or "getaddrinfo" in reason:
                return "dead", "host not found"
            last = reason[:80]
        except Exception as e:  # timeouts and the like
            last = type(e).__name__
        time.sleep(3)
    return "unverified", last


def main():
    rows = []
    for slug, pg in PAGES.items():
        for level, courses in pg["path"]:
            for c in courses:
                state, detail = check(c[2])
                rows.append({"page": slug, "title": c[0], "url": c[2], "state": state, "detail": detail})
                print(f"{state:10} {detail:40} {c[2]}")
                time.sleep(1)
    counts = {k: sum(r["state"] == k for r in rows) for k in ("ok", "moved", "dead", "unverified")}
    with open("link_report.json", "w") as fh:
        json.dump({"counts": counts, "rows": rows}, fh, indent=1)
    lines = [f"# Learning path link check\n", f"{counts}\n"]
    for r in rows:
        if r["state"] != "ok":
            lines.append(f"- **{r['state']}** {r['title']} ({r['page']}): {r['url']} - {r['detail']}")
    with open("link_report.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(counts)
    return 1 if counts["dead"] else 0


if __name__ == "__main__":
    sys.exit(main())
