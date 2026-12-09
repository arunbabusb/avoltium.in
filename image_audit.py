#!/usr/bin/env python3
"""Look at every featured image and judge it against its own article.

Text rules cannot tell that a "mixed-bed ion exchange" article is illustrated
with a bedroom, or that a picture carries a pollinations.ai watermark, fake
lettering, or equipment no engineer would recognise. A vision model can, so
this sends each featured image together with the article's title and opening
to Gemini and asks what the picture actually shows and whether it fits.

Per post the model returns: what is visible, a 0-10 relevance score, and
flags for a visible watermark/logo, garbled text, and technically wrong or
misleading content. From that:

  replace  relevance <= 3, watermark/logo, garbled text, or technically wrong
  review   relevance 4-5
  ok       otherwise

Dry run (default): report only, writes nothing.

--execute, for each "replace" post, tries in order and keeps the first
candidate that itself passes the same vision check (relevance >= 7, no flags):
  1. the diagram diagrams.py defines for the title
  2. a licensed photograph from image_sourcing
  3. a new Gemini-generated illustration of the system the article discusses,
     metadata stripped, captioned "AI-generated illustration"
If none passes, the post keeps its image and is listed for a human.
It also replaces weak alt text (empty, or just the headline) on images that
stay, with the model's description of what is actually visible.

Originals (featured_media ids, alt text) are saved to image_audit_backup.json,
and a full report to image_audit_report.json and the job summary.

Env: WP_URL, WP_USERNAME, WP_APP_PASSWORD, GEMINI_API_KEY
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import logging
import os
import re
import sys
import time

import requests

import image_dupes as dup
import image_metadata as im

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("image-audit")

WP_URL = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or ""

READ = f"{WP_URL}/wp-json/wp/v2"
WRITE = f"{WP_URL}/?rest_route=/wp/v2"
GEMINI = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Fallbacks only — discover_models() replaces these with what the key can call.
VISION_MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-2.5-flash-lite"]
IMAGE_MODELS = ["gemini-2.5-flash-image", "gemini-2.0-flash-preview-image-generation"]
# Free-tier Gemini allows ~10-15 requests a minute; stay under it.
CALL_GAP_S = 6.5
ACCEPT_RELEVANCE = 7

UA = {"User-Agent": "avoltium-image-audit/1.0"}

VISION_PROMPT = """You are the picture editor of Avoltium, an engineering consultancy website
about green hydrogen, electrolysers, balance of plant, pumps, valves and water treatment.
Readers are engineers, so a wrong or fake-looking picture costs credibility.

Article title: {title}
Article opening: {summary}

