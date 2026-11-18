#!/usr/bin/env python3
"""Weekly Pumps, Valves and Water Treatment Briefing — one post a week.

Why weekly, and why this shape
------------------------------
AdSense rejected avoltium.in for "low-value content" while the site was
publishing a rewritten news story every day (Oct-Nov 2026); those 67 posts
were moved to Draft. Arun still wants pumps, valves and water treatment news
on the site, so this publishes it in the one form that adds value of its own:

  * one post a week, not one per story;
  * 3-5 items, each with a short summary in our own words, a "why it matters
    for engineers" note, and a link to the publisher's article;
  * every fact must come from the publisher's article text, fetched and kept
    with its URL at the moment of writing (article_source.py). A summary
    carrying a number that is not in its source is dropped, and so is one
    that copies eight or more words in a row from it.

The model returns JSON and this script builds the HTML, so links, publisher
names and dates are never written by the model.

A featured card listing the week's items is drawn by diagrams.py (no stock or
generated photo). The post goes through qc_check like any article; a failure
holds it as a draft.

Run by .github/workflows/publish_briefing.yml (Sundays). Locally:
    python publish_briefing.py --dry-run     # fetch, write, print; publish nothing
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import io
import json
import os
import re
import sys
import urllib.parse
from dataclasses import dataclass

import requests

import article_source
import diagrams
import news_sources
import qc_check
import resilient

WP_URL = os.environ.get("WP_URL", "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ.get("WP_USERNAME", ""), os.environ.get("WP_APP_PASSWORD", ""))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

CATEGORIES = [29, 15]          # Pumps & Valves, Water Treatment
MIN_ITEMS, MAX_ITEMS = 3, 5
MAX_AGE_DAYS = 7
SOURCE_CHARS = 3000            # per item, into the prompt

# Google News search feeds, global and Indian editions. Google News is used
# because it covers the trade press (Pumps & Systems, Flow Control, Valve
# World, Water World, ET Infra ...) in one place; article_source resolves each
# link to the publisher, so the post credits and links the real source.
_Q = {
    "pumps": '"industrial pumps" OR "pump manufacturer" OR "centrifugal pump" OR '
             '"slurry pump" OR "pumping station" OR "pump company"',
    "valves": '"industrial valves" OR "valve manufacturer" OR "control valve" OR '
              '"valve company" OR "valve automation"',
    "water": '"water treatment plant" OR "desalination plant" OR '
             '"wastewater treatment plant" OR "sewage treatment plant" OR '
             '"zero liquid discharge"',
}
_EDITIONS = [("en-US", "US", "US:en"), ("en-IN", "IN", "IN:en")]


def feeds() -> list[tuple[str, str, str]]:
    """(sector, feed name, URL) for every search feed."""
    out = []
    for sector, q in _Q.items():
        for hl, gl, ceid in _EDITIONS:
            url = ("https://news.google.com/rss/search?" + urllib.parse.urlencode(
                {"q": f"{q} when:{MAX_AGE_DAYS}d", "hl": hl, "gl": gl, "ceid": ceid}))
            out.append((sector, f"Google News — {sector} ({gl})", url))
    return out


# What makes an item ours, and what makes it noise. Titles only: a headline
# that does not mention the equipment is rarely about it.
_SECTOR_TERMS = {
    "pumps": re.compile(r"\bpump(s|ing)?\b", re.I),
    "valves": re.compile(r"\bvalves?\b", re.I),
    "water": re.compile(r"\b(water|wastewater|sewage|effluent|desalination|"
                        r"STP|ETP|ZLD)\b", re.I),
}
_NOISE = re.compile(
    r"\b(heat pumps?|insulin|breast pump|petrol pump|gas pump|fuel pump|"
    r"pump and dump|pump-and-dump|crypto|bitcoin|meme ?coin|share price|stocks?|"
    r"shares|multibagger|sensex|nifty|target price|dividend|"
    r"heart valve|aortic|mitral|tricuspid|valvular|patient|surgery|cardiac|"
    r"defibrillators?|AED)\b", re.I)
# Industry events worth an engineer's attention score higher than generic
# features and opinion pieces.
_SIGNAL = re.compile(
    r"\b(contract|order|awarded|wins|commission\w*|launch\w*|unveil\w*|"
    r"acquir\w*|acquisition|merger|plant|factory|facility|expan\w*|"
    r"standard|regulation|tender|project|investment|capacity|MLD|MW)\b", re.I)
# Editorial rule (editorial_standards.md §10): the former employer is not named.
_FORBIDDEN = re.compile(r"new\s*trace", re.I)


@dataclass
class Candidate:
    """A feed item with its sector and, once fetched, the publisher article."""
    item: news_sources.NewsItem
    sector: str
    url: str = ""
    text: str = ""

    def score(self) -> float:
        fresh = -min(self.item.age_hours(), MAX_AGE_DAYS * 24) / (MAX_AGE_DAYS * 24)
        return (2.0 if _SIGNAL.search(self.item.title) else 0.0) + fresh


def relevant(title: str, sector: str) -> bool:
    """Whether a headline is about our equipment and not a lookalike."""
    return bool(_SECTOR_TERMS[sector].search(title)) and not _NOISE.search(title) \
        and not _FORBIDDEN.search(title)


def gather(fetch=news_sources.fetch_feed) -> list[Candidate]:
    """Fresh, relevant, de-duplicated candidates, best first."""
    cands, kept_sigs = [], []
    for sector, name, url in feeds():
        for it in fetch(name, url):
            if it.age_hours() > MAX_AGE_DAYS * 24 or not relevant(it.title, sector):
                continue
            sig = news_sources._sig(it.title)
            if news_sources._is_duplicate(sig, kept_sigs):
                continue
            kept_sigs.append(sig)
            cands.append(Candidate(it, sector))
    cands.sort(key=lambda c: c.score(), reverse=True)
    return cands


def pick(cands: list[Candidate], resolve=article_source.resolve_google_news,
         fetch_text=article_source.fetch_article_text, want: int = MAX_ITEMS + 3) -> list[Candidate]:
    """Resolve and fetch the best candidates until `want` have article text.

    Sector-balanced: one per sector first, then the best of the rest, so a
    week heavy with water contracts still carries a pump or valve story when
    there is one.
    """
    order, seen = [], set()
    for sector in _Q:
        first = next((c for c in cands if c.sector == sector), None)
        if first:
            order.append(first)
            seen.add(id(first))
    order += [c for c in cands if id(c) not in seen]

    chosen = []
    for c in order:
        if len(chosen) >= want:
            break
        url = resolve(c.item.link)
        if not url:
            continue
        text = fetch_text(url)
        if len(text) < article_source.MIN_ARTICLE_CHARS or _FORBIDDEN.search(text):
            continue
        c.url, c.text = url, text
        chosen.append(c)
    return chosen


def build_prompt(chosen: list[Candidate]) -> str:
    """The drafting prompt: source texts in, JSON out."""
    blocks = []
    for i, c in enumerate(chosen):
        blocks.append(
            f"### ITEM {i}\nSector: {c.sector}\nHeadline: {c.item.title}\n"
            f"Publisher: {c.item.publisher}\nSource text:\n{c.text[:SOURCE_CHARS]}\n")
    return f"""You are the editor of Avoltium (avoltium.in), an independent engineering consultancy
