"""Redraw every post's cover card in the current cover_cards.py style.

Cover cards are the images this site draws itself for posts with no suitable
photograph (filenames contain "-cover"). Arun, 24 Nov 2026: the old charcoal
and green cards were "too dark to identify", so cover_cards.py now draws light
"paper" cards. This finds every post still using a card and gives it a fresh
one. Photos and AI illustrations are left alone.

Dry run by default: lists the posts it would change. With --execute it
uploads the new card, makes it the featured image, and writes the old media id
of every post it changed to redraw_covers_backup.json, so each can be put back.

    python redraw_covers.py              # list only
    python redraw_covers.py --execute    # redraw
"""
from __future__ import annotations

import argparse
import html
import json
import logging
import sys
import time

import cover_cards
from backfill_images import (MEDIA_READ, POSTS_READ, POSTS_WRITE, WP_URL, session,
                             slugify, upload)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("redraw_covers")
BACKUP = "redraw_covers_backup.json"


def posts(s):
    page = 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": 50, "page": page, "status": "publish",
                                      "_fields": "id,title,featured_media,link"}, timeout=60)
        if r.status_code != 200 or not r.json():
            return
        yield from r.json()
        if page >= int(r.headers.get("X-WP-TotalPages", 1)):
            return
        page += 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="change at most N posts (0 = all)")
    args = ap.parse_args()
    s = session()
    logo = cover_cards.site_logo(WP_URL)
    backup, done, cards = {}, 0, 0
    for p in posts(s):
        title = html.unescape(p["title"]["rendered"])
        if not p.get("featured_media"):
            continue
        m = s.get(f"{MEDIA_READ}/{p['featured_media']}", params={"_fields": "source_url"}, timeout=60)
        src = (m.json().get("source_url") or "") if m.status_code == 200 else ""
        name = src.rsplit("/", 1)[-1]
        if "-cover" not in name or "-cover-light" in name:
            continue
        cards += 1
        log.info("[CARD] %s  (%s)", title[:70], src.rsplit("/", 1)[-1])
        if not args.execute or (args.limit and done >= args.limit):
            continue
        data = cover_cards.png_bytes(title, logo=logo)
        mid = upload(s, data, f"{slugify(title)}-cover-light.png", "image/png", cover_cards.alt_text(title)[:125])
        if not mid:
            log.warning("    upload failed; post left as it was")
            continue
        w = s.post(f"{POSTS_WRITE}/{p['id']}", json={"featured_media": mid}, timeout=60)
        if w.status_code != 200:
            log.warning("    could not set the new image (HTTP %s); post left as it was", w.status_code)
            continue
        backup[p["id"]] = p["featured_media"]
        with open(BACKUP, "w") as fh:
            json.dump(backup, fh, indent=1)
        done += 1
        log.info("    redrawn: media %s -> %s", p["featured_media"], mid)
        time.sleep(1.0)
    log.info("%d post(s) use a cover card; %s", cards, f"{done} redrawn" if args.execute else "dry run, nothing changed")
    log.info("BACKUP %s", json.dumps(backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