Judge the attached image as the featured image for THIS article.
Return only JSON with these keys:
  "depicts": one plain sentence saying what is actually visible,
  "relevance": integer 0-10 (10 = shows the equipment/system/subject the article is about;
               6-7 = a correct but generic hydrogen/energy/industrial scene;
               3 = only loosely related; 0 = unrelated, or a literal misreading of a word
               in the headline such as a ship for "ships" or a bed for "mixed bed"),
  "watermark_or_logo": true if any visible watermark, stock-site mark, AI-service mark
               (e.g. "pollinations.ai") or unrelated brand logo appears,
  "garbled_text": true if the image contains fake, misspelled or nonsense lettering,
               labels, gauges or numbers,
  "technically_wrong": true if an engineer would see the equipment as physically
               implausible or misleading for this subject,
  "is_chart_or_text_heavy": true if the image is mainly a chart, diagram, table, infographic,
               screenshot or text card (these become unreadable when the site crops them),
  "visual_quality": integer 0-10 (10 = sharp, well lit, attractive, professional photograph
               an engineer would be glad to see on a magazine cover; 6 = clean and pleasant;
               3 = dull, dark, blurry, cluttered or low resolution),
  "alt_text": under 125 characters, a factual description of what is visible
               (no "image of", no marketing words),
  "problems": short string, empty if none."""


# ── helpers ──────────────────────────────────────────────────────────────────

def session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update(UA)
    return s


def plain(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def fetch_all(s, path: str, params: dict) -> list[dict]:
    out, page = [], 1
    while True:
        r = s.get(f"{READ}{path}", params={**params, "per_page": 100, "page": page}, timeout=60)
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def image_url(media: dict) -> str:
    """A mid-size rendition: plenty for judging, a fraction of the bytes."""
    sizes = (media.get("media_details") or {}).get("sizes") or {}
    for k in ("medium_large", "large", "full"):
        if sizes.get(k, {}).get("source_url"):
            return sizes[k]["source_url"]
    return media.get("source_url", "")


def download(url: str) -> bytes | None:
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                return r.content
        except requests.RequestException:
            pass
        time.sleep(5 * (attempt + 1))
    return None


# Hashes of every photograph already used as a featured image, so a replacement
# is never a picture another post already carries (9 Dec 2026: one tank photo
# was the featured image of four India/policy posts).
USED_HASHES: list[int] = []


def photo_hashes(s, posts) -> dict:
    """post id -> picture hash for each post whose featured image is a photograph.

    Oldest post first, so the first post in a group of repeats is the one that
    keeps the picture.
    """
    out = {}
    for p in reversed(posts):
        mid = p.get("featured_media")
        if not mid:
            continue
        r = wp_get(s, f"{READ}/media/{mid}", params={"_fields": "id,source_url,media_details"})
        if r is None or r.status_code != 200:
            continue
        m = r.json()
        if dup.is_own_graphic(m.get("source_url", "")):
            continue
        data = download(image_url(m))
        h = dup.dhash(data) if data else None
        if h is not None:
            out[p["id"]] = h
        time.sleep(0.5)
    return out


def wp_get(s: requests.Session, url: str, **kw) -> requests.Response | None:
    """GET with retries: the host drops connections under a burst of requests."""
    for attempt in range(4):
        try:
            r = s.get(url, timeout=60, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException as exc:
            logger.info("    retry %s after %s", url.rsplit("/", 1)[-1], type(exc).__name__)
        time.sleep(5 * (attempt + 1))
    return None


def discover_models() -> None:
    """Replace the model lists with what this API key can actually call.

    Hard-coded model names go stale: by Nov 2026 gemini-2.0-flash and
    gemini-2.5-flash both answered 404. ListModels is the source of truth.
    """
    global VISION_MODELS, IMAGE_MODELS
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         params={"key": GEMINI_API_KEY, "pageSize": 200}, timeout=30)
        models = [m for m in r.json().get("models", [])
                  if "generateContent" in m.get("supportedGenerationMethods", [])]
    except (requests.RequestException, ValueError):
        logger.warning("ListModels failed; keeping the built-in model names")
        return
    names = [m["name"].split("/", 1)[-1] for m in models]
    logger.info("Gemini models available: %s", ", ".join(names))

    def rank(n: str) -> tuple:
        ver = [int(x) for x in re.findall(r"(\d+)(?:\.(\d+))?", n)[0] if x] if re.search(r"\d", n) else [0]
        return (("preview" not in n and "exp" not in n), "latest" in n, ver)

    skip = ("image", "tts", "audio", "live", "embedding", "thinking", "native", "lite", "computer", "robotics")
    vision = sorted((n for n in names if "flash" in n and not any(k in n for k in skip)),
                    key=rank, reverse=True)
    lite = sorted((n for n in names if "flash-lite" in n and "image" not in n), key=rank, reverse=True)
    pro = sorted((n for n in names if "pro" in n and not any(k in n for k in skip)), key=rank, reverse=True)
    image = sorted((n for n in names if "image" in n and ("flash" in n or "gemini" in n)
                    and "imagen" not in n), key=rank, reverse=True)
    if vision or lite or pro:
        VISION_MODELS = (vision[:3] + lite[:1] + pro[:1]) or VISION_MODELS
    if image:
        IMAGE_MODELS = image[:3]
    logger.info("Using vision models %s; image models %s", VISION_MODELS, IMAGE_MODELS)


_DEAD: set[str] = set()


def _gemini(model: str, payload: dict) -> dict | None:
    """One generateContent call. A model that is missing or out of quota is
    remembered as dead for the rest of the run instead of being retried for
    every post — that retry loop made a 4-post test take 25 minutes."""
    if model in _DEAD:
        return None
    for attempt in range(2):
        try:
            r = requests.post(GEMINI.format(model=model), params={"key": GEMINI_API_KEY},
                              json=payload, timeout=90)
        except requests.RequestException as exc:
            logger.warning("    %s: %s", model, exc)
            return None
        if r.status_code == 200:
            return r.json()
        body = r.text[:300]
        if r.status_code in (400, 403, 404) or (r.status_code == 429 and
                                                ("PerDay" in body or "limit: 0" in body)):
            logger.warning("    %s: HTTP %s — skipping this model for the run", model, r.status_code)
            _DEAD.add(model)
            return None
        if r.status_code in (429, 500, 503) and attempt == 0:
            time.sleep(8)
            continue
        logger.warning("    %s: HTTP %s", model, r.status_code)
        return None
    return None


def vision_check(image: bytes, title: str, summary: str) -> dict | None:
    """The model's verdict on `image` for this article, or None if no model answered."""
    mime = "image/png" if image[:4] == b"\x89PNG" else "image/jpeg"
    payload = {
        "contents": [{"parts": [
            {"text": VISION_PROMPT.format(title=title, summary=summary[:700])},
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode()}},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
    }
    for model in list(VISION_MODELS):
        if model in _DEAD:
            continue
        time.sleep(CALL_GAP_S)
        data = _gemini(model, payload)
        if not data:
            continue
        try:
            # Thinking models put a thought part first; parts[0] alone was not
            # the answer. Join the non-thought text parts.
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            v = json.loads(text)
            if isinstance(v, list):
                v = v[0]
            v["relevance"] = int(v.get("relevance", 0))
            v["model"] = model
            # Sticky: the model that answered goes first next time.
            if VISION_MODELS[0] != model:
                VISION_MODELS.remove(model)
                VISION_MODELS.insert(0, model)
            return v
        except (KeyError, IndexError, ValueError, TypeError):
            continue
    return None


# A featured image must also look good and survive the theme's crops (Arun,
# 21 Nov 2026: "picture selection ... very not clear"; "let there be a picture
# of a beautiful PEM electrolyser").
MIN_VISUAL_QUALITY = 6


def verdict(v: dict | None) -> str:
    if v is None:
        return "unchecked"
    if (v["relevance"] <= 3 or v.get("watermark_or_logo") or v.get("garbled_text")
            or v.get("technically_wrong") or v.get("is_chart_or_text_heavy")
            or int(v.get("visual_quality", 10) or 0) <= 3):
        return "replace"
    if v["relevance"] <= 5:
        return "review"
    return "ok"


def passes(v: dict | None) -> bool:
    return bool(v) and v["relevance"] >= ACCEPT_RELEVANCE and not (
        v.get("watermark_or_logo") or v.get("garbled_text") or v.get("technically_wrong")
        or v.get("is_chart_or_text_heavy")) and int(v.get("visual_quality", 10) or 0) >= MIN_VISUAL_QUALITY


def hero_prompt(title: str, subject: str = "", summary: str = "") -> str:
    """The brief for a featured picture: the article's own subject, shot beautifully."""
    subject = re.sub(r",?\s*(photorealistic industrial engineering photograph|clean modern 3D "
                     r"illustration)[^.]*$", "", subject or "", flags=re.I).strip()
    illustration = "illustration" in (subject + title).lower() or bool(
        re.search(r"\b(AI|LLM|Language Model|Prompt|Machine Learning|Lesson|RAG|Agents?)\b", title))
    style = ("A beautiful, high-end 3D render with clean modern lighting and depth, like the cover "
             "of a technology magazine." if illustration else
             "A beautiful, high-end professional photograph, like the cover of an engineering "
             "magazine: a hero shot of the real equipment in a clean, modern facility, soft natural "
             "light with depth, sharp focus on the subject, rich realistic detail in the materials "
             "(stainless steel, titanium, painted cast iron, piping and cabling as appropriate).")
    return (f"{style} It illustrates an article titled \"{title}\". "
            f"Subject: {subject or title}. "
            + (f"Context: {summary[:300]} " if summary else "")
            + "Show what an expert engineer would recognise as correct and realistic for this "
            "subject. 16:9 landscape, the subject centred with space around it. Absolutely no text, "
            "letters, numbers, labels, logos, brand names, flags or watermarks anywhere, and no "
            "people's faces.")


def generate_image(title: str, summary: str, subject: str = "") -> bytes | None:
    """A new picture of the subject the article is about, with no text in it."""
    prompt = hero_prompt(title, subject, summary)
    payload = {"contents": [{"parts": [{"text": prompt}]}],
               "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    for model in IMAGE_MODELS:
        if model in _DEAD:
            continue
        time.sleep(CALL_GAP_S)
        data = _gemini(model, payload)
        if not data:
            continue
        for cand in data.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                d = part.get("inlineData") or part.get("inline_data")
                if d and d.get("data"):
                    return im.strip_metadata(base64.b64decode(d["data"]))
    return None


# Short photo-search subjects per article. Commons search treats a whole
# headline as a conjunction and finds nothing; two or three words find real
# plant photography (see generate_article._image_search_subjects).
PHOTO_SUBJECTS = {
    "bipolar plate": ["bipolar plate", "fuel cell stack", "electrolyser stack"],
    "hydrogen gas drying": ["pressure swing adsorption", "adsorption dryer", "gas dryer"],
    "oxygen side management": ["electrolysis plant", "electrolyser", "gas separator"],
    "electrolyzer commissioning": ["electrolyser", "electrolysis plant", "hydrogen plant"],
    "hydrogen liquefaction": ["liquid hydrogen tank", "hydrogen liquefaction", "Kawasaki hydrogen"],
    "greenzo": ["electrolyser", "alkaline electrolyser", "hydrogen electrolyser"],
    "thyssenkrupp": ["thyssenkrupp nucera", "alkaline electrolyser", "electrolyser"],
    "rectifier": ["thyristor rectifier", "power rectifier", "industrial rectifier"],
    "hydrogen pipeline": ["hydrogen pipeline", "gas pipeline construction", "pipeline welding"],
    "gasket and sealing": ["gasket", "flange gasket", "o-ring seal"],
    "paradip": ["Paradip Port", "Paradip", "port jetty"],
    "data centre": ["data center", "server room", "data centre"],
    "seashuttle": ["hydrogen ship", "gas carrier ship", "liquefied gas carrier"],
    # 22 Nov 2026: broader phrases that free photo libraries (Pexels, Pixabay)
    # actually have, so more posts get a real photo instead of a cover card.
    "natural hydrogen": ["drilling rig", "gas well drilling", "geology rock layers"],
    "pem": ["fuel cell", "hydrogen fuel cell", "electrolysis laboratory"],
    "aem": ["electrolysis laboratory", "hydrogen fuel cell", "chemistry laboratory"],
    "koh": ["chemistry laboratory", "chemical plant", "laboratory glassware"],
    "lye": ["chemical plant pipes", "industrial pump", "chemical plant"],
    "iso 22734": ["hydrogen plant", "industrial safety", "gas plant"],
    "electroly": ["hydrogen plant", "electrolysis", "hydrogen tank"],
    "hydrogen": ["hydrogen tank", "hydrogen plant", "hydrogen fuel station"],
    "ammonia": ["ammonia plant", "chemical plant", "fertilizer plant"],
    "toc": ["water laboratory", "water treatment plant", "water quality testing"],
    "feedwater": ["water treatment plant", "reverse osmosis", "water filtration"],
    "water": ["water treatment plant", "water filtration", "reverse osmosis"],
    "npsh": ["centrifugal pump", "industrial pump", "pump station"],
    "pump": ["industrial pump", "centrifugal pump", "pump station"],
    "valve": ["industrial valve", "pipeline valve", "ball valve"],
    "emission": ["industrial valve", "gas leak detection", "pipeline"],
    "casting": ["metal casting foundry", "foundry", "molten metal"],
    "machin": ["cnc machining", "lathe machining", "metalworking"],
    "weld": ["welding", "pipe welding", "welder"],
    "test": ["pressure gauge", "quality inspection", "industrial testing"],
    "supply": ["shipping containers port", "warehouse logistics", "cargo ship"],
    "llm": ["artificial intelligence", "computer code screen", "data center"],
    " ai ": ["artificial intelligence", "robot arm factory", "engineer laptop"],
    "machine learning": ["artificial intelligence", "data analytics screen", "robot arm factory"],
}


def _subjects(title: str) -> list[str]:
    t = f" {title.lower()} "
    out = []
    for key, subs in PHOTO_SUBJECTS.items():
        if key in t:
            out.extend(subs)
    return out + [title]


def candidates(title: str, summary: str, subject: str = ""):
    """Yield (kind, bytes, filename, caption) replacement candidates, best first.

    No diagrams or infographics: as featured images the theme crops them to
    unreadable strips (21 Nov 2026). Charts belong in the article body.
    """
    import cover_cards
    import image_sourcing
    from backfill_images import FetchError, download_image, slugify

    hits, seen = [], set()
    for subj in _subjects(title):
        try:
            # Search on the short subject; judge relevance against the article.
            found = image_sourcing.find_images(subj, f"{title} {summary[:300]}")
        except Exception as exc:
            logger.info("    photo search failed on %r (%s)", subj, exc)
            continue
        for h in found:
            if h.url not in seen:
                seen.add(h.url)
                hits.append(h)
                logger.info("    photo via %r: %s [%s, %s]", subj, h.title[:50], h.source, h.licence)
    # Free sources (Commons, Openverse, Pexels, Pixabay); each still has to
    # pass the vision check in _replace before it is used.
    for hit in hits[:6]:
        try:
            data = download_image(hit.url, image_sourcing.USER_AGENT)
            h = dup.dhash(data)
            if h is not None and dup.is_near(h, USED_HASHES):
                logger.info("    photo already used on another post — skipped: %s", hit.title[:50])
                continue
            ext = "png" if hit.url.lower().endswith(".png") else "jpg"
            yield "photo", data, f"{slugify(title)}.{ext}", plain(hit.credit_text())
        except (FetchError, requests.RequestException) as exc:
            logger.info("    photo fetch failed (%s)", exc)
    for _ in range(2):   # two tries: a second render is often the better one
        gen = generate_image(title, summary, subject)
        if gen:
            yield "generated", gen, f"{slugify(title)}-illustration.jpg", im.GENERATED_CAPTION
    yield "card", cover_cards.png_bytes(title, logo=cover_cards.site_logo(WP_URL)), \
        f"{slugify(title)}-cover.png", ""


def _replace(s, p, title, summary, row, backup, args, replaced, failed):
    """Find the first candidate that passes and (with --execute) make it the featured image.

    With --preview, every candidate tried is saved to image_previews/ so a
    person can look before anything changes on the site.
    """
    from backfill_images import compress, upload
    for n, (kind, data, fname, caption) in enumerate(candidates(title, summary), 1):
        if kind == "card" and row.get("is_card"):
            logger.info("    no photo passed; the cover card stays.")
            break
        if kind == "card":
            import cover_cards
            cv = {"relevance": 10, "alt_text": cover_cards.alt_text(title), "visual_quality": 10}
        else:
            cv = vision_check(data, title, summary)
        ok = passes(cv)
        logger.info("    candidate %s: rel=%s q=%s %s", kind, cv and cv.get("relevance"),
                    cv and cv.get("visual_quality"), "ACCEPT" if ok else "reject")
        if args.preview:
            ext = "png" if data[:4] == b"\x89PNG" else "jpg"
            with open(f"image_previews/{p['id']}-{n}-{kind}-{'ok' if ok else 'no'}.{ext}", "wb") as fh:
                fh.write(data)
        if not ok:
            continue
        row["would_use"] = {"kind": kind, "check": cv}
        if not args.execute:
            return replaced, failed
        try:
            data, mime, fname = compress(data, fname)
        except Exception as exc:
            logger.info("    compress rejected candidate (%s)", exc)
            continue
        if kind == "generated":
            data = im.strip_metadata(data)
        mid = upload(s, data, fname, mime, (cv.get("alt_text") or title)[:125], caption)
        if not mid:
            continue
        w = s.post(f"{WRITE}/posts/{p['id']}", json={"featured_media": mid}, timeout=60)
        if w.status_code == 200:
            backup["featured"][p["id"]] = p.get("featured_media")
            if kind == "photo":
                nh = dup.dhash(data)
                if nh is not None:
                    USED_HASHES.append(nh)
            row["replaced_with"] = {"kind": kind, "media": mid, "check": cv}
            logger.info("    replaced with %s (media %s)", kind, mid)
            return replaced + 1, failed
        failed += 1
    row["needs_human"] = True
    logger.warning("    no candidate passed — left for a human")
    return replaced, failed


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="audit at most N posts (0 = all)")
    ap.add_argument("--offset", type=int, default=0, help="skip the first N posts (batches)")
    ap.add_argument("--photos-for-cards", action="store_true",
                    help="posts showing our cover card: switch to a real photo if one passes")
    ap.add_argument("--only", default="", help="substring filter on the title; '|' separates several")
    ap.add_argument("--preview", action="store_true",
                    help="find replacements and save them to image_previews/, change nothing")
    ap.add_argument("--force-replace", action="store_true",
                    help="with --execute: replace every selected post's image (the audit "
                         "already judged them), instead of re-deciding from a fresh verdict")
    args = ap.parse_args()
    if not (WP_USERNAME and WP_APP_PASSWORD and GEMINI_API_KEY):
        logger.error("Missing WP credentials or GEMINI_API_KEY")
        return 2

    discover_models()
    s = session()
    posts = fetch_all(s, "/posts", {"status": "publish",
                                    "_fields": "id,title,link,featured_media,excerpt,content"})
    # Same photograph on several posts: judged across the whole site, before
    # --only narrows the list, so a single-title run still knows what is taken.
    photo_hash = photo_hashes(s, posts)
    USED_HASHES.extend(photo_hash.values())
    repeats = {}
    for grp in dup.group_duplicates(list(photo_hash.items())):
        for pid in grp[1:]:
            repeats[pid] = len(grp) - 1
    if repeats:
        logger.info("%d post(s) repeat a photograph used on an older post", len(repeats))
    if args.only:
        wanted = [w.strip().lower() for w in args.only.split("|") if w.strip()]
        posts = [p for p in posts
                 if any(w in plain(p["title"]["rendered"]).lower() for w in wanted)]
    posts = posts[args.offset:]
    if args.limit:
        posts = posts[:args.limit]
    logger.info("Auditing %d published post(s)", len(posts))

    report, backup = [], {"featured": {}, "alt": {}}
    replaced = alt_fixed = failed = 0
    # One stock scene on several unrelated posts reads as filler (21 Nov 2026:
    # a hydrogen-site photo on a water-chemistry guide). Shared = replace.
    shared = {}
    for p in posts:
        if p.get("featured_media"):
            shared[p["featured_media"]] = shared.get(p["featured_media"], 0) + 1
    os.makedirs("image_previews", exist_ok=True)
    for p in posts:
        title = plain(p["title"]["rendered"])
        summary = plain(p.get("excerpt", {}).get("rendered")) or plain(p["content"]["rendered"])[:700]
        row = {"post": p["id"], "title": title, "link": p.get("link"), "media": p.get("featured_media")}
        if not p.get("featured_media"):
            row["verdict"] = "no image"
            report.append(row)
            logger.info("[NO IMAGE] %s", title[:60])
            if args.execute or args.preview:
                replaced, failed = _replace(s, p, title, summary, row, backup, args, replaced, failed)
            continue
        r = wp_get(s, f"{READ}/media/{p['featured_media']}", params={"context": "edit"})
        if r is None or r.status_code != 200:
            row["verdict"] = "media unreadable"
            report.append(row)
            continue
        media = r.json()
        time.sleep(1.5)  # be gentle with the host between posts
        if args.photos_for_cards and "-cover" in (media.get("source_url") or ""):
            # Our own cover card: try for a real photo; keep the card if none passes.
            row.update(verdict="card", is_card=True)
            report.append(row)
            logger.info("[CARD] %s — looking for a real photo", title[:60])
            if args.execute or args.preview:
                replaced, failed = _replace(s, p, title, summary, row, backup, args, replaced, failed)
            continue
        img = download(image_url(media))
        v = vision_check(img, title, summary) if img else None
        row.update(verdict=verdict(v), check=v, alt=media.get("alt_text", ""))
        if (shared.get(p["featured_media"], 0) > 1 or p["id"] in repeats) \
                and row["verdict"] != "unchecked":
            row["verdict"] = "replace"
            row["shared_with"] = max(shared.get(p["featured_media"], 1) - 1,
                                     repeats.get(p["id"], 0))
        report.append(row)
        logger.info("[%s] %s  rel=%s (%s)%s%s  — %s", row["verdict"].upper(), title[:60],
                    v and v["relevance"], (v or {}).get("model", "-"),
                    " WATERMARK" if v and v.get("watermark_or_logo") else "",
                    " FAKE-TEXT" if v and v.get("garbled_text") else "",
                    (v or {}).get("depicts", "")[:110])
        if not (args.execute or args.preview) or v is None:
            continue

        if row["verdict"] == "replace" or (args.force_replace and args.only):
            replaced, failed = _replace(s, p, title, summary, row, backup, args, replaced, failed)
            continue
        if not args.execute:
            continue

        # Image stays: fix weak alt text with what is actually visible.
        alt = plain(media.get("alt_text", ""))
        if v.get("alt_text") and (not alt or alt.lower() == title.lower()
                                  or im.is_leaked_metadata(alt)):
            w = s.post(f"{WRITE}/media/{media['id']}", json={"alt_text": v["alt_text"][:125]},
                       timeout=45)
            if w.status_code == 200:
                backup["alt"][media["id"]] = media.get("alt_text", "")
                alt_fixed += 1
            else:
                failed += 1

    with open("image_audit_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    if args.execute:
        with open("image_audit_backup.json", "w", encoding="utf-8") as fh:
            json.dump(backup, fh, indent=1)
        try:
            s.post(f"{WP_URL}/wp-json/av/v1/purge", timeout=90)
        except requests.RequestException:
            pass

    counts = {}
    for row in report:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    logger.info("SUMMARY %s | replaced=%d alt_fixed=%d failed=%d", counts, replaced, alt_fixed, failed)
    write_summary(report, counts, replaced, alt_fixed, args.execute)
    return 1 if failed else 0


def write_summary(report, counts, replaced, alt_fixed, executed) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = ["# Image audit", "",
             f"Mode: **{'EXECUTE' if executed else 'report only'}** · "
             + " · ".join(f"{k}: {v}" for k, v in sorted(counts.items()))
             + f" · replaced: {replaced} · alt fixed: {alt_fixed}", "",
             "| Verdict | Article | Relevance | Flags | What the image shows |",
             "|---|---|---|---|---|"]
    order = {"replace": 0, "review": 1, "unchecked": 2, "no image": 3, "ok": 4}
    for row in sorted(report, key=lambda r: order.get(r["verdict"], 5)):
        v = row.get("check") or {}
        flags = ", ".join(f for f, k in (("watermark", "watermark_or_logo"),
                                         ("fake text", "garbled_text"),
                                         ("wrong", "technically_wrong")) if v.get(k))
        done = f" → **{row['replaced_with']['kind']}**" if row.get("replaced_with") else \
            (" → needs human" if row.get("needs_human") else "")
        lines.append(f"| {row['verdict']}{done} | [{row['title'][:70]}]({row.get('link')}) | "
                     f"{v.get('relevance', '')} | {flags} | {(v.get('depicts') or '')[:120]} |")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
