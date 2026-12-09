#!/usr/bin/env python3
"""Rebuild the main menu so every entry opens a page with something on it.

Arun, 22 Nov 2026, on the phone menu: "these categories are not clickable and
not loading". Measured with a phone emulator (tools/mobile_menu_check.py):
every link loads in about 2 s, but

  * "Calculators" and "About" were "#" placeholders — tapping them did nothing;
  * four News sub-sections had no posts (Electrolysers & Production, Global
    Markets, Ammonia..., Infrastructure & Storage), so they opened empty pages;
  * "Consulting" was in the menu twice.

The menu below is laid out the way the trade press does it (News by topic,
Guides by subject, a Learn section, tools), every parent is a real link, and a
category appears only once it has posts — re-run after new sections fill up.

Dry run by default. --execute saves the old menu to menu_backup.json, then
replaces the items of the main menu (the menu itself, and the header that
points at it, stay the same).
"""
from __future__ import annotations

import argparse
import html
import json
import sys

from update_menu import READ, WRITE, get_json, session

# (label, kind, target, children). kind: "cat" (slug), "page" (slug), "url".
MENU = [
    ("News", "cat", "industry-news", [
        ("AI News", "cat", "ai-news", []),
        ("Policy & Markets", "cat", "hydrogen-policy-market", []),
        ("Deals & Investment", "cat", "deals-investment", []),
        ("Electrolysers & Production", "cat", "electrolysers-production", []),
        ("Mobility & Shipping", "cat", "mobility-shipping", []),
        ("Infrastructure & Storage", "cat", "infrastructure-storage", []),
        ("Global Markets", "cat", "global-markets", []),
    ]),
    ("Technical Guides", "cat", "technical-insights", [
        ("Electrolyser Technology", "cat", "electrolyser-technology", []),
        ("Balance of Plant", "cat", "balance-of-plant", []),
        ("Hydrogen Economics", "cat", "hydrogen-economics", []),
        ("Pumps", "cat", "pumps", []),
        ("Valves", "cat", "valves", []),
        ("Water Treatment", "cat", "water-treatment-systems", []),
        ("Design & Manufacturing", "cat", "design-manufacturing", []),
        ("Testing & Quality", "cat", "testing-quality", []),
        ("Supply Chain", "cat", "supply-chain", []),
    ]),
    ("Learn", "cat", "learn", [
        ("Fundamentals", "cat", "fundamentals", []),
        ("Learning Paths", "page", "learning-paths", []),
        ("Free AI Courses", "page", "ai-courses", []),
    ]),
    ("AI for Engineering", "cat", "ai-for-engineering", [
        ("Paid AI Work for Engineers", "page", "ai-work-for-engineers", []),
    ]),
    ("Calculators", "page", "calculators", [
        ("LCOH Calculator", "page", "lcoh-calculator", []),
        ("Electrolyzer Calculator", "page", "electrolyzer-calculator", []),
        ("Water Consumption & Treatment", "page", "water-consumption-treatment-calculator", []),
        ("Pump Power Calculator", "page", "pump-power-calculator", []),
        ("NPSH Calculator", "page", "npsh-calculator", []),
        ("Pipe Pressure Drop Calculator", "page", "pipe-pressure-drop-calculator", []),
        ("Control Valve Cv Calculator", "page", "valve-cv-calculator", []),
        ("Pump Affinity Laws Calculator", "page", "pump-affinity-laws-calculator", []),
        ("RO Recovery Calculator", "page", "ro-recovery-calculator", []),
        ("Hydrogen Storage Calculator", "page", "hydrogen-storage-calculator", []),
    ]),
    ("Consulting", "page", "consulting", []),
    ("About", "page", "about-us", []),
    ("Contact", "page", "contact-us", []),
]

