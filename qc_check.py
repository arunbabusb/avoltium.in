# /// script
# requires-python = ">=3.11"
# dependencies = ["requests", "python-dotenv"]
# ///
"""
Quality control engine for avoltium.in.

Used two ways:

  1. As a GATE inside generate_article.py — an article that fails a BLOCKER
     check is published as a draft instead of going live, so a defective post
     never reaches readers or Googlebot.

  2. As a standalone SITE AUDIT — `python qc_check.py` walks every published
     post and reports violations, exit code 1 if any blocker is found.

Every rule here exists because the problem it catches actually shipped to
production at least once. See editorial_standards.md for the reasoning.
"""
from __future__ import annotations

import os
import re
import sys
import time

import requests

# ── Rule tables ──────────────────────────────────────────────────────────────

# CSS properties Gemini has historically emitted with the hyphen stripped.
# These render as garbage text or silently dead styling.
BROKEN_CSS = [
    "backgroundcolor", "borderleft", "bordertop", "borderbottom", "borderright",
    "borderradius", "marginbottom", "margintop", "marginleft", "marginright",
    "paddingtop", "paddingbottom", "paddingleft", "paddingright",
    "fontsize", "fontweight", "fontstyle", "fontfamily", "lineheight",
    "textalign", "textdecoration", "objectfit", "maxwidth", "maxheight",
    "boxshadow", "justifycontent", "alignitems", "spacebetween", "zindex",
]

# LaTeX must never reach the page — the house style is Unicode + <sub>/<sup>.
LATEX_PATTERNS = [
    r"\\Delta", r"\\eta\b", r"\\frac", r"\\text\{", r"\\mathrm",
    r"\\times", r"\\Omega", r"\$\$",
    # Single-dollar math, but not two prices in one sentence: "$5 to $10 per
    # kg" is English, and flagging it held good articles as drafts. Math is
    # recognised by what only math carries — a command, a sub/superscript or
    # an equals sign between the dollars. A dollar sign touching a digit is
    # money ('$256.80 = $74.70' in a worked example), never an opening math $.
    r"(?<![\w$])\$(?![\d\s])[^$\n]{0,80}[\\_^=][^$\n]{0,80}(?<!\s)\$(?!\d)",
]

# Compound words that lose their hyphen in generated copy.
DEHYPHENATED = [
    "hydrogenpowered", "nextgeneration", "largescale", "highpressure",
    "multimilliondollar", "highcurrent", "threepillar", "stateoftheart",
    "lowtemperature", "zeroincident",
    "realtime", "closedloop", "defectrich",
]

# Words whose everyday meaning differs from the meaning in an energy headline.
# An image prompt built naively from a headline containing these produces the
# wrong picture — this is the "BriHyNergy *Ships* 15MW system" failure, where
# a verb was illustrated as an ocean vessel.
AMBIGUOUS_HEADLINE_TERMS = {
    "ships": "verb meaning 'delivers' — do NOT illustrate a marine vessel",
    "shipping": "usually logistics/delivery, not maritime",
    "bop": "Balance of Plant (hydrogen) vs Blowout Preventer (oil & gas) — disambiguate",
    "plant": "industrial facility, not vegetation",
    "train": "check it is rail transport and not machine-learning 'train'",
    "current": "electrical current vs 'present-day'",
    "cell": "electrochemical cell, not biology or phone",
    "stack": "electrolyzer stack, not a pile or software stack",
}

# Names that must not appear in Avoltium copy (editorial_standards.md §10).
# The experience is described ("a green hydrogen electrolyser start-up"); the
# former employer is not named, in articles, captions or alt text.
FORBIDDEN_NAMES = {
    r"new\s*trace": "former employer — describe the experience, do not name the company",
}

# Unsupported superlatives that an engineer will challenge (§10). WARN only:
# each one needs a source in the sentence or a softer claim.
UNSOURCED_SUPERLATIVES = [
    r"\bworld'?s (?:first|largest|best|most efficient)\b",
    r"\bIndia'?s (?:first|largest)\b",
    r"\b(?:100|one hundred) ?% (?:efficient|efficiency|safe)\b",
    r"\bzero (?:risk|maintenance)\b",
    r"\bguarantee[sd]?\b",
]

MIN_BODY_CHARS = 2500       # below this a post reads as thin content
MIN_IMAGE_WIDTH = 900       # featured images must survive retina/hero crops
MAX_ASPECT_RATIO = 2.4      # ultrawide banners crop badly in card layouts


# Stripping tags alone leaves the CSS and JS *inside* these elements behind as
# body text. A generated article that carries an injected <style> block then
# measures as longer than it is, and the thin-content blocker never fires.
_NON_VISIBLE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.I | re.S)


def plain_text(html: str) -> str:
    """HTML reduced to its visible text, whitespace collapsed."""
    html = _NON_VISIBLE.sub(" ", html or "")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


# ── Individual checks ────────────────────────────────────────────────────────
# Each returns a list of (severity, message). severity: "BLOCKER" | "WARN".

