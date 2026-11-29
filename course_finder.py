#!/usr/bin/env python3
"""Stage 2: find new free university courses for the Avoltium learning paths.

Source: the MIT Learn public API (api.learn.mit.edu), MIT OpenCourseWare
courses only. OCW content is licensed CC BY-NC-SA 4.0 and is published for reuse
with attribution; we only link to courses and quote a short description.

Flow: fetch the most-viewed free courses per stream -> drop ones already on a
learning-path page -> check each link answers -> save the list to
data/course_candidates.json (so the next run can flag what is NEW) -> write a
private WordPress DRAFT page "Course candidates (review)" for Arun.
Nothing is ever published or added to a learning-path page automatically.

Dry run by default (writes course_review.html only). --execute updates the draft.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

os.environ.setdefault("SITE", "avoltium")
from learning_paths import PAGES  # noqa: E402

API = "https://api.learn.mit.edu/api/v1/learning_resources/"
UA = {"User-Agent": "AvoltiumCourseFinder/1.0 (+https://www.avoltium.in)"}
SLUG, TITLE = "course-candidates-review", "Course candidates (private review draft)"
STATE = "data/course_candidates.json"
PER_STREAM = 12
AI_WORDS = re.compile(r"machine learning|deep learning|artificial intelligence|neural|data science|\bAI\b|robot", re.I)

# stream -> (MIT department ids, which Avoltium page it would feed)
STREAMS = {
    "Mechanical Engineering": (["2", "3"], "mechanical-engineering-learning-path"),
    "Aerospace Engineering": (["16"], "(new Aerospace page)"),
    "Civil and Environmental Engineering": (["1"], "(new Civil page)"),
    "Computer Science and Electrical Engineering": (["6"], "(new CS / Electrical pages)"),
    "AI for Engineers": (["6"], "ai-for-engineers-learning-path"),
}


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def norm(u):
    p = urllib.parse.urlsplit(u)
    return p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")


def known_urls():
    return {norm(c[2]) for pg in PAGES.values() for _, cs in pg["path"] for c in cs}


def alive(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def level_of(x):
    codes = {(l.get("code") or "") for r in (x.get("runs") or []) for l in (r.get("level") or [])}
    t = x["title"].lower()
    if t.startswith(("introduction", "intro ", "fundamentals")) or "noncredit" in codes:
        return "Beginner"
    if "undergraduate" in codes:
        return "Intermediate"
    if "graduate" in codes:
        return "Advanced"
    return "Check level"


def first_sentence(text, n=190):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()
    m = re.match(r"(.{40,%d}?[.!?])(\s|$)" % n, text)
    out = m.group(1) if m else text[:n].rsplit(" ", 1)[0] + "…"
    return out


def fetch(depts):
    rows = {}
    for d in depts:
        data = get(API + "?" + urllib.parse.urlencode({
            "offered_by": "ocw", "resource_type": "course", "department": d, "sortby": "-views", "limit": 40}))
        for x in data["results"]:
            if x.get("free") and x.get("published", True) and x.get("url"):
                rows[x["url"]] = x
    return sorted(rows.values(), key=lambda x: -(x.get("views") or 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    have = known_urls()
    try:
        prev = json.load(open(STATE))
    except Exception:
        prev = {}
    out, new_state = {}, {}
    for stream, (depts, feeds) in STREAMS.items():
        items = fetch(depts)
        if stream == "AI for Engineers":
            items = [x for x in items if AI_WORDS.search(x["title"])]
        keep = []
        for x in items:
            if norm(x["url"]) in have or any(norm(x["url"]) == norm(k) for s2 in out.values() for k in [c["url"] for c in s2]):
                continue
            if len(keep) >= PER_STREAM:
                break
            if not alive(x["url"]):
                print("skip (link did not answer):", x["url"])
                continue
            keep.append({"title": x["title"], "url": x["url"], "level": level_of(x), "views": x.get("views"),
                         "blurb": first_sentence(x.get("description")), "new": x["url"] not in prev.get(stream, [])})
        out[stream] = keep
        new_state[stream] = [c["url"] for c in keep]
        print(f"{stream}: {len(keep)} candidates ({sum(c['new'] for c in keep)} new)")
    os.makedirs("data", exist_ok=True)
    json.dump(new_state, open(STATE, "w"), indent=1)

    from legal_pages import CSS, C  # shared page styling (no blue; Avoltium green)
    css = CSS.replace("ACCENT", C["accent"]).replace("SOFT", C["soft"])
    body = []
    for stream, items in out.items():
        body.append(f'<h2>{html.escape(stream)}</h2>')
        if not items:
            body.append("<p>No new candidates.</p>")
        for c in items:
            badge = " <strong>NEW</strong>" if c["new"] else ""
            body.append(
                f'<div class="lp-box"><h3><a href="{html.escape(c["url"])}" target="_blank" rel="noopener noreferrer">{html.escape(c["title"])}</a>{badge}</h3>'
                f'<p><strong>Suggested level: {c["level"]}</strong> · {c["views"]} views on OCW · Free, no certificate</p>'
                f'<p>{html.escape(c["blurb"])}</p></div>')
    page = (f'<style>{css}</style><div class="lp"><header class="lp-hero"><div><p class="lp-kicker">Avoltium · Private review</p>'
            f'<h1>{html.escape(TITLE)}</h1></div></header><div class="lp-summary"><p>New free MIT OpenCourseWare courses found '
            'this week that are not yet on a learning-path page. This is a DRAFT for your review only and is never published. '
            'Tell Claude which ones to add and at which level. Source: MIT OpenCourseWare, CC BY-NC-SA 4.0.</p></div>'
            + "".join(body) + "</div>")
    with open("course_review.html", "w", encoding="utf-8") as fh:
        fh.write(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><body style='margin:0;padding:16px'>{page}</body>")
    if not args.execute:
        print("Dry run: nothing changed on the site.")
        return 0
    from legal_pages import wp
    ex = wp("GET", "pages", params={"slug": SLUG, "status": "publish,draft,private,pending", "context": "edit", "_fields": "id,status"})
    if ex and ex[0]["status"] == "publish":
        print("Review page is published; refusing to touch it.")
        return 1
    r = (wp("POST", f"pages/{ex[0]['id']}", {"title": TITLE, "content": page, "status": "draft"}) if ex
         else wp("POST", "pages", {"title": TITLE, "slug": SLUG, "content": page, "status": "draft"}))
    print(f"review draft saved: id={r.get('id')} status={r.get('status')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
