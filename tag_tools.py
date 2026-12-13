#!/usr/bin/env python3
"""File existing posts under the Tools & Standards subjects and tag each tool.

Arun (12 Dec 2026): add the "Tools, standards and methods" on his profile as
categories / subjects for Avoltium content. tools_subjects.py holds the
structure and the matching rules; this applies them to the posts already
published.

Dry run by default: prints the plan and writes tag_tools_plan.md; changes
nothing. --execute creates the categories and tags, then ADDS them to the
posts that match (nothing is removed). The posts' previous category and tag
lists are saved to tag_tools_backup.json first, so the change can be undone.
"""
from __future__ import annotations

import argparse
import html
import json
import sys

import tools_subjects
import wp_categories
from backfill_images import POSTS_READ, POSTS_WRITE, WP_URL, session


def all_posts(s) -> list[dict]:
    posts, page = [], 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": 50, "page": page, "status": "publish",
                                      "_fields": "id,title,content,categories,tags,link"}, timeout=90)
        if r.status_code != 200 or not r.json():
            break
        posts += r.json()
        if len(r.json()) < 50:
            break
        page += 1
    return posts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    s = session()
    posts = all_posts(s)
    print(f"{len(posts)} published posts read.")
    plan = []
    by_subject: dict[str, int] = {}
    for p in posts:
        title = html.unescape(p["title"]["rendered"])
        cats, tags = tools_subjects.subjects_for(title, p["content"]["rendered"])
        if tags:
            plan.append((p, cats, tags))
            for t in tags:
                by_subject[t] = by_subject.get(t, 0) + 1
    lines = ["# Tools & Standards: plan", "", f"{len(plan)} of {len(posts)} posts get a subject.", "",
             "| Tool | Posts |", "|---|---|"]
    lines += [f"| {t} | {n} |" for t, n in sorted(by_subject.items(), key=lambda x: -x[1])]
    lines += ["", "| Post | Subjects (categories) | Tags |", "|---|---|---|"]
    for p, cats, tags in plan:
        lines.append(f"| [{html.unescape(p['title']['rendered'])}]({p['link']}) | {', '.join(cats)} | {', '.join(tags)} |")
    with open("tag_tools_plan.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:8 + len(by_subject)]))
    if not args.execute:
        print("\nDry run: nothing changed. Run with --execute to apply.")
        return 0

    tools_subjects.register(wp_categories, WP_URL, s.auth, session=s)
    # Create every category and tag up front, so each subject has its page even before posts arrive.
    wp_categories.resolve(list(tools_subjects.CATEGORIES), WP_URL, s.auth, session=s)
    tools_subjects.tag_ids([t[0] for t in tools_subjects.TOOLS], WP_URL, s.auth, session=s)
    backup, changed, failed = {}, 0, 0
    for p, cats, tags in plan:
        new_cats = list(dict.fromkeys(p["categories"] + wp_categories.resolve(cats, WP_URL, s.auth, session=s)))
        new_tags = list(dict.fromkeys(p["tags"] + tools_subjects.tag_ids(tags, WP_URL, s.auth, session=s)))
        if new_cats == p["categories"] and new_tags == p["tags"]:
            continue
        backup[p["id"]] = {"categories": p["categories"], "tags": p["tags"]}
        r = s.post(f"{POSTS_WRITE}/{p['id']}", json={"categories": new_cats, "tags": new_tags}, timeout=60)
        if r.status_code == 200:
            changed += 1
        else:
            failed += 1
            print(f"  post {p['id']}: HTTP {r.status_code} {r.text[:160]}")
    with open("tag_tools_backup.json", "w", encoding="utf-8") as fh:
        json.dump(backup, fh, indent=1)
    print(f"\n{changed} posts updated, {failed} failed. Previous lists in tag_tools_backup.json.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
