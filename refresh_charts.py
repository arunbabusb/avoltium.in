#!/usr/bin/env python3
"""Redraw the charts inside published articles in the current, clearer style.

Arun (21 Nov 2026): the charts were "very not clear". The renderer now draws
at twice the resolution with larger, darker text, two rows of boxes instead
of six cramped ones, numbered steps, and the article links each chart to its
full-size file so a phone reader can tap and zoom. That helps new articles
only; charts already in posts are the old files. This finds them and swaps
each for a fresh render of the same figure:

  * a chart is recognised by its alt text, "Infographic: <figure title>", or
    by its file name being the slug of a known figure title;
  * the figure is looked up by that title among every figure the site knows
    (topic infographics, diagrams.DIAGRAMS, diagrams.CROSS_SECTIONS), so the
    content of the chart cannot change, only its drawing;
  * the old <figure> (or bare <img>) is replaced by a linked, captioned one.

Dry run by default: lists the charts found and saves each new render to
chart_previews/. --execute uploads and updates the posts, saving each old
body to chart_refresh_backup.json first.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""
from __future__ import annotations

import argparse
import html
import io
import json
import logging
import os
import re
import sys

import diagrams
from backfill_images import session, slugify, upload

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("charts")

WP_URL = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")


def known_figures() -> dict:
    """Every figure the site can draw, by title (and by title slug)."""
    import ai_topics
    import eng_topics
    import pvw_topics
    figs = []
    for spec in list(pvw_topics.NEW_TOPICS.values()) + list(eng_topics.ENG_TOPICS.values()) + \
            list(ai_topics.AI_TOPICS.values()):
        if spec.get("infographic") is not None:
            figs.append(spec["infographic"])
    figs += list(pvw_topics.EXISTING_INFOGRAPHICS.values())
    figs += list(diagrams.DIAGRAMS.values()) + list(diagrams.CROSS_SECTIONS.values())
    index = {}
    for f in figs:
        index[f.title.strip().lower()] = f
        index[slugify(f.title)] = f
    return index


_FIGURE = re.compile(r"<figure\b[^>]*>(?:(?!</figure>).)*?<img\b[^>]*>(?:(?!</figure>).)*?</figure>", re.S | re.I)
_IMG = re.compile(r"<img\b[^>]*>", re.I)


def _attr(tag: str, name: str) -> str:
    m = re.search(rf'\b{name}\s*=\s*"([^"]*)"', tag, re.I) or re.search(rf"\b{name}\s*=\s*'([^']*)'", tag, re.I)
    return html.unescape(m.group(1)) if m else ""


def match_chart(img_tag: str, index: dict):
    """The figure an <img> shows, or None if it is not one of our charts."""
    alt = _attr(img_tag, "alt")
    m = re.match(r"\s*Infographic:\s*(.+)$", alt, re.I)
    if m and m.group(1).strip().lower() in index:
        return index[m.group(1).strip().lower()]
    if alt.strip().lower() in index:
        return index[alt.strip().lower()]
    src = _attr(img_tag, "src")
    stem = re.sub(r"(-infographic)?(-\d+x\d+)?(-\d+)?\.(png|jpe?g|webp)$", "",
                  src.rsplit("/", 1)[-1].lower())
    return index.get(stem)


def figure_html(url: str, fig) -> str:
    """The replacement block: same as generate_article.insert_infographic."""
    src = html.escape(url, quote=True)
    alt = html.escape(f"Infographic: {fig.title}", quote=True)
    return ('<figure class="wp-block-image size-large" style="margin:28px 0;">'
            f'<a href="{src}" target="_blank" rel="noopener">'
            f'<img src="{src}" alt="{alt}" width="1200" height="675" loading="lazy" '
            'style="width:100%; height:auto;" /></a>'
            f'<figcaption style="font-size:0.9em; color:#555;">{html.escape(fig.caption)} '
            "(Tap or click to enlarge.)</figcaption></figure>")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--only", default="", help="substring filter on the title")
    args = ap.parse_args()
    s = session()
    index = known_figures()
    os.makedirs("chart_previews", exist_ok=True)

    posts, page = [], 1
    while True:
        r = s.get(f"{WP_URL}/wp-json/wp/v2/posts", params={
            "per_page": 50, "page": page, "status": "publish", "context": "edit",
            "_fields": "id,title,content"}, timeout=90)
        if r.status_code != 200 or not r.json():
            break
        posts += r.json()
        if len(r.json()) < 50:
            break
        page += 1
    logger.info("%d published posts", len(posts))

    backup, changed, found = {}, 0, 0
    rendered = {}
    for p in posts:
        title = html.unescape(p["title"]["raw"])
        if args.only and args.only.lower() not in title.lower():
            continue
        raw = p["content"]["raw"]
        new = raw
        swaps = []
        figures = _FIGURE.findall(raw)
        inside = {t for f in figures for t in _IMG.findall(f)}
        for block in figures + [t for t in _IMG.findall(raw) if t not in inside]:
            img = _IMG.search(block).group(0) if block.lower().startswith("<figure") else block
            fig = match_chart(img, index)
            if fig is None or "-infographic-2x" in _attr(img, "src"):
                continue
            found += 1
            key = fig.title
            if key not in rendered:
                buf = io.BytesIO()
                diagrams.render_any(fig).save(buf, "PNG", optimize=True)
                rendered[key] = buf.getvalue()
                with open(f"chart_previews/{slugify(fig.title)}.png", "wb") as fh:
                    fh.write(rendered[key])
            logger.info("[%s] %s — chart %r", p["id"], title[:60], fig.title)
            swaps.append((block, fig))
        if not swaps or not args.execute:
            continue
        for block, fig in swaps:
            data = rendered[fig.title]
            mid = upload(s, data, f"{slugify(fig.title)}-infographic-2x.png", "image/png",
                         f"Infographic: {fig.title}", fig.caption)
            if not mid:
                continue
            m = s.get(f"{WP_URL}/wp-json/wp/v2/media/{mid}", params={"_fields": "source_url"}, timeout=45)
            url = m.json().get("source_url", "") if m.status_code == 200 else ""
            if url:
                new = new.replace(block, figure_html(url, fig), 1)
        if new != raw:
            backup[p["id"]] = raw
            w = s.post(f"{WP_URL}/?rest_route=/wp/v2/posts/{p['id']}", json={"content": new}, timeout=90)
            if w.status_code == 200:
                changed += 1
                logger.info("    updated")
            else:
                logger.error("    update failed: HTTP %s", w.status_code)

    if backup:
        with open("chart_refresh_backup.json", "w", encoding="utf-8") as fh:
            json.dump(backup, fh)
    logger.info("Charts found: %d; posts updated: %d (%s)", found, changed,
                "executed" if args.execute else "dry run — previews in chart_previews/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