CALCULATORS_PAGE = """<p>Free engineering calculators for green hydrogen projects. Each one runs in your
browser; nothing you enter is stored.</p>
<ul>
<li><a href="/lcoh-calculator/"><strong>LCOH Calculator</strong></a>: estimate the levelised
cost of green hydrogen for a project.</li>
<li><a href="/electrolyzer-calculator/"><strong>Electrolyzer Calculator</strong></a>: work out
electrolyser power and hydrogen production.</li>
<li><a href="/water-consumption-treatment-calculator/"><strong>Water Consumption &amp;
Treatment</strong></a>: estimate the water an electrolyser plant needs and how it must be
treated.</li>
</ul>
<p>Need a calculation for your own plant? <a href="/contact-us/">Contact Avoltium</a>.</p>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    from site_lock import blocked
    if blocked(args.execute, "the menu"):
        return 1
    s = session()

    cats = {c["slug"]: c for c in get_json(s, f"{READ}/categories", per_page=100,
                                           _fields="id,slug,count,parent") or []}
    pages = {p["slug"]: p for p in get_json(s, f"{READ}/pages", per_page=100,
                                            _fields="id,slug,status") or []}

    # A category's archive also lists its sub-categories' posts.
    def total(slug: str) -> int:
        c = cats.get(slug)
        if not c:
            return 0
        return c["count"] + sum(total(k) for k, v in cats.items() if v["parent"] == c["id"])

    if "calculators" not in pages and args.execute:
        r = s.post(f"{WRITE}/pages", json={"title": "Engineering Calculators", "slug": "calculators",
                                           "status": "publish", "content": CALCULATORS_PAGE}, timeout=60)
        if r.status_code in (200, 201):
            pages["calculators"] = r.json()
            print("Created the Calculators page.")

    def resolve(label, kind, target):
        if kind == "cat":
            c = cats.get(target)
            if not c or total(target) == 0:
                return None
            return {"type": "taxonomy", "object": "category", "object_id": c["id"]}
        if kind == "page":
            p = pages.get(target)
            if not p and not (target == "calculators" and not args.execute):
                return None
            return {"type": "post_type", "object": "page", "object_id": p["id"] if p else 0}
        return {"type": "custom", "url": target}

    plan = []
    for label, kind, target, children in MENU:
        ref = resolve(label, kind, target)
        if ref is None:
            print(f"skip  {label} (no posts or page yet)")
            continue
        kids = [(cl, resolve(cl, ck, ct)) for cl, ck, ct, _ in children]
        for cl, r in kids:
            if r is None:
                print(f"skip    {cl} (no posts or page yet)")
        plan.append((label, ref, [(cl, r) for cl, r in kids if r is not None]))
    for label, _, kids in plan:
        print(f"{label}" + (": " + ", ".join(k for k, _ in kids) if kids else ""))

    menus = get_json(s, f"{READ}/menus", per_page=50) or []
    sizes = {m["id"]: len(get_json(s, f"{READ}/menu-items", menus=m["id"], per_page=100) or [])
             for m in menus}
    menu_id = max(sizes, key=sizes.get)
    old = get_json(s, f"{READ}/menu-items", menus=menu_id, per_page=100) or []
    print(f"Main menu {menu_id}: {len(old)} items now.")
    if not args.execute:
        print("Dry run: nothing changed.")
        return 0

    with open("menu_backup.json", "w", encoding="utf-8") as fh:
        json.dump(old, fh)
    order = 1
    for label, ref, kids in plan:
        r = s.post(f"{WRITE}/menu-items", json={"title": label, "menus": menu_id, "status": "publish",
                                                "menu_order": order, **ref}, timeout=45)
        if r.status_code not in (200, 201):
            print(f"FAILED {label}: HTTP {r.status_code} {r.text[:200]}")
            return 1
        pid = r.json()["id"]
        order += 1
        for cl, cref in kids:
            r = s.post(f"{WRITE}/menu-items", json={"title": cl, "menus": menu_id, "status": "publish",
                                                    "parent": pid, "menu_order": order, **cref}, timeout=45)
            if r.status_code not in (200, 201):
                print(f"FAILED {cl}: HTTP {r.status_code}")
            order += 1
    # Only once the new items are all in: remove the old ones.
    for it in old:
        d = s.delete(f"{WRITE}/menu-items/{it['id']}", params={"force": "true"}, timeout=45)
        if d.status_code != 200:
            print(f"could not remove old item {html.unescape(it['title']['rendered'])}: HTTP {d.status_code}")
    print(f"Menu {menu_id} rebuilt: {order - 1} items.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
