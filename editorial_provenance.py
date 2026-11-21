#!/usr/bin/env python3
"""Add a provenance block — byline, review date, AI disclosure, further reading.

Why this is not a citations feature
-----------------------------------
There is no record of where any existing claim came from. Checked before
writing this: no post carries a source URL in meta, and not one of the 49
published articles links to anything outside the site. The articles were
generated from topic prompts, not from source documents.

So a "Sources" list added now could only be links chosen after the fact
because they look like they might support the text. That is a fabricated
citation. It is worse than no citation, because a reader who follows one and
finds it does not say what the sentence says stops believing the rest of the
site — and this is the same failure we spent a day removing from the images,
where a file named "IISc hydrogen plant" turned out to be a street with a
scooter on it.

What this adds instead is true on its face:

  * a named human and the date the article was last reviewed,
  * a plain statement that AI assisted the drafting,
  * "Further reading" — authoritative pages on the article's subject, offered
    as background rather than as evidence for any particular sentence.

Every link is checked to return 200 and is rejected if it redirects somewhere
off-topic. The US DOE "Hydrogen Shot" page 404s and two energy.gov links
silently redirect to unrelated offices; all three were dropped for that reason
rather than being pasted in on the strength of the URL looking plausible.

Per-claim citation is a generation-time problem, and generate_article.py is
where it has to be solved: an article has to be written from sources that are
recorded as it is written.

Usage:
    python3 editorial_provenance.py                    # dry run
    python3 editorial_provenance.py --execute
    python3 editorial_provenance.py --reviewer "Name"  # override byline
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import logging
import re
import sys

from backfill_images import session, POSTS_READ, POSTS_WRITE

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("provenance")

START = "<!-- avoltium:provenance -->"
END = "<!-- /avoltium:provenance -->"
BLOCK = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)

DEFAULT_REVIEWER = "Arun"
DEFAULT_ROLE = "Chief Engineer, Avoltium"

# Only pages that were fetched and returned 200 on their final URL, and whose
# final URL is still about the thing it was chosen for. A 200 after a redirect
# proves the server answered, not that the destination is relevant.
LIBRARY = {
    "india": [
        ("National Green Hydrogen Mission — Ministry of New and Renewable Energy",
         "https://mnre.gov.in/en/national-green-hydrogen-mission/"),
        ("Press Information Bureau — Government of India releases",
         "https://www.pib.gov.in/"),
        ("NITI Aayog", "https://www.niti.gov.in/"),
    ],
    "hydrogen": [
        ("US DOE Hydrogen Program", "https://www.hydrogen.energy.gov/"),
        ("Hydrogen Council", "https://hydrogencouncil.com/en/"),
        ("Clean Hydrogen Partnership (European Union)",
         "https://www.clean-hydrogen.europa.eu/index_en"),
    ],
    # Checked 18 Nov 2026: each answered on its own homepage and names itself.
    "pumps_valves": [
        ("Hydraulic Institute — pump standards and guidance", "https://www.pumps.org/"),
        ("Valve Manufacturers Association (VMA)", "https://www.vma.org/"),
    ],
    "water": [
        ("American Water Works Association (AWWA)", "https://www.awwa.org/"),
        ("Water Environment Federation (WEF)", "https://www.wef.org/"),
    ],
    # Checked 21 Nov 2026: each answered on its own page and names itself.
    "ai": [
        ("NIST AI Risk Management Framework", "https://www.nist.gov/itl/ai-risk-management-framework"),
        ("OECD AI Policy Observatory", "https://oecd.ai/en/"),
    ],
    "mechanical": [
        ("ASME — The American Society of Mechanical Engineers", "https://www.asme.org/"),
    ],
    "trade": [
        ("ICC — Incoterms rules", "https://iccwbo.org/business-solutions/incoterms-rules/"),
    ],
    "rail": [
        ("Alstom Coradia iLint — the first hydrogen passenger train",
         "https://www.alstom.com/solutions/rolling-stock/"
         "alstom-coradia-ilint-worlds-1st-hydrogen-powered-train"),
    ],
}

INDIA = re.compile(r"\b(india|indian|modi|centre|haryana|gujarat|paradip|iit|"
                   r"parliament|crore|jind|sonipat)\b", re.I)
RAIL = re.compile(r"\b(train|rail|railway|locomotive|traction)\b", re.I)
HYDROGEN = re.compile(r"(hydrogen|electroly|fuel cell|ammonia|balance of plant|\bh2\b|\blcoh\b|\bpem\b|"
                      r"\baem\b|alkaline|refuell?ing)", re.I)
PUMPS_VALVES = re.compile(r"(pump|valve|seal|npsh|impeller|cavitation|actuator|"
                          r"positioner|water hammer|asme b16|api \d{3})", re.I)
WATER = re.compile(r"(water|sewage|effluent|desalination|\bzld\b|\betp\b|\bstp\b|"
                   r"reverse osmosis|\bro\b|ultrafiltration|cooling tower|sludge)", re.I)


AI_TERMS = re.compile(r"(\bai\b|machine learning|language model|\bllms?\b|prompt|neural|\brag\b|"
                      r"agents?\b|digital twin|generative design|computer vision|anomaly detection)", re.I)
MECHANICAL = re.compile(r"(tolerance|gd&t|fea\b|dfm|dfmea|casting|forg|machining|machined|hardfac|heat treat|"
                        r"surface finish|assembl|alignment|flange|shaft|hydrostatic|leakage class|ndt|"
                        r"vibration|fire test|emission|helium leak|ldar|asme|value engineering)", re.I)
TRADE = re.compile(r"(incoterm|supplier|vendor|lead time|spare parts|en 10204|procure)", re.I)


def further_reading(title: str) -> list[tuple[str, str]]:
    """Background links for this article's subject, most specific first."""
    out: list[tuple[str, str]] = []
    if RAIL.search(title):
        out += LIBRARY["rail"]
    if INDIA.search(title):
        out += LIBRARY["india"]
    # Pump, valve and water articles got the hydrogen list too until
    # 18 Nov 2026 ("Further reading: US DOE Hydrogen Program" under a pump
    # guide). Hydrogen links now go only where the title is about hydrogen,
    # and a title about nothing listed here (DFMEA, VA/VE) gets no list.
    if PUMPS_VALVES.search(title):
        out += LIBRARY["pumps_valves"]
    if WATER.search(title):
        out += LIBRARY["water"]
    if HYDROGEN.search(title):
        out += LIBRARY["hydrogen"]
    if AI_TERMS.search(title):
        out += LIBRARY["ai"]
    if MECHANICAL.search(title):
        out += LIBRARY["mechanical"]
    if TRADE.search(title):
        out += LIBRARY["trade"]
    seen, uniq = set(), []
    for label, url in out:
        if url not in seen:
            seen.add(url)
            uniq.append((label, url))
    return uniq[:4]