def check_content(html: str) -> list[tuple[str, str]]:
    """Check an article body. Returns (severity, message) pairs."""
    issues: list[tuple[str, str]] = []
    body = plain_text(html)
    try:
        import article_sources
        import readability
        words = readability.measure(html).words
        if 0 < words < 1300:
            issues.append(("WARN", f"short article: {words} words of prose (target 1,700+)"))
        unknown = article_sources.unknown_standards(html)
        if unknown:
            issues.append(("WARN", "standard(s) not in the checked list, verify they exist: "
                           + ", ".join(unknown[:8])))
    except Exception:
        pass

    if len(body) < MIN_BODY_CHARS:
        issues.append(("BLOCKER", f"thin content: {len(body)} chars (min {MIN_BODY_CHARS})"))

    hit_css = sorted({p for p in BROKEN_CSS if re.search(rf"\b{p}\s*:", html, re.I)})
    if hit_css:
        issues.append(("BLOCKER", f"de-hyphenated CSS: {', '.join(hit_css[:6])}"))

    hit_latex = sorted({p for p in LATEX_PATTERNS if re.search(p, html)})
    if hit_latex:
        issues.append(("BLOCKER", f"LaTeX in body: {', '.join(hit_latex[:5])}"))

    if re.search(r"<style", html, re.I):
        issues.append(("BLOCKER", "raw <style> block in post body"))

    if "```" in html:
        issues.append(("BLOCKER", "markdown code fence leaked into HTML"))

    if "Engineering Insight" not in html:
        issues.append(("WARN", "missing Engineering Insight box"))

    if not re.search(r"<h2", html, re.I):
        issues.append(("WARN", "no <h2> subheadings"))

    # Ignore matches inside href/src — permalink slugs legitimately run words
    # together, and rewriting a live URL would break inbound links.
    without_urls = re.sub(r'(?:href|src)="[^"]*"', "", html, flags=re.I)
    hit_words = sorted({
        w for w in DEHYPHENATED
        if re.search(rf"(?<![\w-]){w}(?![\w-])", without_urls, re.I)
    })
    if hit_words:
        issues.append(("WARN", f"de-hyphenated words: {', '.join(hit_words[:5])}"))

    if re.search(r"/electrolyzercalculator/|/waterconsumptioncalculator/", html):
        issues.append(("BLOCKER", "internal link missing hyphens (404)"))

    for pat, why in FORBIDDEN_NAMES.items():
        if re.search(pat, body, re.I):
            issues.append(("BLOCKER", f"forbidden name in body: {why}"))

    if _leaked_generator_json(html):
        issues.append(("BLOCKER", "image-generator JSON in body (caption leak)"))

    # Draft-only helpers (11 Dec 2026). The editor note and the [CHECK] marks
    # are for Arun while he finishes a draft; neither may reach readers.
    if "avt-editor-note" in html:
        issues.append(("BLOCKER", "editor note still in the article (delete the 'Note for Arun' box)"))
    n_check = len(re.findall(r"avt-check|\[CHECK\]", html))
    if n_check:
        issues.append(("BLOCKER", f"{n_check} highlighted item(s) still to check (a [CHECK] figure or an empty experience slot)"))

    hit_sup = sorted({m.group(0) for p in UNSOURCED_SUPERLATIVES
                      for m in re.finditer(p, body, re.I)})
    if hit_sup:
        issues.append(("WARN", f"superlative claim needs a source: {', '.join(hit_sup[:4])}"))

    # Plain English (Arun, 21 Nov 2026). A warning, not a blocker: the
    # generator already tried a guarded rewrite, and a hard-to-read but
    # correct article is still worth publishing.
    try:
        import readability
        stats = readability.measure(html)
        if stats.words > 300 and not stats.easy_enough():
            issues.append(("WARN", f"hard to read: {stats.line()}"))
    except Exception:
        pass

    return issues


def _leaked_generator_json(text: str) -> bool:
    """True when an image generator's request JSON is in `text` (§1)."""
    try:
        import image_metadata
        return image_metadata.is_leaked_metadata(text)
    except ImportError:  # qc_check must still run standalone
        return '"isMature"' in (text or "") or '&quot;isMature&quot;' in (text or "")


def check_title(title: str) -> list[tuple[str, str]]:
    """Check an article title. Returns (severity, message) pairs."""
    issues: list[tuple[str, str]] = []
    if len(title) < 15:
        issues.append(("BLOCKER", f"title too short: {title!r}"))
    # CamelCase collision such as "NextGeneration" / "LargeScale"
    if re.search(r"[a-z][A-Z]", re.sub(r"\b[A-Z]{2,}\b", "", title)):
        issues.append(("WARN", "title looks de-hyphenated (camel-case run-on)"))
    return issues


