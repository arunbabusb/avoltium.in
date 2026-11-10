#!/usr/bin/env python3
"""Remove leaked image-generator JSON from captions across the whole site.

Live symptom: under a featured image the reader sees
    {"prompt":"precision machined titanium bipolar plates ...","seed":674691,
     "model":"sana","isMature":false,"isChild":false, ...}
That is the Pollinations request, which the generated JPEG carries in its
metadata and WordPress copied into the attachment caption (see
image_metadata.py for the full explanation).

What this does, for every attachment in the media library:
  * caption that is leaked JSON      -> "AI-generated illustration"
  * alt text / title that is leaked
    JSON, empty, or just the post title -> a description built from the prompt
  * description that is leaked JSON  -> cleared
and for every post body: a <figcaption> or [caption] whose text is leaked
JSON gets the same clean caption. Any other occurrence in a body is reported,
not edited.

It also lists which posts carry a generated (Pollinations) featured image and
whether diagrams.py already has a proper diagram for that title, so those
images can be swapped deliberately later.

Dry run by default. --execute writes. Every original value that is changed is
saved to caption_fix_backup.json first.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""

from __future__ import annotations

import argparse
import html
import json
import logging
import os
import re
import sys

import requests

import image_metadata as im

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("fix-captions")

WP_URL = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

# Same split the other scripts use: reads on /wp-json/, writes on ?rest_route=.
MEDIA_READ = f"{WP_URL}/wp-json/wp/v2/media"
POSTS_READ = f"{WP_URL}/wp-json/wp/v2/posts"
MEDIA_WRITE = f"{WP_URL}/?rest_route=/wp/v2/media"
POSTS_WRITE = f"{WP_URL}/?rest_route=/wp/v2/posts"

BACKUP_FILE = "caption_fix_backup.json"


class FetchError(RuntimeError):
    """A page of results could not be read, so the list on hand is incomplete."""


def session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": "avoltium-fix-captions/1.0"})
    return s


def fetch_all(s: requests.Session, url: str, params: dict) -> list[dict]:
    """Every item from a paginated REST collection (context=edit, raw fields)."""
    out, page = [], 1
    while True:
        r = s.get(url, params={**params, "per_page": 100, "page": page,
                               "context": "edit"}, timeout=60)
        if r.status_code == 400 and page > 1:
            break  # past the last page
        if r.status_code != 200:
            raise FetchError(f"{url} page {page}: HTTP {r.status_code} {r.text[:120]}")
        batch = r.json()
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def raw(field) -> str:
    """The raw value of a REST field that may be {'raw':..,'rendered':..} or a str."""
    if isinstance(field, dict):
        return field.get("raw") if field.get("raw") is not None else field.get("rendered", "")
    return field or ""


def plain(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def plan_media_fix(item: dict, post_titles: dict[int, str],
                   featured_titles: list[str] | None = None) -> dict | None:
    """The field updates one attachment needs, or None if it is clean."""
    caption = raw(item.get("caption"))
    alt = item.get("alt_text") or ""
    title = raw(item.get("title"))
    desc = raw(item.get("description"))

    leaked = [k for k, v in (("caption", caption), ("alt_text", alt),
                             ("title", title), ("description", desc))
              if im.is_leaked_metadata(v)]
    if not leaked:
        return None

    prompt = ""
    for v in (caption, desc, alt, title):
        prompt = im.prompt_from_leak(v)
        if prompt:
            break

    parent_title = post_titles.get(item.get("post") or 0, "")
    # The generator set alt = title = the article title. Those are the
    # titles of the parent post and of every post using it as featured image.
    article_titles = {t.lower() for t in [parent_title, *(featured_titles or [])] if t}
    fallback = plain(alt) if alt and not im.is_leaked_metadata(alt) else \
        (parent_title or next(iter(featured_titles or []), ""))
    new_alt = im.alt_from_prompt(prompt, fallback=fallback) or fallback

    update = {"caption": im.GENERATED_CAPTION}
    # Alt text should describe the picture. The generator used the article
    # title, which describes the article; replace that, empty alt, or JSON.
    weak_alt = (not alt.strip() or im.is_leaked_metadata(alt)
                or plain(alt).lower() in article_titles)
    if new_alt and weak_alt and new_alt != alt:
        update["alt_text"] = new_alt
    if im.is_leaked_metadata(title) or (weak_alt and plain(title).lower() in
                                        {"", plain(alt).lower(), *article_titles}):
        if new_alt and new_alt != title:
            update["title"] = new_alt
    if im.is_leaked_metadata(desc):
        update["description"] = ""
    return {"leaked_in": leaked, "prompt": prompt, "update": update,
            "old": {"caption": caption, "alt_text": alt, "title": title, "description": desc}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="write the changes (default: dry run)")
    ap.add_argument("--purge", action="store_true",
                    help="purge the LiteSpeed page cache and check the live article pages")
    args = ap.parse_args()

    if not (WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    s = session()
    try:
        posts = fetch_all(s, POSTS_READ, {
            "status": "publish,future,draft,pending,private",
            "_fields": "id,title,link,status,featured_media,content"})
        media = fetch_all(s, MEDIA_READ, {
            "_fields": "id,post,title,caption,alt_text,description,source_url"})
    except FetchError as exc:
        logger.error("Could not read the site: %s", exc)
        return 1
    logger.info("Read %d posts and %d media items", len(posts), len(media))

    post_titles = {p["id"]: plain(raw(p.get("title"))) for p in posts}
    featured_of: dict[int, list[dict]] = {}
    for p in posts:
        if p.get("featured_media"):
            featured_of.setdefault(p["featured_media"], []).append(p)

    # ---- media ---------------------------------------------------------
    media_plans = []
    for item in media:
        plan = plan_media_fix(item, post_titles,
                              [post_titles[u["id"]] for u in featured_of.get(item["id"], [])])
        if plan:
            plan["id"] = item["id"]
            plan["post"] = item.get("post")
            plan["source_url"] = item.get("source_url", "")
            media_plans.append(plan)

    # ---- post bodies ---------------------------------------------------
    body_plans, body_manual = [], []
    for p in posts:
        content = raw(p.get("content"))
        if not im.is_leaked_metadata(content):
            continue
        new_content, n = im.fix_content_captions(content)
        if n:
            body_plans.append({"id": p["id"], "title": post_titles[p["id"]],
                               "link": p.get("link"), "fixed": n,
                               "old": content, "new": new_content})
        if im.is_leaked_metadata(new_content):
            body_manual.append({"id": p["id"], "title": post_titles[p["id"]],
                                "link": p.get("link")})

    # ---- report --------------------------------------------------------
    logger.info("=" * 72)
    logger.info("%d attachment(s) with leaked generator JSON", len(media_plans))
    for mp in media_plans:
        users = featured_of.get(mp["id"], [])
        where = "; ".join(f"featured on post {u['id']} '{post_titles[u['id']][:50]}'"
                          for u in users) \
            or (f"uploaded to post {mp['post']}" if mp.get("post") else "not used as a featured image")
        logger.info("- media %s (%s) -> %s", mp["id"], ", ".join(mp["leaked_in"]), where)
        for k, v in mp["update"].items():
            logger.info("    %-11s = %r", k, v)
    logger.info("%d post body/bodies with a leaked caption to fix", len(body_plans))
    for bp in body_plans:
        logger.info("- post %s '%s' (%d caption(s)) %s", bp["id"], bp["title"][:60],
                    bp["fixed"], bp["link"])
    if body_manual:
        logger.warning("%d post(s) still contain generator JSON outside a caption — "
                       "check these by hand:", len(body_manual))
        for bm in body_manual:
            logger.warning("- post %s '%s' %s", bm["id"], bm["title"][:60], bm["link"])

    # Generated featured images also carry the pollinations.ai watermark in
    # the pixels. Listing them, with whether a proper diagram already exists,
    # is the input for deciding which pictures to replace.
    generated_featured = [(mp, u) for mp in media_plans for u in featured_of.get(mp["id"], [])]
    if generated_featured:
        try:
            import diagrams
            has_diagram = lambda t: diagrams.diagram_for(t) is not None  # noqa: E731
        except Exception:  # diagrams needs Pillow; the report must not depend on it
            has_diagram = lambda t: False  # noqa: E731
        logger.info("%d post(s) use a generated (watermarked) featured image:",
                    len(generated_featured))
        for mp, u in generated_featured:
            t = post_titles[u["id"]]
            logger.info("- post %s [%s] '%s'%s", u["id"], u.get("status"), t[:60],
                        "  <- diagram available" if has_diagram(t) else "")

    if not args.execute:
        logger.info("DRY-RUN: nothing written. Re-run with --execute to apply.")
        if args.purge:
            return purge_and_verify(s, posts, media)
        return 0

    # ---- backup, then write -------------------------------------------
    backup = {"site": WP_URL,
              "media": [{"id": mp["id"], "old": mp["old"], "new": mp["update"]} for mp in media_plans],
              "posts": [{"id": bp["id"], "old_content": bp["old"]} for bp in body_plans]}
    with open(BACKUP_FILE, "w", encoding="utf-8") as fh:
        json.dump(backup, fh, ensure_ascii=False, indent=1)
    logger.info("Backup of original values written to %s", BACKUP_FILE)

    changed = failed = 0
    for mp in media_plans:
        r = s.post(f"{MEDIA_WRITE}/{mp['id']}", json=mp["update"], timeout=45)
        if r.status_code == 200 and not im.is_leaked_metadata(raw(r.json().get("caption"))):
            changed += 1
            logger.info("  fixed media %s", mp["id"])
        else:
            failed += 1
            logger.error("  media %s: HTTP %s %s", mp["id"], r.status_code, r.text[:160])
    for bp in body_plans:
        r = s.post(f"{POSTS_WRITE}/{bp['id']}", json={"content": bp["new"]}, timeout=60)
        if r.status_code == 200:
            changed += 1
            logger.info("  fixed captions in post %s", bp["id"])
        else:
            failed += 1
            logger.error("  post %s: HTTP %s %s", bp["id"], r.status_code, r.text[:160])

    logger.info("DONE — changed=%d failed=%d", changed, failed)
    if args.purge or changed:
        if purge_and_verify(s, posts, media):
            failed += 1
    return 1 if failed else 0


def purge_and_verify(s: requests.Session, posts: list[dict], media: list[dict]) -> int:
    """Purge the page cache, then read back every article whose featured image
    is a generated one and confirm the JSON is gone from what readers get.

    The database being clean is not enough: LiteSpeed keeps serving the old
    page until it is purged. Returns 1 if any page still shows the JSON.
    """
    try:
        r = s.post(f"{WP_URL}/wp-json/av/v1/purge", timeout=90,
                   headers={"Cache-Control": "no-cache"})
        logger.info("cache purge: HTTP %s", r.status_code)
    except requests.RequestException as exc:
        logger.warning("cache purge failed (%s)", exc)

    generated = {m["id"] for m in media
                 if plain(raw(m.get("caption"))) in ("", im.GENERATED_CAPTION)}
    to_check = [p for p in posts if p.get("status") == "publish"
                and p.get("featured_media") in generated and p.get("link")]
    bad = 0
    for p in to_check:
        try:
            page = requests.get(p["link"], timeout=60,
                                headers={"Cache-Control": "no-cache",
                                         "User-Agent": "avoltium-fix-captions/1.0"}).text
        except requests.RequestException as exc:
            logger.warning("  could not read %s (%s)", p["link"], exc)
            continue
        # Only keys unique to the Pollinations request, so another plugin's
        # inline JSON on the page cannot raise a false alarm.
        text = html.unescape(page)
        if any(k in text for k in ('"isMature"', '"originalPrompt"', '"trackingData"')):
            bad += 1
            logger.error("  STILL SHOWING JSON: %s", p["link"])
        else:
            logger.info("  clean: %s", p["link"])
    logger.info("live check: %d page(s) read, %d still showing JSON", len(to_check), bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