covering pumps, valves, water treatment and green hydrogen. Readers are practising engineers,
buyers and students worldwide.

Write this week's "Pumps, Valves and Water Treatment Briefing" from the source texts below.

Return ONLY a JSON object, no code fences, in this shape:
{{"intro": "...", "items": [{{"id": 0, "heading": "...", "summary": "...", "engineer_note": "..."}}]}}

Rules:
1. Choose the {MIN_ITEMS}-{MAX_ITEMS} items most useful to engineers; skip items that are
   marketing fluff, financial-market stories or not really about pumps, valves or water treatment.
2. heading: your own words, at most 70 characters. Do not copy the source headline. Any number
   in it follows rule 3.
3. summary: 3 sentences (50-80 words) stating what happened: who, what, where, scale, timing.
   Use ONLY facts in that item's source text. Every number you write must appear in the source
   text, written in digits exactly as the source has it (e.g. 3, 1.5 million, 23rd) — never
   spell numbers out as words. Paraphrase fully; never copy a phrase of 8 or more words; no
   quotation marks.
4. engineer_note: 2 sentences (25-50 words) on what it means for engineers — design, selection,
   procurement, operation or standards. General engineering insight, no new facts and no
   numbers. Do not speculate about the companies.
5. intro: 1-2 sentences introducing the week's themes. No numbers.
6. Do not name Newtrace. No hype words ("revolutionary", "game-changer"). Plain English.