def build_block(title: str, reviewer: str, role: str, reviewed: str,
                body: str = "", news=None) -> str:
    """Build the provenance aside, wrapped in the sentinel comments.

    The sentinels are what make this idempotent: a later run substitutes the
    block in place instead of appending a second copy.
    """
    import article_sources
    standards = article_sources.standards_html(article_sources.standards_in(body)) if body else ""
    in_news = article_sources.news_html(news or [])
    links = "".join(
        f'<li><a href="{html.escape(u)}" rel="nofollow noopener" '
        f'target="_blank">{html.escape(l)}</a></li>'
        for l, u in further_reading(title))
    return (
        f'{START}'
        f'<aside class="av-provenance">'
        f'<h2>About this article</h2>'
        f'<p class="av-byline"><strong>{html.escape(reviewer)}</strong> — '
        f'{html.escape(role)}<br>'
        f'<span class="av-reviewed">Last updated {html.escape(reviewed)}</span></p>'
        # Wording is deliberately limited to what actually happens. The
        # pipeline drafts with a model and gates on qc_check.py against
        # editorial_standards.md; it does not line-edit. Claiming a human
        # review that did not occur would cost more trust than it buys, which
        # is the opposite of the point of this block.
        f'<p class="av-disclosure">Drafted with AI assistance and checked against '
        f'Avoltium\'s <a href="/editorial-standards/">editorial standards</a> before '
        f'publication. Figures quoted above are the ones this article works from; '
        f'where a number carries a decision, verify it against the primary source '
        f'for your own case.</p>'
        + standards
        + (f'<h3>References and further reading</h3>'
           f'<p class="av-fr-note">Background on this subject. These are not citations '
           f'for individual statements above.</p>'
           f'<ul class="av-further-reading">{links}</ul>' if links else '')
        + in_news
        + f'</aside>{END}'
    )


def fetch_all(s):
    """Every published post with the fields this script needs, paginated."""
    out, page = [], 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": 100, "page": page,
                                      "_fields": "id,title,content,modified",
                                      # Raw, not rendered: writing rendered HTML back
                                      # would bake theme and plugin filter output
                                      # into the stored post.
                                      "context": "edit", "status": "publish"}, timeout=60)
        if r.status_code != 200:
            break
        batch = r.json()
        if not batch:
            break
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return out


def main() -> int:
    """Add or refresh the provenance block on every post. Dry run by default."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer", default=DEFAULT_REVIEWER)
    ap.add_argument("--role", default=DEFAULT_ROLE)
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offset", type=int, default=0, help="skip this many posts (batches)")
    ap.add_argument("--news", action="store_true", help="also add trade-press headlines (slow)")
    args = ap.parse_args()

    s = session()
    posts = fetch_all(s)[args.offset:]
    if args.limit:
        posts = posts[:args.limit]
    logger.info("%d post(s)", len(posts))

    changed, backup = 0, {}
    for p in posts:
        title = html.unescape(re.sub(r"<[^>]+>", "", p["title"]["rendered"]))
        # This write itself updates WordPress's `modified` timestamp, so
        # reading the pre-update value printed a date that stopped being true
        # the moment the post saved. Use the date of the edit.
        reviewed = dt.date.today().strftime("%d %B %Y")
        body = p["content"].get("raw") or p["content"]["rendered"]
        news = []
        if args.news:
            import article_sources
            news = article_sources.news_for(title, [title], article_sources.sector_for(title))
        block = build_block(title, args.reviewer, args.role, reviewed, body=body, news=news)
        new = BLOCK.sub(block, body) if BLOCK.search(body) else body.rstrip() + "\n" + block
        if new.strip() == body.strip():
            continue
        import article_sources
        found = [x.code for x in article_sources.standards_in(body)]
        logger.info("[%s] %s — standards: %s", p["id"], title[:60], ", ".join(found) or "none")
        changed += 1
        backup[p["id"]] = body
        if args.execute:
            r = s.post(f"{POSTS_WRITE}/{p['id']}", json={"content": new}, timeout=60)
            if r.status_code != 200:
                logger.error("      update failed: HTTP %s", r.status_code)

    if args.execute and backup:
        import json
        with open("provenance_backup.json", "w", encoding="utf-8") as fh:
            json.dump(backup, fh)
    logger.info("done — %d post(s) %s", changed,
                "updated" if args.execute else "would be updated (dry run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