def check_image(media: dict | None, title: str) -> list[tuple[str, str]]:
    """Validate the featured image's presence, alt text, and dimensions."""
    issues: list[tuple[str, str]] = []
    if not media:
        issues.append(("BLOCKER", "no featured image"))
        return issues

    alt = (media.get("alt_text") or "").strip()
    if not alt:
        issues.append(("BLOCKER", "featured image has no alt text"))
    elif alt.lower() == (title or "").strip().lower():
        issues.append(("WARN", "alt text repeats the headline — describe what the image shows"))

    caption = media.get("caption")
    caption = caption.get("rendered", "") if isinstance(caption, dict) else (caption or "")
    for field, text in (("caption", caption), ("alt text", alt)):
        if _leaked_generator_json(text):
            issues.append(("BLOCKER", f"featured image {field} is image-generator JSON"))
        for pat, why in FORBIDDEN_NAMES.items():
            if re.search(pat, text or "", re.I):
                issues.append(("BLOCKER", f"forbidden name in image {field}: {why}"))

    d = media.get("media_details") or {}
    w, h = d.get("width"), d.get("height")
    if w and w < MIN_IMAGE_WIDTH:
        issues.append(("WARN", f"featured image only {w}px wide (min {MIN_IMAGE_WIDTH})"))
    if w and h and h and (w / h) > MAX_ASPECT_RATIO:
        issues.append(("WARN", f"featured image ultrawide ({w}x{h}) — crops badly"))

    return issues


def check_headline_image_trap(title: str) -> list[tuple[str, str]]:
    """Flag headlines whose wording misleads naive image generation.

    This does not mean the image IS wrong — it means a human must confirm the
    picture reflects the article's meaning rather than a literal reading of
    the headline.
    """
    issues = []
    words = set(re.findall(r"[a-z]+", title.lower()))
    for term, why in AMBIGUOUS_HEADLINE_TERMS.items():
        if term in words:
            issues.append(("WARN", f"headline contains ambiguous '{term}': {why}"))
    return issues


def check_post(title: str, html: str, media: dict | None) -> list[tuple[str, str]]:
    """Run every rule against one post."""
    return (
        check_title(title)
        + check_content(html)
        + check_image(media, title)
        + check_headline_image_trap(title)
    )


def blockers(issues: list[tuple[str, str]]) -> list[str]:
    """The messages from `issues` that must stop a publish."""
    return [m for sev, m in issues if sev == "BLOCKER"]


# ── Standalone site audit ────────────────────────────────────────────────────

def audit() -> int:
    """Run the checks against every published post and report. Writes nothing."""
    wp = os.environ.get("WP_URL", "https://www.avoltium.in").rstrip("/")
    user = os.environ.get("WP_USERNAME")
    pw = os.environ.get("WP_APP_PASSWORD")
    if not (user and pw):
        print("ERROR: WP_USERNAME and WP_APP_PASSWORD required for audit.")
        return 2
    auth = (user, pw)

    def get(url, **kw):
        """GET with retries — shared hosting intermittently times out on
        large edit-context pages, which must not fail the whole audit."""
        last = None
        for attempt in range(4):
            try:
                return requests.get(url, auth=auth, timeout=90, **kw)
            except requests.RequestException as e:
                last = e
                print(f"  (retry {attempt + 1} after {type(e).__name__})")
                time.sleep(5 * (attempt + 1))
        raise last

    # Page size kept small deliberately: edit-context bodies are large and the
    # host times out on 100-post pages.
    posts, page = [], 1
    while True:
        r = get(f"{wp}/wp-json/wp/v2/posts",
                params={"per_page": 25, "page": page, "status": "publish", "context": "edit"})
        if r.status_code != 200:
            print(f"ERROR: post fetch failed HTTP {r.status_code}")
            return 2
        batch = r.json()
        if not batch:
            break
        posts += batch
        if len(batch) < 25:
            break
        page += 1

    media_cache: dict[int, dict] = {}

    def media_for(mid):
        """An attachment's metadata, cached, or None when there is no image."""
        if not mid:
            return None
        if mid not in media_cache:
            try:
                m = get(f"{wp}/wp-json/wp/v2/media/{mid}")
                media_cache[mid] = m.json() if m.status_code == 200 else {}
            except requests.RequestException:
                # Unknown beats a false "no image" blocker.
                media_cache[mid] = {"alt_text": "?", "media_details": {}}
        return media_cache[mid]

    total_block = total_warn = 0
    seen_titles: dict[str, int] = {}

    print(f"Auditing {len(posts)} published posts against editorial standards\n")
    for p in sorted(posts, key=lambda x: x["id"]):
        title = p["title"]["raw"]
        issues = check_post(title, p["content"]["raw"], media_for(p.get("featured_media")))

        key = re.sub(r"[^a-z0-9]+", "", title.lower())
        if key in seen_titles:
            issues.append(("BLOCKER", f"duplicate title of post {seen_titles[key]}"))
        else:
            seen_titles[key] = p["id"]

        if p.get("comment_status") == "open":
            issues.append(("WARN", "comments open (spam vector)"))

        if issues:
            print(f"[{p['id']}] {title[:66]}")
            for sev, msg in issues:
                print(f"    {sev}: {msg}")
                if sev == "BLOCKER":
                    total_block += 1
                else:
                    total_warn += 1

    print(f"\n{'='*60}")
    print(f"RESULT: {total_block} blockers, {total_warn} warnings across {len(posts)} posts")
    return 1 if total_block else 0


if __name__ == "__main__":
    sys.exit(audit())
