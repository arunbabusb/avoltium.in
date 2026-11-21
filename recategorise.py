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

# The site already splits by content type the way the trade press does —
# Industry News (13) with topic children, like Hydrogen Insight; Technical
# Guides (59) with subject children, like Processing's sections; AI for
# Engineering (90). So this adds what is missing rather than starting over:
# a Learn section, separate Pumps and Valves, and the new engineering
# subjects. Existing categories and their URLs stay.
wp_categories.DEFS.update({
    "learn": ("Learn", 0, "Courses, lessons and plain-English explainers for engineers."),
    "fundamentals": ("Fundamentals", "learn", "Plain-English explainers of the basics."),
    "pumps": ("Pumps", 29, "Pump selection, design, testing and operation."),
    "valves": ("Valves", 29, "Valve selection, design, testing and emissions."),
})
NEWS_TREE = 13
GUIDES = 59
NEWS = re.compile(r"\b(briefing|week to|news for engineers|\d{4} update|commitments)\b", re.I)
LEARN = re.compile(r"(\blesson \d|\bexplained\b|\bwhat is\b|\bbasics\b|\bhow much\b)", re.I)
SUBJECT = {"pumps": "pumps", "valves": "valves", "emissions": "valves",
           "manufacturing": "design-manufacturing", "supply": "supply-chain",
           "testing": "testing-quality"}


def plan_for(title: str, cats: list, by_id: dict) -> tuple[list, list]:
    """(categories to add, category IDs to remove) for one post."""
    add, remove = [], []
    in_news = any(c == NEWS_TREE or by_id.get(c, {}).get("parent") == NEWS_TREE for c in cats)
    explainer = bool(LEARN.search(title)) and not NEWS.search(title)
    if explainer:
        add.append("fundamentals")
        if in_news:        # an explainer is not news: move it to the guides
            remove += [c for c in cats if c == NEWS_TREE or by_id.get(c, {}).get("parent") == NEWS_TREE]
            add.append(GUIDES)
    sector = article_sources.sector_for(title)
    hydrogen_cat = any(by_id.get(c, {}).get("slug") in ("electrolyser-technology", "balance-of-plant",
                                                         "hydrogen-economics") for c in cats)
    sub = SUBJECT.get(sector)
    # A hydrogen-specific subject (bipolar plates under Electrolyser
    # Technology) is more precise than "Design & Manufacturing"; keep it.
    if sub and not (hydrogen_cat and sub in ("design-manufacturing", "testing-quality")):
        add.append(sub)
    return add, remove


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
    posts, page = [], 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": 100, "page": page, "status": "publish",
                                      "_fields": "id,title,categories,link"}, timeout=60)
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

    plan, rows = [], ["| Post | Add | Remove |", "|---|---|---|"]
    for p in posts:
        title = html.unescape(p["title"]["rendered"])
        add, remove = plan_for(title, p["categories"], by_id)
        add = [a for a in add if not (isinstance(a, int) and a in p["categories"])
               and not (isinstance(a, str) and a in by_slug and by_slug[a]["id"] in p["categories"])]
        if add or remove:
            plan.append((p, add, remove))
            rows.append(f"| {title[:70]} | {', '.join(label(a) for a in add)} | "
                        f"{', '.join(label(r) for r in remove)} |")
    print("Permalink example:", posts[0]["link"] if posts else "-")
    print("\n".join(rows))
    with open("recategorise_plan.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    if not args.execute:
        print(f"\nDry run: {len(plan)} of {len(posts)} posts would change; nothing changed.")
        return 0

    # "fundamentals" has a slug parent; create Learn first so it can nest.
    learn = wp_categories.resolve(["learn"], WP_URL, s.auth, session=s)[0]
    wp_categories.DEFS["fundamentals"] = ("Fundamentals", learn, wp_categories.DEFS["fundamentals"][2])
    backup, changed = {}, 0
    for p, add, remove in plan:
        ids = [c for c in p["categories"] if c not in remove]
        ids = list(dict.fromkeys(ids + wp_categories.resolve(add, WP_URL, s.auth, session=s)))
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