{chr(10).join(blocks)}"""


_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in _NUM.findall(text)}


def _ngrams(text: str, n: int = 8) -> set[tuple]:
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


# Spelled-out numbers. The first live dry run (18 Nov 2026) wrote "three
# million liters" and "sixty-nine million dollar", which the digit check
# cannot compare with the source — so a number in words is refused outright.
# "one" is left alone: "one of the", "one plant" are ordinary English.
_NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
    r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|"
    r"fifty|sixty|seventy|eighty|ninety|hundred)(?:th|s)?\b"
    r"|\b(third|fifth|eighth|ninth|twelfth|\w+ieth)\b"
    r"|(?<![\d.,] )\b(thousand|million|billion|lakh|crore)\b", re.I)


def check_item(entry: dict, source_text: str) -> list[str]:
    """Problems with one drafted item; empty means it may be published."""
    problems = []
    summary = str(entry.get("summary", ""))
    note = str(entry.get("engineer_note", ""))
    heading = str(entry.get("heading", ""))
    if not (summary and note and heading):
        problems.append("missing field")
    src_nums = _numbers(source_text)
    if _NUMBER_WORDS.search(summary + " " + heading + " " + note):
        problems.append("number written in words")
    stray = sorted((_numbers(summary) | _numbers(heading)) - src_nums)
    if stray:
        problems.append(f"numbers not in source: {stray}")
    if _numbers(note) - src_nums:
        problems.append("engineer note adds numbers")
    if _ngrams(summary) & _ngrams(source_text):
        problems.append("copies 8+ words from source")
    if len(heading) > 90:
        problems.append("heading too long")
    if _FORBIDDEN.search(summary + note + heading):
        problems.append("forbidden name")
    if '"' in summary or "“" in summary:
        problems.append("quotation in summary")
    return problems


def parse_json(text: str) -> dict | None:
    """The JSON object in a model reply, tolerating code fences."""
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def week_label(today: dt.date) -> str:
    """'22 November 2026' — the Sunday the briefing covers up to."""
    sunday = today + dt.timedelta(days=(6 - today.weekday()) % 7)
    return f"{sunday.day} {sunday.strftime('%B %Y')}"


def build_html(intro: str, items: list[tuple[dict, Candidate]]) -> str:
    """The post body. Every link, publisher name and date comes from the feed, not the model."""
    e = html.escape
    parts = [
        '<div style="background-color: #f8f9fa; border-left: 4px solid #1f6f4a; padding: 15px; '
        f'margin-bottom: 20px;"><strong>Engineering Insight:</strong> {e(intro)}</div>',
        "<p>Each week Avoltium picks the pumps, valves and water treatment stories most useful to "
        "practising engineers, summarises them in plain English and adds a short note on what they "
        "mean for design, selection and operation. Follow the source links for the full reports.</p>",
    ]
    labels = {"pumps": "Pumps", "valves": "Valves", "water": "Water treatment"}
    for entry, c in items:
        date = c.item.published.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
        parts.append(f"<h2>{e(entry['heading'])}</h2>")
        parts.append(f'<p><em>{labels[c.sector]}</em></p>')
        parts.append(f"<p>{e(entry['summary'])}</p>")
        parts.append(f"<p><strong>Why it matters for engineers:</strong> {e(entry['engineer_note'])}</p>")
        parts.append(
            f'<p style="font-size: 0.9em;">Source: <a href="{e(c.url, quote=True)}" '
            f'target="_blank" rel="noopener nofollow">{e(c.item.publisher)}</a>, '
            f"{date.day} {date.strftime('%b %Y')}</p>")
    parts.append(
        "<h2>About this briefing</h2><p>Summaries are written by Avoltium from the publishers' own "
        "reports, which are linked above; figures are as reported by the source. For help with a pump, "
        "valve or water treatment problem of your own, contact Avoltium.</p>")
    return "\n".join(parts)


def card(items: list[tuple[dict, Candidate]], label: str) -> bytes:
    """Featured image: the week's items drawn as a card, no photo needed."""
    labels = {"pumps": "Pumps", "valves": "Valves", "water": "Water treatment"}
    fig = diagrams.Diagram(
        title="Pumps, Valves & Water Briefing",
        caption=f"Week to {label}: what engineers should know.",
        stages=[diagrams.Stage(labels[c.sector], entry["heading"]) for entry, c in items],
        sequential=False,
        footnote="Summaries by Avoltium from the publishers' reports; sources linked in the article.",
    )
    buf = io.BytesIO()
    diagrams.render(fig).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def upload_card(png: bytes, label: str) -> int | None:
    """Upload the card with alt text; return its media ID."""
    res = resilient.request_with_retry(
        "POST", f"{WP_URL}/wp-json/wp/v2/media", attempts=3, label="wp/media-upload",
        headers={"Content-Type": "image/png",
                 "Content-Disposition": f'attachment; filename="pvw-briefing-{label.replace(" ", "-").lower()}.png"'},
        auth=AUTH, data=png, timeout=60)
    if res is None or res.status_code != 201:
        return None
    mid = res.json()["id"]
    alt = f"Pumps, valves and water treatment briefing for the week to {label}"
    resilient.request_with_retry(
        "POST", f"{WP_URL}/wp-json/wp/v2/media/{mid}", attempts=3, label="wp/media-alt",
        auth=AUTH, json={"alt_text": alt, "title": alt, "caption": ""}, timeout=30)
    return mid


