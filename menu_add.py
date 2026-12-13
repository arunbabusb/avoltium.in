#!/usr/bin/env python3
"""Add ONE item to the live menu without touching anything else.

Default: "Learning Paths" (the /learning-paths/ page) as a child of "Learn",
right after "Fundamentals". Options add any page or category instead, e.g.
  --parent "Technical Guides" --label "Tools & Standards"
  --after "Testing & Quality" --category tools-standards
Safe to re-run: skips if the label is already there. Dry run by default;
--execute makes the change. Saves the menu to menu_backup.json first.
"""
from __future__ import annotations

import argparse
import html
import json
import sys

from update_menu import READ, WRITE, get_json, session

PARENT, LABEL, SLUG, AFTER = "Learn", "Learning Paths", "learning-paths", "Fundamentals"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--parent", default=PARENT)
    ap.add_argument("--label", default=LABEL)
    ap.add_argument("--after", default=AFTER, help="sibling to place it after")
    ap.add_argument("--page", default="", help="page slug (default: learning-paths)")
    ap.add_argument("--category", default="", help="category slug, instead of a page")
    args = ap.parse_args()
    parent_label, label, after_label = args.parent, args.label, args.after
    page_slug = args.page or ("" if args.category else SLUG)
    from site_lock import blocked
    if blocked(args.execute, "the menu"):
        return 1
    s = session()
    menus = get_json(s, f"{READ}/menus", per_page=50) or []
    sizes = {m["id"]: len(get_json(s, f"{READ}/menu-items", menus=m["id"], per_page=100) or []) for m in menus}
    menu_id = max(sizes, key=sizes.get)
    items = get_json(s, f"{READ}/menu-items", menus=menu_id, per_page=100) or []
    with open("menu_backup.json", "w", encoding="utf-8") as fh:
        json.dump(items, fh)
    title = lambda it: html.unescape(it["title"]["rendered"]).strip()  # noqa: E731
    parent = next((i for i in items if title(i) == parent_label and not i.get("parent")), None)
    if not parent:
        print(f"No top-level '{parent_label}' item in menu {menu_id}; nothing changed.")
        return 1
    if any(title(i) == label for i in items):
        print(f"'{label}' is already in the menu; nothing to do.")
        return 0
    if args.category:
        found = get_json(s, f"{READ}/categories", slug=args.category, _fields="id,slug") or []
        target = {"type": "taxonomy", "object": "category"}
        what = f"category '{args.category}'"
    else:
        found = get_json(s, f"{READ}/pages", slug=page_slug, status="publish", _fields="id,slug") or []
        target = {"type": "post_type", "object": "page"}
        what = f"page /{page_slug}/"
    if not found:
        print(f"{what} not found; nothing changed.")
        return 1
    kids = sorted((i for i in items if i.get("parent") == parent["id"]), key=lambda i: i["menu_order"])
    after = next((k for k in kids if title(k) == after_label), kids[-1] if kids else parent)
    order = after["menu_order"] + 1
    print(f"Menu {menu_id}: add '{label}' ({what}) under '{parent_label}' at position {order} (after '{title(after)}').")
    if not args.execute:
        print("Dry run: nothing changed.")
        return 0
    # Make room: shift later siblings/items down by one so the order stays clean.
    for it in items:
        if it["menu_order"] >= order:
            s.post(f"{WRITE}/menu-items/{it['id']}", json={"menu_order": it["menu_order"] + 1}, timeout=45)
    r = s.post(f"{WRITE}/menu-items", json=dict({
        "title": label, "menus": menu_id, "status": "publish", "parent": parent["id"], "menu_order": order,
        "object_id": found[0]["id"]}, **target), timeout=45)
    print(f"added: HTTP {r.status_code}")
    return 0 if r.status_code in (200, 201) else 1


if __name__ == "__main__":
    sys.exit(main())
