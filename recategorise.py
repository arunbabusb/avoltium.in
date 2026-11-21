#!/usr/bin/env python3
"""File every post under one content type and one subject.

Arun (21 Nov 2026): "categorise the articles correctly, like info and news
separately and learning topics separately, as per the competitors' websites".
The trade sites split two ways, and so does this:

  * content type, like Valve Magazine (News / Valve Fundamentals / ...),
    Hydrogen Fuel News (News / Briefings / Insights) and Processing
    (Industry News / eHandbooks):  News, Guides, Learn, Analysis;
  * subject, like Processing's sections (Pumps, Motors & Drives / Valves &
    Actuators / Industrial Water): Hydrogen, Pumps, Valves, Water Treatment,
    Design & Manufacturing, Testing & Quality, Supply Chain, AI.

Existing category archives keep working: Pumps and Valves become children of
Pumps & Valves, and the engineering subjects sit under Engineering, so a
parent archive still lists the same posts. AI News and AI Courses are kept on
the posts that have them.

Dry run by default: prints the plan (and writes recategorise_plan.md);
creates nothing. --execute creates the missing categories and updates posts,
saving the old category lists to recategorise_backup.json first.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys

import article_sources
import wp_categories
from backfill_images import POSTS_READ, POSTS_WRITE, WP_URL, session

TYPES = {
    "news": ("News", 0, "Industry news and weekly briefings for engineers."),
    "guides": ("Guides", 0, "In-depth, practical engineering guides."),
    "learn": ("Learn", 0, "Courses, lessons and plain-English explainers."),
    "analysis": ("Analysis", 0, "Market, policy and cost analysis."),
}
SUBJECT_DEFS = {
    "pumps": ("Pumps", 29, "Pump selection, design, testing and operation."),
    "valves": ("Valves", 29, "Valve selection, design, testing and emissions."),
}
wp_categories.DEFS.update(TYPES)
wp_categories.DEFS.update(SUBJECT_DEFS)

SECTOR_TO_SUBJECT = {
    "hydrogen": "HYDROGEN", "pumps": "pumps", "valves": "valves", "emissions": "valves",
    "water": 15, "ai": 90, "manufacturing": "design-manufacturing",
    "testing": "testing-quality", "supply": "supply-chain",
}
KEEP = {"ai-news", "ai-courses"}

NEWS = re.compile(r"\b(briefing|week to|news for engineers|\d{4} update|commitments)\b", re.I)
LEARN = re.compile(r"(\blesson \d|\bexplained\b|\bwhat is\b|\bbasics\b|\bintroduction\b|"
                   r"\bhow much\b|\bfor beginners\b)", re.I)
ANALYSIS = re.compile(r"(reality check|ambitions|competitors or partners|learning curve|"
                      r"outsized risk|conversion penalty|sensitivity|state policies|offtake|"
                      r"\bfid\b|\bmission\b|\bcost(ly)?\b.*\breal)", re.I)


def content_type(title: str, slugs: set) -> str:
    if slugs & {"ai-news", "pvw-news", "hydrogen-news", "news"} or NEWS.search(title):
        return "news"
    if "ai-courses" in slugs or LEARN.search(title):
        return "learn"
    if ANALYSIS.search(title):
        return "analysis"
    return "guides"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    s = session()

    cats = s.get(f"{WP_URL}/wp-json/wp/v2/categories",
                 params={"per_page": 100, "_fields": "id,name,slug,parent,count"}, timeout=60).json()
    by_id = {c["id"]: c for c in cats}
    by_slug = {c["slug"]: c for c in cats}
    print("Current categories:")
    for c in sorted(cats, key=lambda c: (c["parent"], c["id"])):
        print(f"  {c['id']:>4} {html.unescape(c['name'])} ({c['slug']}) parent={c['parent']} posts={c['count']}")
    hydro = max((c for c in cats if "hydrogen" in c["slug"] and c["parent"] == 0),
                key=lambda c: c["count"], default=None)
    SECTOR_TO_SUBJECT["hydrogen"] = hydro["id"] if hydro else "hydrogen"

    posts, page = [], 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": 100, "page": page, "status": "publish",
                                      "_fields": "id,title,categories"}, timeout=60)
        if r.status_code != 200 or not r.json():
            break
        posts += r.json()
        if len(r.json()) < 100:
            break
        page += 1

    def label(ref) -> str:
        if isinstance(ref, int):
            return html.unescape(by_id.get(ref, {}).get("name", str(ref)))
        c = by_slug.get(ref)
        return html.unescape(c["name"]) if c else wp_categories.DEFS.get(ref, (ref,))[0] + " (new)"

    plan, rows = [], ["| Post | Type | Subject | Was |", "|---|---|---|---|"]
    for p in posts:
        title = html.unescape(p["title"]["rendered"])
        slugs = {by_id[c]["slug"] for c in p["categories"] if c in by_id}
        kind = content_type(title, slugs)
        subject = SECTOR_TO_SUBJECT[article_sources.sector_for(title, "course" if "ai-courses" in slugs else "")]
        keep = [by_slug[k]["id"] for k in KEEP if k in slugs and k in by_slug]
        plan.append((p, kind, subject, keep))
        rows.append(f"| {title[:70]} | {label(kind)} | {label(subject)} | "
                    f"{', '.join(label(c) for c in p['categories'])} |")
    print("\n".join(rows))
    with open("recategorise_plan.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    if not args.execute:
        print(f"\nDry run: {len(plan)} posts planned; nothing changed.")
        return 0

    auth = s.auth
    backup, changed = {}, 0
    for p, kind, subject, keep in plan:
        ids = wp_categories.resolve([kind, subject] + keep, WP_URL, auth, session=s)
        if sorted(ids) == sorted(p["categories"]):
            continue
        backup[p["id"]] = p["categories"]
        w = s.post(f"{POSTS_WRITE}/{p['id']}", json={"categories": ids}, timeout=60)
        changed += w.status_code == 200
        if w.status_code != 200:
            print(f"  [{p['id']}] update failed: HTTP {w.status_code}")
    with open("recategorise_backup.json", "w", encoding="utf-8") as fh:
        json.dump(backup, fh)
    print(f"Updated {changed} posts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