def already_published(title: str) -> bool:
    """True if a post with this title exists in any status (one briefing per week)."""
    try:
        r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts",
                         params={"search": "Water Treatment Briefing", "per_page": 20,
                                 "status": "publish,draft,pending,future", "_fields": "title"},
                         auth=AUTH, timeout=30)
        titles = {html.unescape(p["title"]["rendered"]).strip() for p in r.json()}
    except Exception:
        return False
    return title in titles


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="write the briefing, publish nothing")
    args = ap.parse_args(argv)

    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    label = week_label(today)
    title = f"Pumps, Valves and Water Treatment Briefing: Week to {label}"
    if not args.dry_run and already_published(title):
        print(f"Already posted: {title!r}. Nothing to do.", flush=True)
        return 0

    cands = gather()
    print(f"{len(cands)} relevant stories in the last {MAX_AGE_DAYS} days.", flush=True)
    chosen = pick(cands)
    print(f"{len(chosen)} with publisher text: " + "; ".join(c.item.title[:60] for c in chosen), flush=True)
    if len(chosen) < MIN_ITEMS:
        print(f"Fewer than {MIN_ITEMS} usable stories — no briefing this week.", flush=True)
        return 0

    reply, model = resilient.generate_text(GEMINI_API_KEY, build_prompt(chosen), timeout=300)
    data = parse_json(reply)
    if not data or not isinstance(data.get("items"), list):
        print("ERROR: model returned no usable JSON.", flush=True)
        return 1
    print(f"Drafted with {model}.", flush=True)

    items = []
    for entry in data["items"]:
        try:
            c = chosen[int(entry.get("id"))]
        except (TypeError, ValueError, IndexError):
            continue
        problems = check_item(entry, c.text)
        if problems:
            print(f"  dropped item {entry.get('id')}: {'; '.join(problems)}", flush=True)
            continue
        if any(c is kept for _, kept in items):
            continue
        items.append((entry, c))
        if len(items) == MAX_ITEMS:
            break
    if len(items) < MIN_ITEMS:
        print(f"Only {len(items)} items passed the source checks — no briefing this week.", flush=True)
        return 0

    intro = str(data.get("intro", "")).strip()
    if _numbers(intro):
        intro = "This week's stories from across pumps, valves and water treatment."
    body = build_html(intro, items)

    issues = qc_check.check_post(title, body, {"alt_text": f"Briefing for the week to {label}",
                                               "media_details": {"width": 1200, "height": 675}})
    for sev, msg in issues:
        print(f"  QC {sev}: {msg}", flush=True)
    status = "draft" if qc_check.blockers(issues) else "publish"

    try:
        import editorial_provenance
        body += "\n" + editorial_provenance.build_block(
            title=title, reviewer=editorial_provenance.DEFAULT_REVIEWER,
            role=editorial_provenance.DEFAULT_ROLE, reviewed=today.strftime("%d %B %Y"))
    except Exception as exc:
        print(f"WARNING: provenance block not added ({exc}).", flush=True)

    png = card(items, label)
    if args.dry_run:
        with open("briefing_preview.html", "w", encoding="utf-8") as f:
            f.write(f"<h1>{html.escape(title)}</h1>\n{body}")
        with open("briefing_card.png", "wb") as f:
            f.write(png)
        print(f"DRY RUN: would post {title!r} as {status} with {len(items)} items "
              "(briefing_preview.html, briefing_card.png).", flush=True)
        return 0

    media_id = upload_card(png, label)
    excerpt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", intro))[:155]
    payload = {"title": title, "content": body, "status": status,
               "categories": CATEGORIES, "excerpt": excerpt}
    if media_id:
        payload["featured_media"] = media_id
    res = resilient.request_with_retry("POST", f"{WP_URL}/wp-json/wp/v2/posts", attempts=3,
                                       label="wp/publish", auth=AUTH, json=payload, timeout=60)
    if res is None or res.status_code != 201:
        print(f"ERROR: publish failed — {res.status_code if res is not None else 'no response'}", flush=True)
        return 1
    print(f"SUCCESS: {title!r} saved as {status} (Post ID {res.json()['id']}).", flush=True)
    return 1 if status == "draft" else 0


if __name__ == "__main__":
    sys.exit(main())
