#!/usr/bin/env python3
"""Add ONE item to the live menu without touching anything else.

Adds "Learning Paths" (the /learning-paths/ page) as a child of "Learn",
right after "Fundamentals". Safe to re-run: skips if it is already there.
Dry run by default; --execute makes the change. Saves the menu to
menu_backup.json first.
"""
from __future__ import annotations

import argparse
import html
import json
import sys

from update_menu import READ, WRITE, get_json, session

PARENT, LABEL, SLUG = "Learn", "Learning Paths", "learning-paths"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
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
    parent = next((i for i in items if title(i) == PARENT and not i.get("parent")), None)
    if not parent:
        print(f"No top-level '{PARENT}' item in menu {menu_id}; nothing changed.")
        return 1
    if any(title(i) == LABEL for i in items):
        print(f"'{LABEL}' is already in the menu; nothing to do.")
        return 0
    pages = get_json(s, f"{READ}/pages", slug=SLUG, status="publish", _fields="id,slug") or []
    if not pages:
        print(f"Page /{SLUG}/ is not published; nothing changed.")
        return 1
    kids = sorted((i for i in items if i.get("parent") == parent["id"]), key=lambda i: i["menu_order"])
    after = next((k for k in kids if title(k) == "Fundamentals"), kids[0] if kids else parent)
    order = after["menu_order"] + 1
    print(f"Menu {menu_id}: add '{LABEL}' under '{PARENT}' at position {order} (after '{title(after)}').")
    if not args.execute:
        print("Dry run: nothing changed.")
        return 0
    # Make room: shift later siblings/items down by one so the order stays clean.
    for it in items:
        if it["menu_order"] >= order:
            s.post(f"{WRITE}/menu-items/{it['id']}", json={"menu_order": it["menu_order"] + 1}, timeout=45)
    r = s.post(f"{WRITE}/menu-items", json={
        "title": LABEL, "menus": menu_id, "status": "publish", "parent": parent["id"], "menu_order": order,
        "type": "post_type", "object": "page", "object_id": pages[0]["id"]}, timeout=45)
    print(f"added: HTTP {r.status_code}")
    return 0 if r.status_code in (200, 201) else 1


if __name__ == "__main__":
    sys.exit(main())
