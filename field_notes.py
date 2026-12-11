#!/usr/bin/env python3
"""Weekly "From the field" draft: a frame for Arun's own experience (11 Dec 2026).

Google's guidance for AI search (updated 2 Dec 2026) favours first-hand,
original content over pages that restate what is already online. Arun has
15+ years on pumps, valves, water treatment and electrolyser balance of plant,
so the strongest articles avoltium.in can publish are his own field stories.

Each Saturday this saves ONE draft (never a published post) with:
  * a short plain-English background on the theme, written by Gemini with
    sources or [CHECK] marks, so Arun does not start from a blank page;
  * empty sections with guiding questions for his own story: the situation,
    what went wrong, how the cause was found, what fixed it, what he would
    tell another engineer.
The AI never writes the story itself. qc_check blocks publishing while any
guiding question or [CHECK] mark is left in.

    python field_notes.py            # save this week's draft
    python field_notes.py --dry-run  # print it, save nothing
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import re
import sys

import requests

import resilient

WP_URL = os.environ.get("WP_URL", "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ.get("WP_USERNAME", ""), os.environ.get("WP_APP_PASSWORD", ""))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Themes from Arun's own fields (profile on the About page). Rotated by ISO week.
THEMES = [
    ("pumps", "A centrifugal pump that would not reach its duty point after commissioning"),
    ("pumps", "A lobe pump losing flow on a viscous product"),
    ("pumps", "An air-operated diaphragm (AODD) pump whose diaphragms failed early"),
    ("pumps", "A gear pump that wore out faster than expected"),
    ("pumps", "Cavitation noise that turned out to have a different cause"),
    ("valves", "A relief valve that chattered in service"),
    ("valves", "A gate or globe valve that failed its seat leakage test"),
    ("valves", "A valve packing leak that kept coming back"),
    ("water", "An RO or EDI unit whose output water quality drifted"),
    ("water", "Feedwater contamination that shortened equipment life"),
    ("hydrogen", "A balance-of-plant problem found during electrolyser commissioning"),
    ("hydrogen", "A lye or water circulation loop that did not behave as designed"),
    ("design", "A design or datasheet mistake that cost time or money"),
    ("design", "A supplier test (FAT) that caught a problem before shipping"),
]

QUESTIONS = [
    ("The situation", "Where was this, roughly (industry, type of plant, size)? What was the equipment meant to do? "
                      "Keep client names out."),
    ("What went wrong", "What did people see or measure first? When did it start, and how bad was it?"),
    ("How we found the cause", "What did you check, in what order, and what ruled each idea out? "
                               "Which measurement or test gave the answer?"),
    ("What fixed it", "What was changed, and what did it cost in time or money? Did the fix hold?"),
    ("What I'd tell another engineer", "One or two lessons a reader can use on their own plant tomorrow."),
]


def theme_for(day: dt.date) -> tuple[str, str]:
    return THEMES[day.isocalendar()[1] % len(THEMES)]


def background_prompt(theme: str) -> str:
    return f"""Write about 300 words of plain-English technical background for an engineering article on:
"{theme}".

Readers are practising engineers and students. Explain how this problem usually happens: the two or three
most common causes and the checks an engineer makes, in short sentences (under 20 words) and short paragraphs.
Use one everyday comparison for the hardest idea.

Rules:
- Do NOT write a story, a case study, a client, a project or "in my experience". The author adds his own story.
- Every figure a reader would rely on names its source in brackets (a standard by number, or a well-known
  textbook). If you are not sure of a source, write [CHECK] after the figure. Never invent a source.
- Output raw HTML only: <p>, <ul>, <li>, <strong>. No headings, no code fences, no styles.
"""


def build_draft(theme: str, background: str) -> str:
    e = html.escape
    background = re.sub(r"```(?:html)?", "", background or "").strip()
    background = background.replace("[CHECK]", '<mark class="avt-check" style="background-color: #fff3a3;">'
                                               "[CHECK: confirm the source]</mark>")
    parts = [
        '<div class="avt-editor-note" style="background-color: #fff8e1; border: 2px dashed #b8860b; '
        'padding: 14px 18px; margin-bottom: 20px;">'
        "<p><strong>Note for Arun (delete this box before publishing)</strong></p>"
        f"<p>This week's From the field theme: <strong>{e(theme)}</strong>. If you have a different story "
        "from your own work, use that instead and change the title.</p>"
        "<p>Answer each highlighted question in your own words, 600 to 900 words in all. Add one photo or "
        "sketch you are allowed to share. Keep client names and anything confidential out. The background "
        "section was drafted by AI: check its highlighted figures or delete them.</p></div>",
        "<h2>Background: how this usually happens</h2>",
        background or "<p>[Arun: two or three sentences on why this problem is common.]</p>",
    ]
    for heading, prompt in QUESTIONS:
        parts.append(f"<h2>{e(heading)}</h2>")
        parts.append('<p class="avt-field-slot avt-check" style="background-color: #fff3a3; padding: 6px;">'
                     f"[Arun: {e(prompt)}]</p>")
    parts.append("<p>Facing a similar problem on your plant? Avoltium helps engineering teams find root causes "
                 "and fix them. Get in touch through the Consulting page.</p>")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    _, theme = theme_for(dt.date.today())
    title = f"From the field: {theme}"
    print(f"Theme: {theme}", flush=True)

    if not args.dry_run:
        r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts", auth=AUTH, timeout=60,
                         params={"status": "draft,publish", "search": "From the field", "per_page": 50,
                                 "_fields": "id,title,status"})
        r.raise_for_status()
        for p in r.json():
            if html.unescape(p["title"].get("rendered", "")).strip().lower() == title.lower():
                print(f"A draft for this theme already exists (post {p['id']}, {p['status']}); nothing to do.")
                return 0

    background, model = (None, None)
    if GEMINI_API_KEY:
        background, model = resilient.generate_text(
            GEMINI_API_KEY, background_prompt(theme), timeout=180,
            omniroute_base_url=os.environ.get("OMNIROUTE_BASE_URL") or None,
            omniroute_api_key=os.environ.get("OMNIROUTE_API_KEY") or None)
    print(f"Background: {'written by ' + str(model) if background else 'left for Arun (no model answered)'}", flush=True)
    body = build_draft(theme, background or "")

    if args.dry_run:
        print(body)
        return 0
    r = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", auth=AUTH, timeout=60,
                      json={"title": title, "content": body, "status": "draft", "categories": [59]})
    if r.status_code != 201:
        print(f"ERROR: WordPress answered {r.status_code}: {r.text[:300]}")
        return 1
    print(f"Saved as DRAFT: post {r.json()['id']} '{title}'. Nothing was published.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
