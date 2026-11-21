#!/usr/bin/env python3
"""Replace wrong featured images on already-published posts.

The generated images are live. The Electrodeionization article carries a
photograph of a bed, because FLUX read "mixed-bed ion exchange ... room" as a
bedroom. Fixing the pipeline stops new ones; it does nothing for the 46 posts
already published.

Order of preference per post, matching how the pipeline now works:
  1. A generated diagram, when diagrams.py defines one for the title. For a
     process article a correct schematic beats any photograph.
  2. A real licensed photograph via image_sourcing, which refuses anything it
     cannot tie back to the article and returns None rather than guessing.
  3. Nothing. The existing image stays. A post is left alone rather than given
     a second wrong picture.

Dry run by default. --execute uploads and reassigns.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD
"""

from __future__ import annotations

import argparse
import html
import io
import logging
import os
import re
import sys
import urllib.parse

import requests

import diagrams
import image_sourcing

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("backfill")

WP_URL = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""

POSTS_READ = f"{WP_URL}/wp-json/wp/v2/posts"
POSTS_WRITE = f"{WP_URL}/?rest_route=/wp/v2/posts"
MEDIA_WRITE = f"{WP_URL}/?rest_route=/wp/v2/media"
MEDIA_READ = f"{WP_URL}/wp-json/wp/v2/media"

# Nothing legitimate on Commons or Openverse is anywhere near this, and the
# whole body is held in memory before it is decoded.
MAX_DOWNLOAD_BYTES = 40 * 1024 * 1024

# A byte limit does not bound memory: a highly compressible image decodes to
# width * height * 3 bytes however small the file was. Pillow warns past its
# own default and only raises at twice that, so set an explicit ceiling. A
# 60-megapixel photograph is far larger than anything this site publishes.
MAX_IMAGE_PIXELS = 60_000_000

# The URL comes from a third-party search response, and requests follows
# redirects by default, so without this the host can be pointed at anything
# reachable from the machine — including link-local metadata endpoints.
ALLOWED_IMAGE_HOSTS = (
    "upload.wikimedia.org",
    "commons.wikimedia.org",
    "api.openverse.org",
    "openverse.org",
    "staticflickr.com",      # most of Openverse's pool
    "images.pexels.com",
    "pixabay.com",           # cdn.pixabay.com
)


