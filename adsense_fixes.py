#!/usr/bin/env python3
"""Small AdSense clean-ups found by tools/adsense_audit.py (22 Nov 2026).

  * The Newspaper theme's demo pages (Checkout, My account, Login/Register)
    are public with no content; Google's reviewers count empty pages as
    low-value. They go to Draft (nothing links to them; undo with --restore).
  * /calculators/ is a 64-word list: each calculator gets a short plain-English
    description of what it works out and what you type in.
  * /contact-us/ gets a "which page for what" list (corrections, copyright,
    grievance, privacy) so readers reach the right place.

Dry run by default: prints the plan and each calculator's input labels.
--execute saves the current status and content of every page it touches to
adsense_fixes_backup.json (also printed to the log) before changing anything.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys

from backfill_images import WP_URL, session

READ = f"{WP_URL}/wp-json/wp/v2/pages"
WRITE = f"{WP_URL}/?rest_route=/wp/v2/pages"
DEMO = {250: "tds-checkout", 251: "tds-my-account", 252: "tds-login-register"}
CALC_SLUGS = ("lcoh-calculator", "electrolyzer-calculator", "water-consumption-treatment-calculator")

CONTACT_ADDITION = """
<h2>Which page for what</h2>
<ul>
<li>Found a mistake in an article? See <a href="/corrections/">Corrections and complaints</a>.</li>
<li>Think we used your text or picture without permission? See the <a href="/copyright-policy/">Copyright and Takedown Policy</a>.</li>
<li>A complaint under India's IT Rules 2021? Write to the <a href="/grievance-officer/">Grievance Officer</a>.</li>
<li>Questions about your data or cookies? See the <a href="/privacy-policy/">Privacy Policy</a> and <a href="/cookie-policy/">Cookie Policy</a>.</li>
<li>Consulting work on pumps, valves, water treatment, hydrogen or AI? See <a href="/consulting/">Consulting</a>.</li>
</ul>
<!-- av-contact-guide -->"""


def labels(raw: str) -> list[str]:
    found = re.findall(r"<label[^>]*>(.*?)</label>", raw, re.S | re.I)
    found += re.findall(r'placeholder="([^"]+)"', raw)
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in found][:25]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--restore", action="store_true", help="put the demo pages back to their saved status")
    ap.add_argument("--calculators-html", default="", help="file with the new /calculators/ body")
    args = ap.parse_args()
    s = session()

    def page(slug=None, pid=None):
        if pid:
            r = s.get(f"{READ}/{pid}", params={"context": "edit", "_fields": "id,slug,status,content,title"}, timeout=60)
            return r.json() if r.status_code == 200 else None
        r = s.get(READ, params={"slug": slug, "context": "edit", "status": "publish,draft,private",
                                "_fields": "id,slug,status,content,title"}, timeout=60)
        rows = r.json() if r.status_code == 200 else []
        return rows[0] if rows else None

    if args.restore:
        saved = json.load(open("adsense_fixes_backup.json"))
        for pid, row in saved.items():
            r = s.post(f"{WRITE}/{pid}", json={"status": row["status"], "content": row["content"]}, timeout=60)
            print(f"restore {pid}: HTTP {r.status_code}")
        return 0

    backup, plan = {}, []
    for pid, slug in DEMO.items():
        p = page(pid=pid)
        if not p:
            print(f"demo page {pid} /{slug}/ not found"); continue
        print(f"demo page {pid} /{p['slug']}/ status={p['status']} words={len(p['content']['raw'].split())}")
        if p["status"] == "publish":
            plan.append((pid, {"status": "draft"}, f"/{p['slug']}/ -> draft"))
            backup[pid] = {"status": p["status"], "content": p["content"]["raw"]}

    for slug in CALC_SLUGS:
        p = page(slug)
        print(f"\n/{slug}/ inputs:", labels(p["content"]["raw"]) if p else "not found")

    calc = page("calculators")
    if calc and args.calculators_html:
        body = open(args.calculators_html, encoding="utf-8").read()
        backup[calc["id"]] = {"status": calc["status"], "content": calc["content"]["raw"]}
        plan.append((calc["id"], {"content": body}, f"/calculators/ body -> {len(body.split())} words"))

    contact = page("contact-us")
    if contact and "av-contact-guide" not in contact["content"]["raw"]:
        backup[contact["id"]] = {"status": contact["status"], "content": contact["content"]["raw"]}
        plan.append((contact["id"], {"content": contact["content"]["raw"] + CONTACT_ADDITION},
                     "/contact-us/ + which-page-for-what list"))

    print("\nPLAN:")
    for _, _, what in plan:
        print("  ", what)
    if not args.execute:
        print("Dry run: nothing changed.")
        return 0
    with open("adsense_fixes_backup.json", "w", encoding="utf-8") as fh:
        json.dump(backup, fh)
    print("BACKUP " + json.dumps(backup)[:4000])
    bad = 0
    for pid, payload, what in plan:
        r = s.post(f"{WRITE}/{pid}", json=payload, timeout=60)
        print(f"  {what}: HTTP {r.status_code}")
        bad += r.status_code != 200
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
