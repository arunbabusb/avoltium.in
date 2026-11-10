#!/usr/bin/env python3
"""Find (and optionally replace) a name or phrase anywhere on the site.

Built to take a former employer's name off avoltium.in, but it works for any
term. It reads every place text can live:

  posts and pages (title, body, excerpt, any status), media (caption, alt,
  title, description), user bios, category/tag descriptions, Code Snippets
  (name, description, code), and the site title/tagline.

Read-only by default: it prints every hit with surrounding context so each
one can be judged before anything changes.

With --execute it applies the replacement rules in REPLACEMENTS (ordered,
regex) to posts, pages, media, user bios and term descriptions, backing up
every original first. Code snippets and site settings are only reported,
never edited — a regex in someone's PHP is how a site goes down.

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

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("mentions")

WP_URL = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME") or ""
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD") or ""
READ = f"{WP_URL}/wp-json"
WRITE = f"{WP_URL}/?rest_route="

DEFAULT_TERMS = [r"new\s*trace"]

# Applied in order, case-insensitive. Most specific first. Each maps a
# phrasing that names the former employer to wording that keeps the
# experience but drops the name.
REPLACEMENTS: list[tuple[str, str]] = [
    # About page: employer list in the intro.
    (r"\bat\s+Newtrace\s*,\s*Xylem", "at a green hydrogen electrolyser start-up, Xylem"),
    # About page: cost-reduction line.
    (r"wins\s+at\s+Newtrace\s*,\s*Xylem\s+and\s+PSG",
     "wins in green hydrogen R&amp;D and at Xylem and PSG"),
    # Role line: "Newtrace Pvt. Ltd., Bengaluru · May 2022" / "Newtrace May 2022".
    (r"Newtrace(?:\s+(?:Pvt\.?\s*Ltd\.?|Private\s+Limited))?\s*,\s*Bengaluru",
     "Green hydrogen electrolyser start-up, Bengaluru"),
    (r"Newtrace(?=(?:\s|<[^>]+>|&nbsp;)*(?:[·|–-]\s*)?May\s+2022)", "Electrolyser start-up"),
    # Article asides: "...development at Newtrace, simplifying..." - the name
    # adds nothing, so the phrase is dropped rather than replaced.
    (r"\s+(?:at|with)\s+Newtrace(?:\s+(?:Pvt\.?\s*Ltd\.?|Private\s+Limited))?(?=\s*[,.;:])", ""),
    # Anything else.
    (r"(?:at|with|from)\s+Newtrace(?:\s+(?:Pvt\.?\s*Ltd\.?|Private\s+Limited))?",
     "at a green hydrogen electrolyser start-up"),
    (r"Newtrace(?:\s+(?:Pvt\.?\s*Ltd\.?|Private\s+Limited))?", "a green hydrogen start-up"),
]

BACKUP_FILE = "mentions_backup.json"


class FetchError(RuntimeError):
    pass


def session() -> requests.Session:
    s = requests.Session()
    s.auth = (WP_USERNAME, WP_APP_PASSWORD)
    s.headers.update({"User-Agent": "avoltium-mentions/1.0"})
    return s


def fetch_all(s, path: str, params: dict | None = None, optional: bool = False) -> list[dict]:
    out, page = [], 1
    while True:
        r = s.get(f"{READ}{path}", params={**(params or {}), "per_page": 100,
                                           "page": page, "context": "edit"}, timeout=60)
        if r.status_code == 400 and page > 1:
            break
        if r.status_code in (401, 403, 404) and optional:
            logger.info("(skipped %s: HTTP %s)", path, r.status_code)
            return []
        if r.status_code != 200:
            raise FetchError(f"{path} page {page}: HTTP {r.status_code} {r.text[:120]}")
        batch = r.json()
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def raw(v) -> str:
    if isinstance(v, dict):
        return v.get("raw") if v.get("raw") is not None else v.get("rendered", "")
    return v if isinstance(v, str) else ""


def contexts(text: str, rx: re.Pattern, width: int = 110) -> list[str]:
    flat = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
    out = []
    for m in rx.finditer(flat):
        a, b = max(0, m.start() - width), min(len(flat), m.end() + width)
        out.append(("…" if a else "") + flat[a:b] + ("…" if b < len(flat) else ""))
    return out


def apply_rules(text: str) -> str:
    for pat, rep in REPLACEMENTS:
        text = re.sub(pat, rep, text, flags=re.I)
    # "a a green" / "at at a" artefacts if a rule fired inside a phrase that
    # already had an article or preposition.
    text = re.sub(r"\b(a|an|the)\s+a\s+green", r"a green", text, flags=re.I)
    text = re.sub(r"\b(at|with|from)\s+at\s+a\s+green", r"\1 a green", text, flags=re.I)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--term", action="append", help="regex to find (repeatable)")
    ap.add_argument("--execute", action="store_true", help="apply REPLACEMENTS")
    ap.add_argument("--probe-url", action="append", help="also show live HTML around hits")
    args = ap.parse_args()
    rx = re.compile("|".join(f"(?:{t})" for t in (args.term or DEFAULT_TERMS)), re.I)

    if not (WP_USERNAME and WP_APP_PASSWORD):
        logger.error("Missing WP credentials in env")
        return 2
    s = session()
    status = {"status": "publish,future,draft,pending,private"}
    try:
        sources = {
            "posts": (fetch_all(s, "/wp/v2/posts", status), ("title", "content", "excerpt")),
            "pages": (fetch_all(s, "/wp/v2/pages", status), ("title", "content", "excerpt")),
            "media": (fetch_all(s, "/wp/v2/media"), ("title", "caption", "alt_text", "description")),
            "users": (fetch_all(s, "/wp/v2/users", optional=True), ("name", "description")),
            "categories": (fetch_all(s, "/wp/v2/categories", optional=True), ("name", "description")),
            "tags": (fetch_all(s, "/wp/v2/tags", optional=True), ("name", "description")),
        }
    except FetchError as exc:
        logger.error("Could not read the site: %s", exc)
        return 1

    hits = []   # (kind, item, field, old_text)
    for kind, (items, fields) in sources.items():
        for it in items:
            for f in fields:
                text = raw(it.get(f))
                if text and rx.search(html.unescape(text)):
                    hits.append((kind, it, f, text))

    # Report-only sources.
    report_only = []
    # Theme templates (Newspaper cloud templates; endpoint from remove_demo_adspots.py)
    try:
        r = s.get(f"{READ}/av/v1/templates", timeout=90)
        if r.status_code == 200 and isinstance(r.json(), dict):
            for tid, t in r.json().items():
                for where, txt in _with_decoded(t.get("content") or ""):
                    if rx.search(txt):
                        report_only.append(f"theme template {tid} '{t.get('title')}' ({where}): "
                                           + "; ".join(contexts(txt, rx, 70)[:2]))
        else:
            logger.info("(theme templates endpoint: HTTP %s)", r.status_code)
    except (requests.RequestException, ValueError):
        pass
    # Widgets (footer/sidebar text widgets)
    try:
        r = s.get(f"{READ}/wp/v2/widgets", params={"context": "edit", "per_page": 100}, timeout=60)
        if r.status_code == 200:
            for w in r.json():
                blob = json.dumps(w.get("instance") or {}, ensure_ascii=False) + " " + \
                    str((w.get("rendered") or ""))
                if rx.search(html.unescape(blob)):
                    report_only.append(f"widget {w.get('id')} in {w.get('sidebar')}: "
                                       + "; ".join(contexts(blob, rx, 70)[:2]))
        else:
            logger.info("(widgets endpoint: HTTP %s)", r.status_code)
    except (requests.RequestException, ValueError):
        pass
    # Live page HTML: shows the markup around any remaining mention, which
    # tells you which template/widget/theme option it comes from.
    for url in (args.probe_url or []):
        try:
            page = requests.get(url, timeout=60, headers={"Cache-Control": "no-cache"}).text
            for m in rx.finditer(page):
                a = max(0, m.start() - 700)
                report_only.append(f"live HTML {url}:\n" + page[a:m.end() + 200])
        except requests.RequestException as exc:
            logger.info("(probe %s failed: %s)", url, exc)
    try:
        r = s.get(f"{READ}/code-snippets/v1/snippets", timeout=60)
        if r.status_code == 200:
            for sn in r.json():
                for f in ("name", "desc", "code"):
                    if rx.search(str(sn.get(f) or "")):
                        report_only.append(f"code snippet {sn.get('id')} '{sn.get('name')}' ({f})")
    except requests.RequestException:
        pass
    try:
        r = s.get(f"{READ}/wp/v2/settings", timeout=30)
        if r.status_code == 200:
            for f in ("title", "description"):
                if rx.search(str(r.json().get(f) or "")):
                    report_only.append(f"site setting '{f}'")
    except requests.RequestException:
        pass

    logger.info("=" * 72)
    logger.info("%d field(s) mention the term", len(hits))
    for kind, it, f, text in hits:
        label = plain_title(it)
        logger.info("- %s %s [%s] '%s' — field: %s  %s", kind, it.get("id"),
                    it.get("status", ""), label[:70], f, it.get("link", ""))
        for c in contexts(text, rx)[:6]:
            logger.info("      %s", c)
        new = apply_rules(text)
        if new != text:
            for c in contexts(new, re.compile(r"green hydrogen (?:electrolyser )?start-up", re.I))[:3]:
                logger.info("   -> %s", c)
    for r_ in report_only:
        logger.warning("REPORT ONLY (edit by hand): %s", r_)

    if not args.execute:
        logger.info("DRY-RUN: nothing written.")
        return 0

    backup = [{"kind": k, "id": it.get("id"), "field": f, "old": t} for k, it, f, t in hits]
    with open(BACKUP_FILE, "w", encoding="utf-8") as fh:
        json.dump(backup, fh, ensure_ascii=False, indent=1)

    # Group field changes per object so each object is written once.
    route = {"posts": "/wp/v2/posts", "pages": "/wp/v2/pages", "media": "/wp/v2/media",
             "users": "/wp/v2/users", "categories": "/wp/v2/categories", "tags": "/wp/v2/tags"}
    updates: dict[tuple[str, int], dict] = {}
    for kind, it, f, text in hits:
        new = apply_rules(text)
        if new != text:
            updates.setdefault((kind, it["id"]), {})[f] = new
    changed = failed = 0
    for (kind, oid), payload in updates.items():
        r = s.post(f"{WRITE}{route[kind]}/{oid}", json=payload, timeout=60)
        if r.status_code == 200:
            changed += 1
            logger.info("  updated %s %s (%s)", kind, oid, ", ".join(payload))
        else:
            failed += 1
            logger.error("  %s %s: HTTP %s %s", kind, oid, r.status_code, r.text[:160])
    try:
        s.post(f"{READ}/av/v1/purge", timeout=90)
    except requests.RequestException:
        pass
    logger.info("DONE — changed=%d failed=%d", changed, failed)
    return 1 if failed else 0


def _with_decoded(content: str):
    """Yield ('raw', content) and every base64 shortcode attribute decoded.

    tagDiv stores block text (e.g. tdm_block_inline_text description) as
    base64 of URL-encoded text, so a plain search never sees it."""
    import base64
    import urllib.parse
    yield "raw", content
    for m in re.finditer(r'(\w+)="([A-Za-z0-9+/=]{12,})"', content):
        try:
            dec = urllib.parse.unquote(base64.b64decode(m.group(2)).decode("utf-8"))
        except Exception:
            continue
        yield f"attr {m.group(1)}", dec


def plain_title(it: dict) -> str:
    t = raw(it.get("title")) or it.get("name") or ""
    return html.unescape(re.sub(r"<[^>]+>", "", t)).strip()


if __name__ == "__main__":
    sys.exit(main())