def _host_allowed(url: str) -> bool:
    """Whether `url` is https on one of the hosts images may come from."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in ALLOWED_IMAGE_HOSTS)


class FetchError(RuntimeError):
    """A remote read failed or returned something unusable.

    Raised both when a page of results cannot be read — leaving the list on
    hand incomplete — and when a candidate image is rejected.
    """


def download_image(url: str, user_agent: str, timeout: int = 90) -> bytes:
    """Fetch an image, bounded in size and verified to actually be an image.

    Both guards matter because the URL comes from a third-party search result.
    A 404 or a rate-limit page is served as HTML with a 200 often enough that
    checking the status alone is not sufficient, and an unbounded read of a
    remote body into memory is a denial of service waiting to be pointed at
    the wrong link.

    Raises FetchError on anything that is not a decodable image.
    """
    if not _host_allowed(url):
        raise FetchError(f"host not in the image allowlist: {url[:80]}")
    # allow_redirects=False because a 302 to an internal address would be
    # followed before any of the checks above could see the new URL.
    with requests.get(url, timeout=timeout, stream=True, allow_redirects=False,
                      headers={"User-Agent": user_agent}) as r:
        if r.is_redirect or r.is_permanent_redirect:
            raise FetchError(f"refused to follow a redirect to "
                             f"{r.headers.get('Location', '?')[:80]}")
        if r.status_code != 200:
            raise FetchError(f"HTTP {r.status_code}")
        chunks, total = [], 0
        for chunk in r.iter_content(64 * 1024):
            total += len(chunk)
            if total > MAX_DOWNLOAD_BYTES:
                raise FetchError(f"larger than {MAX_DOWNLOAD_BYTES // (1024 * 1024)} MB")
            chunks.append(chunk)
    data = b"".join(chunks)
    if len(data) < 10_000:
        raise FetchError(f"only {len(data)} bytes")
    verify_image(data)
    return data


def verify_image(data: bytes) -> None:
    """Raise FetchError unless `data` is a decodable image of sane dimensions.

    The size check happens before verify() and before anything calls
    convert("RGB"), because the header is enough to know the dimensions and
    the decode is what would allocate the memory.
    """
    from PIL import Image as _Image
    try:
        im = _Image.open(io.BytesIO(data))
        pixels = im.width * im.height
        if pixels > MAX_IMAGE_PIXELS:
            raise FetchError(f"{im.width}x{im.height} is {pixels / 1e6:.0f} MP, "
                             f"over the {MAX_IMAGE_PIXELS / 1e6:.0f} MP limit")
        im.verify()
    except FetchError:
        raise
    except Exception as exc:
        raise FetchError(f"not a decodable image ({exc})") from exc


def session() -> requests.Session:
    """A requests session carrying the WordPress application-password auth."""
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": "avoltium-backfill/1.0"})
    return s


def slugify(text: str, limit: int = 48) -> str:
    """Lowercase hyphenated slug for a filename, capped at `limit` characters.

    The result is public: WordPress serves the uploaded file at a URL built
    from this, so a working title leaks if it is passed in here.
    """
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return (s[:limit].rstrip("-")) or "figure"


def fetch_posts(s: requests.Session, per_page: int = 100):
    """Every published post with the fields this script needs, paginated.

    Raises FetchError if any page fails. Returning what had been collected so
    far let a failure on page two look like a short site: the run would report
    success having quietly skipped every post after the hundredth.
    """
    out, page = [], 1
    while True:
        r = s.get(POSTS_READ, params={"per_page": per_page, "page": page,
                                      "_fields": "id,title,link,featured_media"},
                  timeout=45)
        if r.status_code != 200:
            raise FetchError(f"page {page} of posts: HTTP {r.status_code}")
        batch = r.json()
        if not batch:
            break
        out.extend(batch)
        if len(batch) < per_page:
            break
        page += 1
    return out


# The theme renders featured images at 1024px wide, so anything larger is
# bytes the browser downloads and discards. Measured on the one photo this
# backfill sourced: 1600px q82 gave 718 KB, 1024px q78 gives 294 KB — 59% less
# for no difference at display size.
MAX_UPLOAD_WIDTH = 1024
JPEG_QUALITY = 78


def compress(data: bytes, filename: str) -> tuple[bytes, str, str]:
    """Downscale and re-encode before upload.

    A featured image is the largest asset on an article page. Wikimedia serves
    originals straight from a camera — the first candidate here was 1,211 KB,
    which would have been the heaviest thing on a site whose mobile speed is
    already the open complaint. Photos become JPEG at 1600px; diagrams stay
    PNG because they are line art and text, where JPEG ringing is visible and
    PNG is already small.
    """
    from PIL import Image as _Image
    # Both branches, not just the PNG one. convert("RGB") below allocates on
    # the decoded dimensions, so the pixel ceiling has to clear before it —
    # and verifying only the branch that does no decoding was backwards.
    # Callers reaching here through download_image have already been checked;
    # a header parse is cheap enough not to care.
    verify_image(data)
    if filename.lower().endswith(".png"):
        # Diagrams are rendered here and are already ~45 KB, so there is
        # nothing to gain by re-encoding.
        return data, "image/png", filename
    try:
        im = _Image.open(io.BytesIO(data))
        im = im.convert("RGB")
        if im.width > MAX_UPLOAD_WIDTH:
            im = im.resize((MAX_UPLOAD_WIDTH,
                            round(im.height * MAX_UPLOAD_WIDTH / im.width)),
                           _Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        out = buf.getvalue()
        if len(out) < len(data):
            return out, "image/jpeg", re.sub(r"\.[a-z]+$", ".jpg", filename)
    except Exception as exc:
        logger.warning("  compress failed (%s); uploading original", exc)
    return data, "image/jpeg", filename


def upload(s: requests.Session, data: bytes, filename: str, mime: str,
           alt: str, caption: str = "") -> int | None:
    """Upload bytes to the media library and return the new attachment id.

    Returns None when the upload is rejected, so the caller can skip the post
    rather than assign a featured image that does not exist. The metadata
    write counts as part of the upload: an attachment with no alt text is
    inaccessible, and for a CC BY image the caption is the licence condition,
    so an attachment missing either is not a usable result.
    """
    r = s.post(MEDIA_WRITE, data=data, timeout=120, headers={
        "Content-Type": mime,
        "Content-Disposition": f'attachment; filename="{filename}"',
    })
    if r.status_code not in (200, 201):
        logger.error("  upload failed: HTTP %s — %s", r.status_code, r.text[:160])
        return None
    media_id = r.json().get("id")
    # Alt text is set in a second call: the upload endpoint takes the binary as
    # the body, so there is nowhere to put metadata in the same request.
    meta = s.post(f"{MEDIA_WRITE}/{media_id}", json={"alt_text": alt, "caption": caption},
                  timeout=45)
    if meta.status_code != 200:
        meta = s.post(f"{MEDIA_WRITE}/{media_id}", json={"alt_text": alt, "caption": caption},
                      timeout=45)
    if meta.status_code != 200:
        # Leaving the attachment behind would put an uncredited image in the
        # library for someone to find and use later, which is the failure this
        # is guarding against in the first place.
        logger.error("  metadata write failed: HTTP %s — deleting attachment %s",
                     meta.status_code, media_id)
        s.delete(f"{MEDIA_WRITE}/{media_id}", params={"force": "true"}, timeout=45)
        return None
    return media_id


def plain_title(post) -> str:
    """The post title with HTML tags and entities removed."""
    return html.unescape(re.sub(r"<[^>]+>", "", post["title"]["rendered"])).strip()


def main() -> int:
    """Assign a diagram or a licensed photo to every post that has no image.

    Dry run by default; `--execute` performs the uploads.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="0 = all matching posts")
    ap.add_argument("--only", default="", help="substring filter on the title")
    args = ap.parse_args()

    if not (WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2

    s = session()
    try:
        posts = fetch_posts(s)
    except FetchError as exc:
        logger.error("Could not read the post list: %s", exc)
        return 1
    logger.info("Fetched %d posts", len(posts))

    planned = []
    for p in posts:
        # Backfill means backfill. Without this the script re-images posts
        # that already have one, replacing images a human chose and leaving a
        # duplicate attachment behind on every run.
        if p.get("featured_media"):
            continue
        title = plain_title(p)
        if args.only and args.only.lower() not in title.lower():
            continue
        if diagrams.diagram_for(title) is not None:
            planned.append((p, title, "diagram", None))
            continue
        hit = image_sourcing.find_image(title)
        if hit is not None:
            planned.append((p, title, "photo", hit))
        # else: left alone deliberately.

    logger.info("%d post(s) have a better image available", len(planned))
    if args.limit:
        planned = planned[:args.limit]

    changed = failed = 0
    for post, title, kind, hit in planned:
        logger.info("[%s] %s", kind, title[:66])

        if kind == "diagram":
            dg = diagrams.diagram_for(title)
            buf = io.BytesIO()
            diagrams.render(dg).save(buf, "PNG", optimize=True)
            data, mime = buf.getvalue(), "image/png"
            filename = f"{slugify(dg.title)}.png"
            alt = dg.title
            caption = dg.caption
        else:
            try:
                data = download_image(hit.url, image_sourcing.USER_AGENT)
            except (FetchError, requests.RequestException) as exc:
                logger.error("  fetch failed: %s", exc)
                failed += 1
                continue
            mime = "image/png" if hit.url.lower().endswith(".png") else "image/jpeg"
            filename = f"{slugify(title)}.{'png' if mime.endswith('png') else 'jpg'}"
            alt = hit.title or title
            # Attribution rides with the image so the credit cannot be lost if
            # the post body is later rewritten.
            caption = hit.credit_text()

        before = len(data)
        try:
            data, mime, filename = compress(data, filename)
        except FetchError as exc:
            logger.error("  rejected: %s", exc)
            failed += 1
            continue
        if len(data) != before:
            logger.info("  compressed %d KB -> %d KB", before // 1024, len(data) // 1024)

        if not args.execute:
            logger.info("  [DRY-RUN] would upload %s (%d KB) and reassign", filename, len(data) // 1024)
            continue

        media_id = upload(s, data, filename, mime, alt, caption)
        if not media_id:
            failed += 1
            continue
        r = s.post(f"{POSTS_WRITE}/{post['id']}", json={"featured_media": media_id}, timeout=60)
        if r.status_code == 200:
            logger.info("  set media %s on post %s", media_id, post["id"])
            changed += 1
        else:
            logger.error("  reassign failed: HTTP %s", r.status_code)
            failed += 1

    logger.info("DONE — mode=%s changed=%d failed=%d candidates=%d",
                "EXECUTE" if args.execute else "DRY-RUN", changed, failed, len(planned))
    if not args.execute:
        logger.info("Nothing written. Re-run with --execute.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
