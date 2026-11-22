#!/usr/bin/env python3
"""A real photo as the featured image of each weekly briefing.

Arun (22 Nov 2026, screenshot of the home page): the briefing's featured image
was the text card listing the week's headlines, and the home page grid crops
it into broken half-words. Photos crop cleanly, so a briefing's featured image
is now a licensed Pexels/Pixabay photo (credited), and the headline card moves
inside the post, under the intro, where it is shown whole.

    python briefing_photos.py             # dry run: what would change on existing briefings
    python briefing_photos.py --execute   # swap the featured images, card into the post

publish_briefing.py calls photo_media() for new briefings.
"""
from __future__ import annotations

import argparse
import html
import logging
import re
import sys

import image_sourcing
from backfill_images import WP_URL, compress, download_image, session, upload

QUERIES = {
    "pvw": ["industrial pump", "water treatment plant", "industrial valve", "pipeline valve", "pump station"],
    "ai": ["artificial intelligence technology", "data center servers", "robot arm factory", "engineer computer screen"],
    "companies": ["factory production line", "water treatment plant", "industrial pump", "hydrogen fuel", "industrial plant pipes"],
}
BEAT_OF_TITLE = [("Pumps, Valves and Water Treatment Briefing", "pvw"),
                 ("AI News for Engineers", "ai"), ("Company News for Engineers", "companies")]
CARD_PREFIX = {"pvw": "pvw-briefing", "ai": "ai-news", "companies": "company-news"}


def _words(text: str) -> set:
    return set(re.findall(r"[a-z]{3,}", (text or "").lower()))


def pick_photo(beat: str, week: int, used: set = frozenset()):
    """(hit, query) for a large Pexels/Pixabay photo whose description matches the query."""
    queries = QUERIES[beat]
    for i in range(len(queries)):
        q = queries[(week + i) % len(queries)]
        hits = []
        for search in (image_sourcing.search_pexels, image_sourcing.search_pixabay):
            try:
                hits += search(q)
            except Exception as exc:
                print(f"    {search.__name__}: {exc}", flush=True)
        need = _words(q)
        good = [h for h in hits if h.url not in used and h.width >= 1000
                and len(need & _words(f"{h.title} {h.creator}")) >= min(2, len(need))]
        if good:
            return good[week % len(good)], q
    return None, None


def photo_media(s, beat: str, week: int, label: str) -> int | None:
    """Upload a credited photo for this briefing; its media ID, or None."""
    hit, q = pick_photo(beat, week)
    if not hit:
        print("  no matching photo found; the card stays the featured image.", flush=True)
        return None
    try:
        data = download_image(hit.url, image_sourcing.USER_AGENT)
        data, mime, filename = compress(data, f"{CARD_PREFIX[beat]}-photo-{label.replace(' ', '-').lower()}.jpg")
    except Exception as exc:
        print(f"  photo download failed ({exc}).", flush=True)
        return None
    alt = re.sub(r"\s+", " ", hit.title or q).strip()[:120]
    mid = upload(s, data, filename, mime, alt=alt, caption=hit.credit_text())
    print(f"  photo for {q!r}: {hit.source} — {hit.credit_text()} (media {mid})", flush=True)
    return mid


def card_figure(url: str, alt: str) -> str:
    return (f'<figure class="av-briefing-card" style="margin:18px 0 24px"><img src="{html.escape(url, quote=True)}" '
            f'alt="{html.escape(alt, quote=True)}" style="width:100%;height:auto;border-radius:10px" /></figure>')


def with_card(content: str, url: str, alt: str) -> str:
    """The post body with the headline card under the intro box (once)."""
    if "av-briefing-card" in content:
        return content
    fig = card_figure(url, alt)
    i = content.find("</div>")
    return content[:i + 6] + "\n" + fig + content[i + 6:] if i != -1 else fig + content


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    s = session()
    posts = []
    for name, _ in BEAT_OF_TITLE:
        r = s.get(f"{WP_URL}/wp-json/wp/v2/posts", params={"search": name, "per_page": 50, "status": "publish",
                  "context": "edit", "_fields": "id,title,date,featured_media,content"}, timeout=60)
        posts += r.json() if r.status_code == 200 else []
    seen = set()
    for p in posts:
        if p["id"] in seen:
            continue
        seen.add(p["id"])
        title = html.unescape(p["title"]["raw"])
        beat = next((b for n, b in BEAT_OF_TITLE if title.startswith(n)), None)
        if not beat or not p.get("featured_media"):
            continue
        m = s.get(f"{WP_URL}/wp-json/wp/v2/media/{p['featured_media']}",
                  params={"_fields": "id,source_url,alt_text"}, timeout=60).json()
        src = m.get("source_url", "")
        if not src.rsplit("/", 1)[-1].startswith(CARD_PREFIX[beat]) or "-photo-" in src:
            print(f"[{p['id']}] {title[:70]} — already a photo, skipped")
            continue
        week = int(p["date"][5:7]) * 5 + int(p["date"][8:10]) // 7
        print(f"[{p['id']}] {title[:70]} — card {src.rsplit('/', 1)[-1]} -> photo", flush=True)
        if not args.execute:
            hit, q = pick_photo(beat, week)
            print(f"    would use: {hit.source + ' — ' + hit.credit_text() if hit else 'nothing found'} (query {q!r})")
            continue
        label = re.sub(r"^.*Week to ", "", title)
        mid = photo_media(s, beat, week, label)
        if not mid:
            continue
        body = with_card(p["content"]["raw"], src, m.get("alt_text") or title)
        w = s.post(f"{WP_URL}/?rest_route=/wp/v2/posts/{p['id']}", json={"featured_media": mid, "content": body},
                   timeout=60)
        print(f"    updated: HTTP {w.status_code}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
