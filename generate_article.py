# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "python-dotenv"
# ]
# ///
"""Generate and publish one technical article, end to end.

Picks an uncovered topic, drafts it with a model, repairs the known HTML
defects, attaches a figure — a rendered diagram where the subject has one, a
licensed photograph otherwise — and gates the whole thing on qc_check before
anything reaches the site. A post that fails a blocker is held as a draft
rather than published.

Run by .github/workflows/publish_article.yml; also runnable by hand.
"""
import datetime
import hashlib
import html as html_lib
import io
import os
import requests
import random
import re
import urllib.parse
from dotenv import load_dotenv

import ai_courses
import article_sources
import ai_topics
import diagrams
import eng_topics
import tools_topics
import image_metadata
import image_sourcing
import latex_cleanup
import pvw_topics
import qc_check
import readability
import resilient
import wp_categories
from token_cache import get_cache

load_dotenv()

WP_URL = os.environ.get("WP_URL", "https://www.avoltium.in").rstrip("/")
WP_USERNAME = os.environ.get("WP_USERNAME")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Optional: route article generation through an OmniRoute (or other
# OpenAI-compatible) gateway for cost/token-compression routing. Leaving
# either unset falls back to calling the Gemini API directly, unchanged.
OMNIROUTE_BASE_URL = os.environ.get("OMNIROUTE_BASE_URL", "").strip()
OMNIROUTE_API_KEY = os.environ.get("OMNIROUTE_API_KEY", "").strip()

# Optional: an AdSense display-unit slot ID. When set, one in-article unit is
# placed mid-body. Left unset, posts carry no manual unit and monetization
# falls back to Auto Ads alone — which is how every existing post is served.
ADSENSE_CLIENT = os.environ.get("ADSENSE_CLIENT", "ca-pub-8459363476525914")
ADSENSE_SLOT_ID = os.environ.get("ADSENSE_SLOT_ID", "").strip()

# Pollinations is the flakiest dependency in the pipeline and a missing image
# is a QC blocker, so it gets the most attempts.
IMAGE_ATTEMPTS = 4
# Anything smaller than this is an error page or a stub, not a 1200x675 photo.
MIN_IMAGE_BYTES = 10_000

if not all([WP_URL, WP_USERNAME, WP_APP_PASSWORD, GEMINI_API_KEY]):
    print("ERROR: Missing required environment variables (WP_URL, WP_USERNAME, WP_APP_PASSWORD, GEMINI_API_KEY).", flush=True)
    exit(1)

auth = (WP_USERNAME, WP_APP_PASSWORD)
headers = {"Content-Type": "application/json"}

# The topic backlog, in publishing order. Each run takes the FIRST topic that
# has no post yet (published or draft), so the order is the priority order.
#
# Why these topics: they are the searches Google Search Console already shows
# avoltium.in for (Aug–Nov 2026) without a strong page to rank, plus Arun's own
# fields (pumps, valves, relief valves, DFMEA, VA/VE) and AI-for-engineering.
# No news, no announcements: every topic is an evergreen "how to / what is"
# question an engineer types into Google.
#
# Each topic maps to:
#   - query        : the search query the article must answer (title, first
#                    paragraph and one H2 carry it)
#   - image_query  : short photo-search subject(s) for a licensed photo
#   - image_prompt : fallback prompt for a generated image (no text/logos)
#   - categories   : WordPress category IDs
#
# WP category IDs (checked 12 Nov 2026):
#   59 = Technical Guides (parent)      86 = Electrolyser Technology
#   87 = Balance of Plant               15 = Water Treatment
#   29 = Pumps & Valves                 88 = Hydrogen Economics
#   90 = AI for Engineering
_ENG_PHOTO = "photorealistic industrial engineering photograph, no text, no logos, no people's faces"
_FLAT = "clean flat vector illustration, engineering theme, no text, no logos"

TOPICS = {
    "How to Size an Electrolyzer for an Industrial Plant": {
        "query": "how to size an electrolyzer for an industrial plant",
        "image_query": ["electrolysis plant", "hydrogen plant"],
        "image_prompt": f"large industrial water electrolyzer hall with stacks, piping and gas separators, {_ENG_PHOTO}",
        "categories": [86, 59],
    },
    "AEM Water Electrolysis Explained for Engineers": {
        "query": "anion exchange membrane water electrolysis",
        "image_query": ["electrolyser stack"],
        "image_prompt": f"compact anion exchange membrane electrolyser stack on a laboratory test bench, {_ENG_PHOTO}",
        "categories": [86, 59],
    },
    "Natural Hydrogen Explained: Origin, Exploration, Purity": {
        "query": "natural hydrogen",
        "image_query": ["drilling rig"],
        "image_prompt": f"onshore exploration drilling rig in open landscape at dawn, {_ENG_PHOTO}",
        "categories": [88, 59],
    },
    "PEM Electrolyser Balance of Plant: Component Guide": {
        "query": "pem electrolyser balance of plant",
        "image_query": ["industrial piping", "process plant piping"],
        "image_prompt": f"PEM electrolyser balance of plant skid with pumps, heat exchanger, deionizer and gas-liquid separators, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Fuel Cell Balance of Plant: Subsystems Explained": {
        "query": "fuel cell balance of plant",
        "image_query": ["fuel cell"],
        "image_prompt": f"stationary hydrogen fuel cell power module with air blower, humidifier and cooling loop, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "TOC in Electrolyser Feedwater: Limits and Removal": {
        "query": "total organic carbon electrolyser feedwater",
        "image_query": ["water treatment plant", "reverse osmosis plant"],
        "image_prompt": f"ultrapure water treatment skid with TOC analyser and UV reactor, {_ENG_PHOTO}",
        "categories": [15, 59],
    },
    "Hydrogen Refuelling Station Design Basics": {
        "query": "hydrogen refuelling station design",
        "image_query": ["hydrogen fueling station", "hydrogen station"],
        "image_prompt": f"hydrogen refuelling station forecourt with dispensers and storage cascade, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Electrical Balance of Plant for Electrolysers": {
        "query": "electrical balance of plant electrolyser",
        "image_query": ["electrical substation", "transformer substation"],
        "image_prompt": f"medium voltage transformer and rectifier room feeding an electrolyser plant, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Electrolyser Efficiency Calculation: kWh/kg Explained": {
        "query": "electrolyser efficiency calculation",
        "image_query": ["electrolysis plant"],
        "image_prompt": f"engineer's desk with calculator, process datasheet and electrolyser plant in background, {_ENG_PHOTO}",
        "categories": [86, 59],
    },
    "Alkaline vs PEM Electrolyser: Engineering Comparison": {
        "query": "alkaline vs pem electrolyzer",
        "image_query": ["electrolysis plant", "hydrogen plant"],
        "image_prompt": f"two industrial electrolyser types side by side in a plant hall, {_ENG_PHOTO}",
        "categories": [86, 59],
    },
    "RO Sizing for Electrolyser Feedwater: Worked Example": {
        "query": "reverse osmosis sizing",
        "image_query": ["reverse osmosis plant"],
        "image_prompt": f"reverse osmosis skid with rows of white pressure vessels and high-pressure pump, {_ENG_PHOTO}",
        "categories": [15, 59],
    },
    "Pressure Relief Valve Sizing (API 520) Explained": {
        "query": "relief valve sizing api 520",
        "image_query": ["safety valve", "relief valve"],
        "image_prompt": f"spring-loaded pressure relief valve installed on process piping, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "NPSH Explained: How to Avoid Pump Cavitation": {
        "query": "npsh calculation",
        "image_query": ["centrifugal pump"],
        "image_prompt": f"industrial centrifugal pump with suction piping on a plant floor, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "Control Valve Selection for Hydrogen Service": {
        "query": "control valve selection hydrogen service",
        "image_query": ["control valve"],
        "image_prompt": f"globe control valve with pneumatic actuator on stainless steel piping, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "Hydrogen Embrittlement and Piping Material Selection": {
        "query": "hydrogen embrittlement piping",
        "image_query": ["stainless steel pipe", "industrial piping"],
        "image_prompt": f"orbital-welded stainless steel hydrogen piping with supports, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "ASME B31.12 Explained: Hydrogen Piping Code": {
        "query": "asme b31.12",
        "image_query": ["industrial piping"],
        "image_prompt": f"hydrogen piping spools in a fabrication shop awaiting inspection, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "ISO 14687 Hydrogen Purity Grades Explained": {
        "query": "iso 14687",
        "image_query": ["gas chromatograph", "laboratory analyser"],
        "image_prompt": f"gas analysis laboratory with chromatograph and hydrogen sample cylinders, {_ENG_PHOTO}",
        "categories": [86, 59],
    },
    "Hazardous Area Classification for Electrolyser Rooms": {
        "query": "hazardous area classification hydrogen",
        "image_query": ["gas detector"],
        "image_prompt": f"electrolyser room with hydrogen gas detectors, ventilation ducts and Ex-rated equipment, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Mechanical Seal Selection for Process Pumps": {
        "query": "mechanical seal selection",
        "image_query": ["mechanical seal", "centrifugal pump"],
        "image_prompt": f"close-up of a cartridge mechanical seal on a process pump shaft, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "Positive Displacement vs Centrifugal Pumps": {
        "query": "positive displacement vs centrifugal pump",
        "image_query": ["gear pump", "centrifugal pump"],
        "image_prompt": f"lobe pump and centrifugal pump side by side in a pump test bay, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "Valve Selection Guide: Gate, Globe, Ball, Butterfly": {
        "query": "valve selection guide",
        "image_query": ["industrial valves"],
        "image_prompt": f"assorted industrial gate, globe, ball and butterfly valves on a workshop bench, {_ENG_PHOTO}",
        "categories": [29, 59],
    },
    "Water Consumption of Green Hydrogen Production": {
        "query": "water consumption green hydrogen",
        "image_query": ["water treatment plant"],
        "image_prompt": f"water treatment and storage tanks beside an electrolyser plant, {_ENG_PHOTO}",
        "categories": [15, 59],
    },
    "Gas-Liquid Separator Design for Electrolysers": {
        "query": "gas liquid separator design",
        "image_query": ["pressure vessel"],
        "image_prompt": f"vertical gas-liquid separator vessels with level instruments in an electrolyser plant, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Hydrogen Storage Tank Types I to IV Explained": {
        "query": "type 4 hydrogen tank",
        "image_query": ["hydrogen tank", "gas cylinders"],
        "image_prompt": f"composite hydrogen pressure vessels on a test rack, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Waste Heat Recovery from Electrolysers": {
        "query": "electrolyser waste heat recovery",
        "image_query": ["heat exchanger"],
        "image_prompt": f"plate heat exchanger and cooling water piping in an electrolyser plant, {_ENG_PHOTO}",
        "categories": [87, 59],
    },
    "Green Ammonia Plant Design: Electrolysis to Haber-Bosch": {
        "query": "green ammonia plant",
        "image_query": ["ammonia plant", "chemical plant"],
        "image_prompt": f"ammonia synthesis plant with reactors and storage spheres, {_ENG_PHOTO}",
        "categories": [88, 59],
    },
    "Predictive Maintenance for Pumps Using AI": {
        "query": "predictive maintenance pumps ai",
        "image_query": ["centrifugal pump"],
        "image_prompt": f"industrial pump with vibration sensors and a data dashboard concept, {_FLAT}",
        "categories": [90],
    },
    "Digital Twins for Electrolyser Plants": {
        "query": "electrolyzer digital twin",
        "image_query": [],
        "image_prompt": f"digital twin of an electrolyser plant, process model overlay, {_FLAT}",
        "categories": [90],
    },
    "AI-Assisted Design Review for Mechanical Engineers": {
        "query": "ai design review engineering",
        "image_query": [],
        "image_prompt": f"engineering drawing being reviewed with highlighted checks, {_FLAT}",
        "categories": [90],
    },
    "DFMEA for Mechanical Engineers: A Practical Guide": {
        "query": "dfmea",
        "image_query": [],
        "image_prompt": f"risk matrix and mechanical assembly exploded view, {_FLAT}",
        "categories": [59],
    },
    "Value Engineering (VA/VE) for Industrial Equipment": {
        "query": "value engineering va ve",
        "image_query": [],
        "image_prompt": f"cost breakdown chart beside an industrial pump assembly, {_FLAT}",
        "categories": [59],
    },
}

# Pumps, valves and water treatment: ~34 more topics, an infographic for each
# of that cluster's topics, and the order they publish in.
pvw_topics.merge_into(TOPICS)
# From 22 Nov 2026 (Arun, 21 Nov): engineering & manufacturing topics (design,
# manufacturing, assembly, testing, emission testing, supply chain), AI guides
# and free AI course lessons. See choose_topic for how the clusters take turns.
eng_topics.merge_into(TOPICS)
tools_topics.merge_into(TOPICS)
ai_topics.merge_into(TOPICS)
ai_courses.merge_into(TOPICS)

# CSS property names that Gemini sometimes outputs without hyphens
_CSS_FIXES = {
    "backgroundcolor": "background-color",
    "borderradius": "border-radius",
    "borderleft": "border-left",
    "bordertop": "border-top",
    "borderbottom": "border-bottom",
    "borderright": "border-right",
    "marginbottom": "margin-bottom",
    "margintop": "margin-top",
    "marginleft": "margin-left",
    "marginright": "margin-right",
    "paddingbottom": "padding-bottom",
    "paddingtop": "padding-top",
    "paddingleft": "padding-left",
    "paddingright": "padding-right",
    "fontsize": "font-size",
    "fontweight": "font-weight",
    "fontstyle": "font-style",
    "fontfamily": "font-family",
    "lineheight": "line-height",
    "textalign": "text-align",
    "textdecoration": "text-decoration",
    "texttransform": "text-transform",
    "objectfit": "object-fit",
    "maxwidth": "max-width",
    "maxheight": "max-height",
    "minwidth": "min-width",
    "minheight": "min-height",
    "boxshadow": "box-shadow",
    "liststyle": "list-style",
    "flexdirection": "flex-direction",
    "justifycontent": "justify-content",
    "alignitems": "align-items",
    "letterspaceing": "letter-spacing",
    "wordspacing": "word-spacing",
    "whitespace": "white-space",
    "zindex": "z-index",
    "pointerevents": "pointer-events",
    "overflowx": "overflow-x",
    "overflowy": "overflow-y",
    "gridcolumn": "grid-column",
    "gridrow": "grid-row",
    "spacebetween": "space-between",
    "spacearound": "space-around",
    "flexwrap": "flex-wrap",
    "alignself": "align-self",
}


_UNIT = r"(?:mg|kg|g|s|m|h|K|mol|L|W|J|N|Pa|min|cm|mm)"


def fix_plain_exponents(html: str) -> str:
    """'× 10-5' -> '× 10<sup>−5</sup>' and 'mg·s-1·m-1' -> 'mg·s<sup>−1</sup>·m<sup>−1</sup>'."""
    html = re.sub(r"((?:×|(?<![A-Za-z])x)\s?10)[-−–](\d{1,2})\b", "\\1<sup>−\\2</sup>", html)
    html = re.sub(r"(?<=[·⋅/])(" + _UNIT + r")[-−–]([1-4])\b(?!\s*\d)", "\\1<sup>−\\2</sup>", html)
    # the first unit of a chain: "mg·s-1" has "s" after a dot, but "s-1·m" may start it
    html = re.sub(r"\b(" + _UNIT + r")[-−–]([1-4])(?=[·⋅])", "\\1<sup>−\\2</sup>", html)
    return html


def link_consulting_cta(html: str) -> str:
    """Link the closing "contact Avoltium" invitation to the Consulting page.

    The prompt tells the model not to add links because the site adds them;
    until Nov 2026 nothing did, so every article ended with an invitation the
    reader could not click. Adds a short linked line if the phrase is missing.
    """
    url = f"{WP_URL}/consulting/"
    if "/consulting/" in html:
        return html
    hits = list(re.finditer(r"(?i)\b(contact|talk to|reach out to|get in touch with)\s+Avoltium\b", html))
    if hits:
        m = hits[-1]
        return html[:m.start()] + f'<a href="{url}">{m.group(0)}</a>' + html[m.end():]
    return html + (f'\n<p>Working on a problem like this? <a href="{url}">Talk to Avoltium</a> '
                   "about design, selection or troubleshooting support.</p>")


def sanitize_content(html: str) -> str:
    """Remove LLM artifacts and fix broken CSS in generated HTML content."""

    # 1. Strip any injected <style> blocks (Gemini sometimes wraps CSS in style tags)
    html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)

    # 2. Fix broken CSS property names (missing hyphens) inside inline style attributes
    def _fix_inline_style(m):
        """Rewrite one style="..." attribute with hyphenated property names."""
        style_val = m.group(1)
        for broken, fixed in _CSS_FIXES.items():
            style_val = re.sub(r"\b" + re.escape(broken) + r"\b", fixed, style_val, flags=re.IGNORECASE)
        return f'style="{style_val}"'

    html = re.sub(r'style="([^"]*)"', _fix_inline_style, html)

    # 3. Remove Markdown code fences the LLM may have slipped in
    html = html.replace("```html", "").replace("```", "")

    # 4. Convert stray LaTeX to Unicode + <sub>/<sup>. It used to be deleted,
    #    which removed the equation from the worked example, and anything not
    #    on a short list (\text{, \frac, \times) went through to the QC
    #    blocker — the 18 Nov 2026 fuel cell draft was held for "\text{".
    html = latex_cleanup.clean_latex(html)

    # 4b. Negative powers the model writes as plain hyphens ("× 10-5",
    #     "mg·s-1·m-1") read as subtraction. Only unambiguous spots are
    #     touched: after a multiplication sign, or a unit inside a · chain.
    #     A bare "10-15" is left alone because it is usually a range.
    html = fix_plain_exponents(html)

    # 5. Trim leading/trailing empty paragraph tags
    html = re.sub(r"^(\s*<p>\s*</p>\s*)+", "", html)
    html = re.sub(r"(\s*<p>\s*</p>\s*)+$", "", html)

    return html.strip()




_VISION_MODELS_READY = False


def _vision(image_bytes: bytes, topic: str, tier: str) -> tuple[bool, dict | None]:
    """Run image_audit's vision check on a candidate. Returns (accept, verdict).

    Every tier is checked, because each one has shipped a wrong picture: the
    photo search matched a 1912 photograph of a corroded water pipe to "How to
    Size an Electrolyzer" on the single word "electrolysis" (12 Nov 2026), and
    generated images can carry an AI-service watermark or fake lettering.
    """
    global _VISION_MODELS_READY
    try:
        import image_audit
        if not _VISION_MODELS_READY:
            # The built-in names are stale (2.5-flash and 2.0-flash answer 404),
            # which left the checker "unavailable" on every Nov 2026 run.
            # ListModels once per run; image_audit's own CLI already did this.
            _VISION_MODELS_READY = True
            image_audit.discover_models()
        v = image_audit.vision_check(
            image_bytes, topic, (TOPICS.get(topic) or {}).get("query") or topic)
    except Exception as exc:  # a broken checker must not lose the article
        print(f"    vision check error ({exc})", flush=True)
        v = None
    if v is None:
        # No model answered. A rendered diagram or a prompt-built image is
        # on-topic by construction; a searched photo is not trusted blind.
        ok = tier in ("diagram", "generated")
        print(f"    vision check unavailable — {'accepting' if ok else 'rejecting'} {tier}.",
              flush=True)
        return ok, None
    ok = image_audit.passes(v)
    flags = [k for k in ("watermark_or_logo", "garbled_text", "technically_wrong") if v.get(k)]
    print(f"    vision check ({tier}): relevance {v.get('relevance')}"
          f"{' ' + ','.join(flags) if flags else ''} -> {'OK' if ok else 'rejected'}"
          f" — {str(v.get('depicts', ''))[:90]}", flush=True)
    return ok, v


# The draft model chain. On 21 Nov 2026 gemini-flash-latest answered 503
# (overloaded) for hours and the lite model wrote 968–1,180 words against a
# 1,700 target. Pro runs on separate capacity, so it is the second choice; the
# lite models stay as the last resort so a day is never skipped.
ARTICLE_MODELS = ["gemini-flash-latest", "gemini-pro-latest", "gemini-3.7-flash",
                  "gemini-flash-lite-latest", "gemini-2.5-flash-lite"]

PHOTO_TRIES = 6   # licensed photos put through the vision check per article


def _try_photo(hit, topic: str):
    """Upload kwargs for a licensed photo that passes the vision check, else None."""
    print(f"Image: candidate photo from {hit.source} ({hit.licence})", flush=True)
    res = resilient.request_with_retry(
        "GET",
        hit.url,
        attempts=2,
        label="image_sourcing/fetch",
        headers={"User-Agent": image_sourcing.USER_AGENT},
        timeout=90,
    )
    if res is None or res.status_code != 200 or len(res.content) < MIN_IMAGE_BYTES:
        print("    sourced photo could not be fetched — trying next.", flush=True)
        return None
    ok, v = _vision(res.content, topic, "photo")
    if not ok:
        return None
    is_png = hit.url.lower().endswith(".png")
    return {
        "image_bytes": res.content,
        "mime": "image/png" if is_png else "image/jpeg",
        "filename": f"{_slugify(topic)}.{'png' if is_png else 'jpg'}",
        # Commons titles are filenames; prefer the checker's description.
        "alt": (v or {}).get("alt_text")
               or re.sub(r"\.(jpe?g|png|webp)$", "", hit.title, flags=re.I).strip()
               or topic,
        # Credit rides on the attachment. CC BY / BY-SA require it; every
        # other source gets one anyway (Arun, 21 Nov 2026: "with credits").
        "caption": hit.credit_text(),
    }


def choose_featured_image(topic: str, infographic_media_id: int | None = None) -> dict | None:
    """Pick the featured image for `topic`: a checked photograph, else a cover card.

    Changed 21 Nov 2026, after Arun found the featured images unclear. The
    theme crops every card to its own shape (portrait tiles, 2:1 strips), so:
      * an infographic or diagram as the featured image became a strip of
        half-words on the home page — charts now stay in the article body;
      * the "reuse a vetted image" fallback put one generic hydrogen-site scene
        on several unrelated posts — it is gone;
      * generated renders varied too much in quality and relevance — gone too.
    A licensed photograph that passes the vision check is still first: a real
    pump on a pump article is the best picture. Otherwise the post gets a
    cover card (cover_cards.py), drawn for this post and laid out so every
    crop keeps its icon and subject.

    Returns upload kwargs for image_bytes.
    """
    tried = 0
    for subject in _image_search_subjects(topic):
        try:
            # Search on the short subject but keep the full topic in the
            # relevance haystack, so the gate still judges against the article.
            hits = image_sourcing.find_images(subject, topic)
        except Exception as exc:
            print(f"    image_sourcing failed on {subject!r} ({exc})", flush=True)
            continue
        for hit in hits:
            if tried >= PHOTO_TRIES:
                break
            tried += 1
            picked = _try_photo(hit, topic)
            if picked:
                return picked

    # A beautiful picture of the article's own subject (Arun, 21 Nov 2026: "if
    # you write about a PEM electrolyser, let there be a beautiful PEM
    # electrolyser picture"). Gemini's image model first, then the free
    # generator; each must pass the same vision check, now including visual
    # quality and "not a chart".
    subject = (TOPICS.get(topic) or {}).get("image_prompt") or ""
    try:
        import image_audit
        for _ in range(2):
            img = image_audit.generate_image(topic, (TOPICS.get(topic) or {}).get("query") or "", subject)
            if not img:
                break
            ok, v = _vision(img, topic, "generated")
            if ok and v is not None:  # never accept an unchecked generated image
                print("Image: using a Gemini-generated picture of the subject.", flush=True)
                ext = "png" if img[:4] == b"\x89PNG" else "jpg"
                return {
                    "image_bytes": image_metadata.strip_metadata(img),
                    "mime": f"image/{'png' if ext == 'png' else 'jpeg'}",
                    "filename": f"{_slugify(topic)}.{ext}",
                    "alt": (v or {}).get("alt_text") or topic,
                    "caption": image_metadata.GENERATED_CAPTION,
                }
    except Exception as exc:
        print(f"    Gemini image step failed ({exc})", flush=True)
    for _ in range(2):
        img = fetch_contextual_image(topic)
        if img is None:
            break
        img = image_metadata.strip_metadata(img)
        ok, v = _vision(img, topic, "generated")
        if ok and v is not None:      # never accept an unchecked generated image
            print("Image: using a generated picture of the subject.", flush=True)
            return {
                "image_bytes": img,
                "mime": "image/jpeg",
                "alt": (v or {}).get("alt_text") or image_metadata.alt_from_prompt(subject, fallback=topic),
                "caption": image_metadata.GENERATED_CAPTION,
            }

    import cover_cards
    spec = dict((TOPICS.get(topic) or {}).get("cover") or {})
    spec["logo"] = cover_cards.site_logo(WP_URL)
    print("Image: no picture passed — drawing a cover card.", flush=True)
    return {
        "image_bytes": cover_cards.png_bytes(topic, **spec),
        "mime": "image/png",
        "filename": f"{_slugify(topic)}-cover.png",
        "alt": cover_cards.alt_text(topic),
        "caption": "",
    }


def _slugify(text: str, limit: int = 48) -> str:
    """Lowercase hyphenated slug for an upload filename, capped at `limit`."""
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:limit].rstrip("-") or "featured"


def _image_search_subjects(topic: str):
    """Short photo-search subjects for `topic`, most specific first.

    Commons full-text search takes the terms as a conjunction, so handing it a
    whole article title matches almost nothing that is a photograph: the query
    "Compressor Technologies for High-Pressure Green Hydrogen Storage" returns
    twelve results and every one is a PDF of a research paper. Two- and
    three-word subjects ("hydrogen compressor", "reverse osmosis plant") return
    real plant photography from the same endpoint.

    Deliberately explicit-only: subjects are curated per topic, never derived
    from the title. Deriving them was tried and is unsafe — the leading
    keywords of a title make a query loose enough that the 1-token relevance
    gate lets absurd results through. Measured on the real topic list, derived
    subjects returned a monitor *lizard* for "Water Quality Monitoring", a
    marine foraminifera ("Ammonia beccarii") for "Green Ammonia", and spray
    helicopters for "Control Valve Selection". That is the bedroom failure
    wearing a different hat, and a wrong photograph is worse than none.

    A topic with no `image_query` simply has no photo tier: it falls through
    to a diagram, and then to generation.
    """
    seen = set()
    explicit = (TOPICS.get(topic) or {}).get("image_query")
    candidates = list(explicit) if isinstance(explicit, (list, tuple)) else \
        ([explicit] if explicit else [])

    for c in candidates:
        c = (c or "").strip()
        if c and c.lower() not in seen:
            seen.add(c.lower())
            yield c


def fetch_contextual_image(topic: str) -> bytes | None:
    """Generate a topic-specific, photorealistic image via Pollinations FLUX.

    Last-resort source only — see choose_featured_image for the ordering.

    Tried IMAGE_ATTEMPTS times with backoff. A single HTTP 500 here used to be
    enough to lose an entire publish slot: no image trips the QC image rule,
    which is a BLOCKER, which parks the finished article as a draft.
    """
    image_prompt = (TOPICS.get(topic) or {}).get("image_prompt") or (
        f"professional industrial photograph, {topic}, green hydrogen technology facility, "
        "photorealistic, high detail engineering"
    )

    print(f"Generating contextual image for: {topic}", flush=True)
    encoded_prompt = urllib.parse.quote(image_prompt)

    for attempt in range(IMAGE_ATTEMPTS):
        # FLUX model produces significantly more photorealistic results than the default.
        # Random seed prevents Pollinations from serving the same cached image every
        # time a topic repeats — without it, identical prompts return identical images.
        # Re-rolling per attempt also sidesteps a single poisoned cache entry.
        seed = random.randint(1, 999_999)
        img_url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width=1200&height=675&nologo=true&model=flux&seed={seed}"
        )

        res = resilient.request_with_retry(
            "GET",
            img_url,
            attempts=1,
            label=f"pollinations (try {attempt + 1}/{IMAGE_ATTEMPTS})",
            timeout=90,
        )

        if res is not None and res.status_code == 200:
            # Pollinations can answer 200 with an HTML error page or a stub
            # body. Uploading that would satisfy "has an image" while putting
            # a broken picture on the post.
            content_type = res.headers.get("content-type", "")
            if content_type.startswith("image/") and len(res.content) >= MIN_IMAGE_BYTES:
                return res.content
            print(
                f"    pollinations: 200 but unusable body "
                f"({content_type or 'no content-type'}, {len(res.content)} bytes)",
                flush=True,
            )

        if attempt < IMAGE_ATTEMPTS - 1:
            resilient.sleep_backoff(attempt)

    print(f"Image generation failed after {IMAGE_ATTEMPTS} attempts.", flush=True)
    return None


def build_adsense_unit() -> str:
    """One responsive in-article AdSense unit, or '' when no slot is configured.

    Exactly one manual unit per article, on purpose. Auto Ads is already
    enabled site-wide; stacking manual units on top of it is how a page ends
    up over the ad-density line.
    """
    if not ADSENSE_SLOT_ID:
        return ""
    return (
        '<div style="margin:32px 0; text-align:center;">'
        '<ins class="adsbygoogle" style="display:block; text-align:center;" '
        'data-ad-layout="in-article" data-ad-format="fluid" '
        f'data-ad-client="{ADSENSE_CLIENT}" data-ad-slot="{ADSENSE_SLOT_ID}"></ins>'
        "<script>(adsbygoogle = window.adsbygoogle || []).push({});</script>"
        "</div>"
    )


def inject_adsense_unit(html: str) -> str:
    """Place the in-article unit at the nearest <h2> past the article midpoint.

    Anchoring to a heading keeps the ad on a natural section break rather than
    splitting a paragraph mid-argument.
    """
    unit = build_adsense_unit()
    if not unit:
        return html

    headings = list(re.finditer(r"<h2[\s>]", html, re.I))
    if not headings:
        print("No <h2> found — skipping in-article ad unit.", flush=True)
        return html

    midpoint = len(html) // 2
    target = next((m for m in headings if m.start() >= midpoint), headings[-1])
    print("Injected one in-article AdSense unit.", flush=True)
    return html[: target.start()] + unit + html[target.start() :]


# media ID -> public URL of each image this run uploaded, so a figure placed
# in the article body can point at it.
LAST_UPLOAD_URL: dict[int, str] = {}


def upload_image_to_wp(
    image_bytes: bytes,
    topic: str,
    *,
    mime: str = "image/jpeg",
    filename: str | None = None,
    alt: str | None = None,
    caption: str = "",
) -> int | None:
    """Upload image bytes to WordPress Media Library with alt text, return media ID.

    `caption` carries licence credit for CC BY / CC BY-SA photographs. It is
    stored on the attachment rather than in the post body so a later rewrite
    of the article cannot silently drop the credit and put us in breach.
    """
    if filename is None:
        ext = "png" if mime.endswith("png") else "jpg"
        filename = f"featured_{random.randint(1000, 9999)}.{ext}"
    media_headers = {
        "Content-Type": mime,
        "Content-Disposition": f'attachment; filename="{filename}"',
    }
    # Retried for the same reason the generation call is: a failed upload
    # leaves the post with no featured image, which is a QC blocker.
    res = resilient.request_with_retry(
        "POST",
        f"{WP_URL}/wp-json/wp/v2/media",
        attempts=3,
        label="wp/media-upload",
        headers=media_headers,
        auth=auth,
        data=image_bytes,
        timeout=60,
    )
    if res is None or res.status_code != 201:
        status = res.status_code if res is not None else "no response"
        print(f"Image upload failed: {status}", flush=True)
        if res is not None:
            print(res.text[:200], flush=True)
        return None

    media_id = res.json()["id"]
    LAST_UPLOAD_URL[media_id] = res.json().get("source_url", "")
    # Alt text is a BLOCKER in its own right, so this call is retried too —
    # an uploaded image with no alt text still holds the post as a draft.
    alt_res = resilient.request_with_retry(
        "POST",
        f"{WP_URL}/wp-json/wp/v2/media/{media_id}",
        attempts=3,
        label="wp/media-alt",
        auth=auth,
        json={
            "alt_text": alt or topic,
            "title": alt or topic,
            # Always sent, even empty: without it WordPress keeps whatever
            # caption it read out of the file's own metadata.
            "caption": caption,
        },
        timeout=30,
    )
    if alt_res is None or alt_res.status_code != 200:
        print(f"WARNING: alt text not set on media {media_id}", flush=True)

    print(f"Image uploaded — Media ID: {media_id}", flush=True)
    return media_id


def _normalize_title(t: str) -> str:
    """Title reduced to bare alphanumerics, for comparing two titles."""
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def fetch_existing_posts() -> list[dict]:
    """Every post (any status), newest first, as {"title", "norm", "date"}.

    WordPress returns posts newest first by default, and `date` is in the
    site's own timezone (IST), which is what the once-a-day guard compares.
    """
    posts, page = [], 1
    while True:
        try:
            res = requests.get(
                f"{WP_URL}/wp-json/wp/v2/posts",
                params={"per_page": 100, "page": page, "status": "publish,draft,pending,future",
                        "_fields": "title,date"},
                auth=auth,
                timeout=30,
            )
            if res.status_code != 200:
                break
            batch = res.json()
            if not batch:
                break
            for p in batch:
                t = html_lib.unescape(p["title"]["rendered"])
                posts.append({"title": t, "norm": _normalize_title(t), "date": p.get("date", "")})
            if len(batch) < 100:
                break
            page += 1
        except Exception as e:
            print(f"Title fetch error: {e}", flush=True)
            break
    return posts


def fetch_existing_titles() -> set[str]:
    """Fetch all existing post titles (any status) to avoid duplicate topics."""
    return {p["norm"] for p in fetch_existing_posts()}


def _today_ist() -> str:
    """Today's date in India, as YYYY-MM-DD (the site's timezone)."""
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    return datetime.datetime.now(ist).date().isoformat()


# Every other article is an engineering one (pumps/valves/water or design,
# manufacturing, testing and supply chain, alternating). The days between
# rotate through green hydrogen, an AI course lesson and an AI guide. Arun,
# 21 Nov 2026: "technical articles every alternate day ... include AI".
ENGINEERING = ["pvw", "eng", "tools"]
OTHER = ["hydrogen", "course", "ai"]


def cluster_of(title: str) -> str:
    """Which backlog cluster a topic title belongs to."""
    if title in pvw_topics.PVW_ORDER:
        return "pvw"
    if title in eng_topics.ENG_ORDER:
        return "eng"
    if title in tools_topics.TOOLS_ORDER:
        return "tools"
    if title in ai_topics.AI_ORDER:
        return "ai"
    if title in ai_courses.COURSE_ORDER:
        return "course"
    return "hydrogen"


def _queues(unused: list[str]) -> dict[str, list[str]]:
    """Unused topics per cluster, in publishing order."""
    return {
        "pvw": [t for t in pvw_topics.PVW_ORDER if t in unused],
        "eng": [t for t in eng_topics.ENG_ORDER if t in unused],
        "tools": [t for t in tools_topics.TOOLS_ORDER if t in unused],
        "ai": [t for t in ai_topics.AI_ORDER if t in unused],
        "course": [t for t in ai_courses.COURSE_ORDER if t in unused],
        "hydrogen": [t for t in unused if cluster_of(t) == "hydrogen"],
    }


def choose_topic(posts: list[dict], today: str | None = None,
                 force: bool = False) -> tuple[str | None, str]:
    """Decide what to write today, from the site's existing posts.

    Returns (topic, reason). topic is None when nothing should be written.

    * Once a day: if a backlog topic was already posted today (published or
      held as a draft), stop. A catch-up run later the same day can then
      retry a failed morning run without ever posting twice. `force` (manual
      runs) skips it.
    * Engineering every other day: after an engineering post comes one from
      the other group, and the other way round.
    * Within a group, the cluster after the one that group last used, so
      pumps/valves/water alternates with design-manufacturing-testing, and
      hydrogen, AI lessons and AI guides take turns. Empty clusters are
      skipped; if a whole group is empty, the other group carries on alone.
    * Within a cluster, the first topic with no post yet, in priority order.
    """
    by_norm = {_normalize_title(t): t for t in TOPICS}
    backlog_posts = [p for p in posts if p["norm"] in by_norm]
    if backlog_posts and not force:
        latest = backlog_posts[0]
        if (latest.get("date") or "")[:10] == (today or _today_ist()):
            return None, f"already posted today: {latest['title']!r}"

    existing = {p["norm"] for p in posts}
    queues = _queues([t for t in TOPICS if _normalize_title(t) not in existing])
    history = [cluster_of(by_norm[p["norm"]]) for p in backlog_posts]   # newest first
    last = history[0] if history else "hydrogen"

    def next_in(group: list[str]) -> str | None:
        """The group's next cluster with topics left, after the one it used last."""
        used = next((c for c in history if c in group), group[-1])
        i = group.index(used)
        for k in range(1, len(group) + 1):
            c = group[(i + k) % len(group)]
            if queues[c]:
                return c
        return None

    first, second = (OTHER, ENGINEERING) if last in ENGINEERING else (ENGINEERING, OTHER)
    for group in (first, second):
        cluster = next_in(group)
        if cluster:
            return queues[cluster][0], f"{cluster} turn (last post was {last})"
    return None, "topic backlog is used up"


def pick_topic() -> tuple[str, str]:
    """Pick today's topic, or exit cleanly when there is nothing to do.

    Returns (topic_key, post_title). No dated "Engineering Review" re-runs of
    old topics: a second article on the same subject is the near-duplicate
    content Google and AdSense penalise, so an empty backlog stops the run.
    """
    force = DRY_RUN or os.environ.get("FORCE_RUN", "").strip().lower() in ("1", "true", "yes")
    topic, reason = choose_topic(fetch_existing_posts(), force=force)
    if topic is None:
        if reason.startswith("topic backlog"):
            print("Topic backlog is used up — add new topics to TOPICS in generate_article.py "
                  "or pvw_topics.py. Nothing published today.", flush=True)
        else:
            print(f"Nothing to do: {reason}.", flush=True)
        exit(0)
    print(f"Topic choice: {reason}.", flush=True)
    return topic, topic


def infographic_summary(fig) -> str:
    """Plain-text version of an infographic, for the drafting prompt."""
    lines = [f"Figure: {fig.title}. {fig.caption}"]
    if isinstance(fig, diagrams.Matrix):
        lines.append("Columns: " + " | ".join(fig.columns))
        for label, cells in fig.rows:
            lines.append(f"- {label}: " + " | ".join(str(c).replace(chr(10), ' ') for c in cells))
    else:
        for st in getattr(fig, "stages", []):
            lines.append(f"- {st.label}: {st.detail.replace(chr(10), '; ')}")
    if getattr(fig, "footnote", ""):
        lines.append(f"Note: {fig.footnote}")
    return "\n".join(lines)


def upload_infographic(topic: str) -> tuple[int | None, str]:
    """Render and upload `topic`'s infographic. Returns (media_id, url) or (None, "")."""
    fig = (TOPICS.get(topic) or {}).get("infographic")
    if fig is None:
        return None, ""
    try:
        buf = io.BytesIO()
        diagrams.render_any(fig).save(buf, "PNG", optimize=True)
    except Exception as exc:  # a broken figure must not cost the article
        print(f"    infographic render failed ({exc}) — continuing without it.", flush=True)
        return None, ""
    print(f"Infographic: rendered '{fig.title}'", flush=True)
    media_id = upload_image_to_wp(
        buf.getvalue(), topic, mime="image/png",
        filename=f"{_slugify(fig.title)}-infographic.png",
        alt=f"Infographic: {fig.title}",
        caption=fig.caption,
    )
    return media_id, LAST_UPLOAD_URL.get(media_id or 0, "")


def insert_infographic(html: str, url: str, alt: str, caption: str) -> str:
    """Place the figure before the article's second <h2>.

    After the first section, not at the top: the opening has to answer the
    search question in text (the Engineering Insight box), and a figure
    there would push that answer below the fold on a phone.
    """
    alt_attr = html_lib.escape(alt, quote=True)
    # Drawn at 2x and linked to the full-size file, so a phone reader can tap
    # it open and zoom in rather than squint at a 360 px wide chart.
    src = html_lib.escape(url, quote=True)
    figure = (
        '<figure class="wp-block-image size-large" style="margin:28px 0;">'
        f'<a href="{src}" target="_blank" rel="noopener">'
        f'<img src="{src}" alt="{alt_attr}" width="1200" height="675" '
        'loading="lazy" style="width:100%; height:auto;" /></a>'
        f'<figcaption style="font-size:0.9em; color:#555;">{html_lib.escape(caption)} '
        '(Tap or click to enlarge.)</figcaption>'
        "</figure>"
    )
    heads = list(re.finditer(r"<h2[\s>]", html, re.I))
    if len(heads) >= 2:
        at = heads[1].start()
    elif heads:
        at = heads[0].start()
    else:
        at = len(html)
    return html[:at] + figure + html[at:]


def make_excerpt(html: str) -> str:
    """Meta-description-length excerpt from the Engineering Insight box."""
    m = re.search(r"Engineering Insight:</strong>\s*(.*?)</div>", html, re.S)
    text = m.group(1) if m else html
    text = re.sub(r"<[^>]+>", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    if len(text) <= 155:
        return text
    # Whole sentences when they fit; otherwise stop at a word, not mid-word.
    head = text[:156]
    end = max(head.rfind(". "), head.rfind("? "), head.rfind("! "))
    if end >= 50:
        return head[: end + 1]
    return head[: head.rfind(" ")].rstrip(",;:—–- ") + "…"


from html import escape as html_escape


def mark_checks(html: str) -> str:
    """Make the model's [CHECK] marks and experience slots stand out in the draft."""
    html = re.sub(r"\[CHECK\]", '<mark class="avt-check" style="background-color: #fff3a3;">[CHECK: confirm the source]</mark>', html)
    return html.replace('<p class="avt-field-slot">',
                        '<p class="avt-field-slot avt-check" style="background-color: #fff3a3; padding: 6px;">')


def editor_note(topic: str, html: str) -> str:
    """A box at the top of a held draft: what Arun adds before he publishes.

    It never reaches readers: qc_check blocks any article that still holds it,
    and the weekly QC audit flags a published post that does.
    """
    checks = len(re.findall(r"avt-check", html))
    return (
        '<div class="avt-editor-note" style="background-color: #fff8e1; border: 2px dashed #b8860b; '
        'padding: 14px 18px; margin-bottom: 20px;">'
        "<p><strong>Note for Arun (delete this box before publishing)</strong></p>"
        "<p>This draft was written by AI. To make it worth publishing, take 45 to 60 minutes:</p>"
        "<ol>"
        f"<li>Check the {checks} highlighted item(s): confirm each figure against the standard, a textbook "
        "or a maker's datasheet, or delete it. Then remove the highlight.</li>"
        f"<li>Add one real example from your work on {html_escape(topic.split(':')[0])}: what happened, "
        "what you checked, what you changed. Two or three paragraphs is enough.</li>"
        "<li>Say what you would choose and why, in one or two sentences of your own.</li>"
        "<li>Add one photo or hand sketch you are allowed to share, with a caption.</li>"
        "<li>Read the worked example once more and fix anything that does not match how plants really run.</li>"
        "</ol>"
        "<p>If the topic is not one you know first-hand, delete the draft. Two good articles a week beat three average ones.</p>"
        "</div>\n"
    )


def build_gemini_prompt(topic: str, news=None) -> str:
    """The full drafting prompt for one topic, formatting rules included."""
    query = (TOPICS.get(topic) or {}).get("query") or topic
    fig = (TOPICS.get(topic) or {}).get("infographic")
    figure_rules = ""
    if fig is not None:
        figure_rules = (
            "G. The site places this infographic in the article after your first section. "
            "Keep every number you give consistent with it, explain its contents in your own "
            "words, and do not write 'see the figure below' or describe its colours or layout:\n"
            + infographic_summary(fig) + "\n"
        )
    lesson = ai_courses.lesson_prompt(topic) if ai_courses.lesson_info(topic) else ""
    sources_rules = article_sources.prompt_rules(
        article_sources.sector_for(topic, cluster_of(topic)), lesson=bool(lesson))
    news_rules = article_sources.news_prompt(news or [])
    checklist = ("" if lesson else
                 "   - an <h2>Checklist for engineers</h2> section as a <ul>,\n")
    return f"""You are writing for Avoltium (avoltium.in), an independent engineering & AI consultancy run by
Arun Babu, a mechanical engineer with 15+ years in R&D and new product development across pumps
(lobe, AODD, gear, screw, centrifugal), valves (relief, globe, gate), water treatment and green
hydrogen electrolysers and their balance of plant. Readers are practising engineers, buyers and
students worldwide (not only India).

Write an original, practical engineering guide titled: "{topic}".
It must be the most useful page on the web for the Google search: "{query}".

=== WRITING STYLE: PLAIN ENGLISH, IN DEPTH (MOST IMPORTANT) ===

Write the way an experienced engineer explains something to a new colleague at the whiteboard:
deep and exact, but easy to follow. A final-year engineering student or an equipment buyer must
understand every paragraph on the first read.
- Short sentences: 12-18 words on average, none over 25. One idea per sentence.
- Short paragraphs: 2-4 sentences. Start each section with the point, then the detail.
- Plain words: "use" not "utilise", "many" not "myriad", "check" not "ascertain".
- Explain every technical term in a few plain words the first time you use it, e.g.
  "NPSH (the pressure margin that stops the liquid boiling at the pump inlet)".
- Use "you" and the active voice. Give a concrete example or a simple comparison for each hard idea.
- Sound like a person, not a brochure. Never use: {", ".join(readability.FILLER[:30])}.
- Depth comes from the method, the numbers and the reasons why — not from long words.

=== CONTENT RULES (STRICTLY FOLLOW ALL) ===

A. Answer the search question plainly in the first 100 words (inside the Engineering Insight box
   below), then go deeper. Use the search phrase "{query}" naturally (proper capitalisation and
   acronyms, word order may change to read well) in the first paragraph and in one <h2>.
B. Length 1,700–2,200 words (never under 1,500). Clear <h2>/<h3> structure. Include:
   - straight after the Engineering Insight box, a <ul> of 3–5 "Key points" (one short line each),
     introduced by <p><strong>Key points</strong></p>,
   - an <h2>Key terms in plain English</h2> section near the start: a <ul> of 4–6 terms, each
     "<strong>Term</strong>: one-sentence plain meaning",
   - at least one HTML <table> (comparison, typical values or selection criteria),
   - a worked example or step-by-step calculation with units wherever the topic allows,
{checklist}   - an <h2>Frequently asked questions</h2> section with 3–4 questions people actually search,
     each as <h3> + short answer paragraph.
C. Accuracy: every number needs units and a basis (e.g. "at 80 °C", "per kg H<sub>2</sub>").
   Give typical ranges rather than single "exact" figures. Cite standards by number and edition
   (e.g. API 520 Part I, ISO 22734:2019) and explain them in your own words — never quote standard text.
   If something is uncertain or varies by vendor, say so.
D. Honesty: do NOT invent case studies, client names, projects, test results, quotes, statistics,
   or personal anecdotes ("in my 15 years…"). No fake testimonials. No blockquotes of made-up quotes.
   Do NOT name Newtrace, ONGC or BPCL. No phone numbers.
E. Evergreen, engineer-to-engineer, plain English. No hype and no company announcements; recent
   news only as rule H allows.
F. End with a short paragraph inviting readers with a specific problem to contact Avoltium
   (do not add links; the site adds them).
I. Consistency check before you answer: the Key points, the body, the table and the FAQ answers must
   agree. State each limit, count or allowance once and reuse the same figure everywhere. Leave out
   any statistic or market claim ("more than half of…", "most buyers prefer…") you cannot tie to a
   named standard or source listed in the article.
J. Sources for numbers (11 Dec 2026): every figure a reader would base a decision on (a margin,
   a limit, an efficiency, a cost, a typical range) names its source in brackets straight after it,
   e.g. "(ISO 9906:2012)" or "(Karassik, Pump Handbook)". Use only standards, textbooks or sources
   named in this prompt or widely used ones you are sure exist. If you are not sure of a source,
   write [CHECK] straight after the figure instead; the editor will verify it. Never make up a source.
K. Human explanation: for each hard idea give one everyday comparison (a garden hose, a kettle, a
   bicycle pump) before the formula, and say why it matters on a real plant in one sentence. Leave
   two places where the editor can add his own experience: write exactly
   <p class="avt-field-slot">[Arun: add a real example from your work here]</p> after the worked
   example and before the FAQ. Do not write the example yourself.
{figure_rules}{lesson}{news_rules}{sources_rules}
=== FORMATTING RULES (STRICTLY FOLLOW ALL) ===

1. Output raw HTML only. Do NOT wrap the response in ```html or ``` code fences. Do not repeat the title as an <h1>.

2. Start immediately with a styled Engineering Insight box using this EXACT HTML (its text is the
   2–3 sentence direct answer to "{query}", under 300 characters):
   <div style="background-color: #f8f9fa; border-left: 4px solid #0056b3; padding: 15px; margin-bottom: 20px;"><strong>Engineering Insight:</strong> [Direct answer]</div>

3. Use <h2> and <h3> for all subheadings. Tables: <table style="width: 100%; border-collapse: collapse;"> with
   <th style="border: 1px solid #ccc; padding: 8px; background-color: #f2f2f2;"> and
   <td style="border: 1px solid #ccc; padding: 8px;">.

4. INLINE CSS RULES — CRITICAL:
   - ALWAYS use full hyphenated CSS property names in style attributes:
     ✓ background-color  ✗ backgroundcolor or backgroundColor
     ✓ border-left       ✗ borderleft
     ✓ margin-bottom     ✗ marginbottom
     ✓ font-size         ✗ fontsize
     ✓ font-weight       ✗ fontweight
     ✓ border-radius     ✗ borderradius
     ✓ border-collapse   ✗ bordercollapse
   - NEVER output <style> tags, CSS blocks, or @media rules. Inline styles only.

5. SCIENTIFIC NOTATION RULES — CRITICAL:
   - NEVER use LaTeX syntax: no backslashes (\\), no dollar signs ($), no \\Delta, \\eta, etc.
   - Use Unicode symbols directly: η (efficiency), Δ (delta), Ω (ohm), α, β, μ, °C
   - Chemical formulas: use HTML sub/sup tags → H<sub>2</sub>O, O<sub>2</sub>, CO<sub>2</sub>
   - Superscripts: m<sup>2</sup>, cm<sup>3</sup>, kWh/Nm<sup>3</sup>
   - Negative powers: 1 × 10<sup>−5</sup>, mg·s<sup>−1</sup>·m<sup>−1</sup> — never "10-5" or "s-1"
   - Write equations in plain readable form, e.g.
     V<sub>cell</sub> = E<sub>rev</sub> + η<sub>anode</sub> + η<sub>cathode</sub> + i·R<sub>ohmic</sub>
"""


# ─── Plain English ───────────────────────────────────────────────────────────

# Dry run: write the article and its readability numbers to a preview file and
# publish nothing (no image uploads, no post). Set by --dry-run or DRY_RUN=1.
DRY_RUN = os.environ.get("DRY_RUN", "").strip().lower() in ("1", "true", "yes")
SIMPLIFY_ATTEMPTS = 2


def plain_english(html: str) -> str:
    """Return `html`, or a plain-English edit of it that kept every fact.

    The draft is measured (readability.py). If it misses the targets, the
    model is asked for a plain-English edit, which replaces the draft only when
    every number, heading, table and list survived and the text is measurably
    easier. Otherwise the draft stands: an unclear sentence is better than a
    changed figure.
    """
    before = readability.measure(html)
    print(f"Readability (draft): {before.line()}", flush=True)
    if before.easy_enough():
        return html
    for attempt in range(1, SIMPLIFY_ATTEMPTS + 1):
        rewrite, model = resilient.generate_text(
            GEMINI_API_KEY, readability.simplify_prompt(html), timeout=300,
            omniroute_base_url=OMNIROUTE_BASE_URL or None,
            omniroute_api_key=OMNIROUTE_API_KEY or None,
        )
        rewrite = sanitize_content(rewrite) if rewrite else rewrite
        ok, why = readability.accept_rewrite(html, rewrite)
        if ok and (rewrite.count("[CHECK]") < html.count("[CHECK]")
                   or rewrite.count("avt-field-slot") < html.count("avt-field-slot")):
            ok, why = False, "dropped a [CHECK] mark or an experience slot"
        print(f"Plain-English edit {attempt} ({model}): {'accepted' if ok else 'rejected'} — {why}",
              flush=True)
        if ok:
            return rewrite
    return html


def write_preview(title: str, html: str, path: str = "article_preview.html") -> None:
    """Dry run output: the article, its readability and its QC result. Publishes nothing."""
    stats = readability.measure(html)
    issues = qc_check.check_content(html) + qc_check.check_title(title)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"<h1>{html_lib.escape(title)}</h1>\n<!-- {stats.line()} -->\n{html}")
    print(f"DRY RUN: '{title}' — {stats.line()}", flush=True)
    for sev, msg in issues:
        print(f"  QC {sev}: {msg}", flush=True)
    print(f"Preview written to {path}; nothing was published.", flush=True)


def simplify_existing(post_id: int, apply: bool = False) -> None:
    """Plain-English edit of a post already on the site.

    Without `apply` it only writes the preview and the before/after numbers.
    With it, the post body is updated — the provenance block and any figure
    are carried over untouched because they sit outside the edited text.
    """
    res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}",
                       params={"context": "edit", "_fields": "id,title,content"},
                       auth=auth, timeout=60)
    res.raise_for_status()
    post = res.json()
    title = html_lib.unescape(post["title"]["raw"])
    raw = post["content"]["raw"]
    # Keep the byline/further-reading block and figures out of the model's hands.
    tail = ""
    m = re.search(r"\n?<!-- avoltium:provenance -->.*", raw, re.S)
    if m:
        raw, tail = raw[:m.start()], m.group(0)
    figures = re.findall(r"<figure\b.*?</figure>", raw, re.S)
    body = raw
    for i, fig in enumerate(figures):
        body = body.replace(fig, f"<!--FIG{i}-->", 1)
    print(f"Post {post_id}: {title}", flush=True)
    new_body = plain_english(body)
    for i, fig in enumerate(figures):
        new_body = new_body.replace(f"<!--FIG{i}-->", fig, 1)
    if any(fig not in new_body for fig in figures):
        print("A figure did not survive the edit — keeping the original.", flush=True)
        return
    if new_body == raw or new_body.strip() == raw.strip():
        print("No change made.", flush=True)
        return
    if not apply:
        write_preview(title, new_body, path=f"simplified_{post_id}.html")
        return
    upd = resilient.request_with_retry(
        "POST", f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", attempts=3, label="wp/update",
        auth=auth, json={"content": new_body + tail}, timeout=60)
    ok = upd is not None and upd.status_code == 200
    print(f"Post {post_id} {'updated' if ok else 'NOT updated'}.", flush=True)
    if not ok:
        exit(1)


# ─── AI courses: navigation and the course page ─────────────────────────────

def _published_lessons() -> dict[str, dict]:
    """Published lesson posts: title -> {"id", "link"}."""
    out = {}
    for t in ai_courses.COURSE_ORDER:
        try:
            r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts",
                             params={"search": t.split(": ", 1)[-1][:60], "per_page": 10,
                                     "_fields": "id,title,link"}, auth=auth, timeout=30)
            for p in r.json() if r.status_code == 200 else []:
                if _normalize_title(html_lib.unescape(p["title"]["rendered"])) == _normalize_title(t):
                    out[t] = {"id": p["id"], "link": p["link"]}
        except Exception:
            continue
    return out


def _hub_page() -> dict | None:
    r = requests.get(f"{WP_URL}/wp-json/wp/v2/pages",
                     params={"slug": ai_courses.HUB_SLUG, "status": "publish,draft", "_fields": "id,link"},
                     auth=auth, timeout=30)
    pages = r.json() if r.status_code == 200 else []
    return pages[0] if pages else None


def course_context(topic: str) -> dict:
    """Course page URL and the previous lesson's (title, URL), for a lesson about to publish."""
    course, n = ai_courses.lesson_info(topic)
    published = _published_lessons()
    hub = _hub_page()
    hub_url = hub["link"] if hub else f"{WP_URL}/{ai_courses.HUB_SLUG}/"
    prev = None
    if n > 1:
        pt = ai_courses.post_title(course, n - 1)
        if pt in published:
            prev = (course.lessons[n - 2].title, published[pt]["link"])
    return {"hub_url": hub_url, "prev": prev, "published": published, "hub": hub}


def finish_lesson(topic: str, link: str, ctx: dict) -> None:
    """After a lesson is live: refresh the course page and give the previous lesson a Next link."""
    course, n = ai_courses.lesson_info(topic)
    published = {t: v["link"] for t, v in ctx["published"].items()}
    published[topic] = link
    body = ai_courses.hub_html(published)
    if ctx["hub"]:
        resilient.request_with_retry("POST", f"{WP_URL}/wp-json/wp/v2/pages/{ctx['hub']['id']}",
                                     attempts=3, label="wp/hub", auth=auth,
                                     json={"content": body}, timeout=60)
    else:
        resilient.request_with_retry("POST", f"{WP_URL}/wp-json/wp/v2/pages", attempts=3,
                                     label="wp/hub-create", auth=auth, timeout=60,
                                     json={"title": ai_courses.HUB_TITLE, "slug": ai_courses.HUB_SLUG,
                                           "status": "publish", "content": body})
    print("Course page updated.", flush=True)
    if n > 1:
        pt = ai_courses.post_title(course, n - 1)
        prev = ctx["published"].get(pt)
        if prev:
            r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts/{prev['id']}",
                             params={"context": "edit", "_fields": "content"}, auth=auth, timeout=60)
            raw = r.json()["content"]["raw"]
            prev_prev = None
            if n > 2:
                ppt = ai_courses.post_title(course, n - 2)
                if ppt in ctx["published"]:
                    prev_prev = (course.lessons[n - 3].title, ctx["published"][ppt]["link"])
            nav = ai_courses.nav_block(pt, ctx["hub_url"], prev_prev, (course.lessons[n - 1].title, link))
            resilient.request_with_retry("POST", f"{WP_URL}/wp-json/wp/v2/posts/{prev['id']}",
                                         attempts=3, label="wp/prev-nav", auth=auth, timeout=60,
                                         json={"content": ai_courses.replace_nav(raw, nav)})
            print(f"Previous lesson now links here: {pt}", flush=True)


# ─── Main ────────────────────────────────────────────────────────────────────

def _topic_news(topic: str) -> list:
    """Recent trade-press headlines on this topic; [] if the feeds fail."""
    spec = TOPICS.get(topic) or {}
    iq = spec.get("image_query") or []
    terms = ([iq] if isinstance(iq, str) else list(iq)) + [spec.get("query") or ""]
    try:
        items = article_sources.news_for(topic, terms, article_sources.sector_for(topic, cluster_of(topic)))
        print(f"News: {len(items)} trade-press headline(s) found.", flush=True)
        return items
    except Exception as exc:
        print(f"News: skipped ({exc}).", flush=True)
        return []


def main() -> None:
    """Generate one article and publish it, or hold it as a draft if QC fails."""
    topic, post_title = pick_topic()
    print(f"Selected topic: {topic}", flush=True)
    if post_title != topic:
        print(f"All topics covered — publishing dated review: {post_title}", flush=True)

    # 1. Check cache first before generating
    cache = get_cache()
    # The prompt is part of what produced the cached body, so it has to be
    # part of the key. Without it, editing build_gemini_prompt changes nothing
    # for 90 days on every topic already in the cache -- the old article comes
    # back and the new rules are never applied. Hashing the prompt text means
    # the key moves whenever the prompt does, with nothing to remember to bump.
    cache_params = {
        "style": "technical",
        "length": "1200",
        "prompt": hashlib.sha256(build_gemini_prompt("").encode()).hexdigest()[:16],
    }
    cached_content = cache.get_cached_content(topic, cache_params)
    # One bounded DELETE per run. Nothing else ever calls this, so without it
    # every superseded article body stays in the file forever.
    cache.clear_expired()

    html_content = None
    model_used = "cached"
    news_items = _topic_news(topic)

    if cached_content and not DRY_RUN:
        print("✓ Found cached article — skipping generation", flush=True)
        html_content = cached_content
        cache.log_api_call("gemini_cache_hit", tokens_used=0, cached=True)
    else:
        # Generate the article. Text generation is the step most likely to
        # fail outright, and it is the only one with nothing to undo — running it
        # before the image upload means a dead Gemini chain no longer strands an
        # orphaned image in the WordPress media library.
        print("Generating article via Gemini...", flush=True)
        html_content, model_used = resilient.generate_text(
            GEMINI_API_KEY,
            build_gemini_prompt(topic, news_items),
            models=ARTICLE_MODELS,
            # 300 s, not 90: on 17 and 18 Nov 2026 the main model was cut off
            # mid-answer at 90 s twice per run ("Read timed out") and every
            # article fell through to the weaker lite model. A 2,000-word
            # article from a thinking model simply takes longer than 90 s.
            timeout=300,
            omniroute_base_url=OMNIROUTE_BASE_URL or None,
            omniroute_api_key=OMNIROUTE_API_KEY or None,
        )
        if not html_content:
            print("ERROR: Could not generate content from any Gemini model.", flush=True)
            exit(1)
        print(f"Article generated with model {model_used}.", flush=True)

        # Plain-English pass, before caching so a re-run reuses the easy version.
        html_content = plain_english(sanitize_content(html_content))
        if DRY_RUN:
            write_preview(topic, html_content)
            return

        # Cache the generated content (estimate: 1200 words ≈ 1200 tokens)
        cache.cache_content(
            topic=topic,
            content=html_content,
            params=cache_params,
            tokens_saved=1200,
            ttl_days=90
        )
        cache.log_api_call("gemini", tokens_used=1200, cost_usd=0.024)

    # 2. Sanitize: remove CSS injection, fix broken property names, strip LaTeX
    html_content = sanitize_content(html_content)
    html_content = mark_checks(html_content)

    # 3. Inject internal SEO links (max 2 per anchor type)
    html_content = re.sub(
        r"(?i)\b(electrolyzer[s]?|electrolysis)\b",
        f'<a href="{WP_URL}/electrolyzer-calculator/" style="color:#0056b3; font-weight:bold;">\\1</a>',
        html_content,
        count=2,
    )
    html_content = re.sub(
        r"(?i)\b(water treatment|ultrapure water|water consumption)\b",
        f'<a href="{WP_URL}/water-consumption-treatment-calculator/" style="color:#0056b3; font-weight:bold;">\\1</a>',
        html_content,
        count=2,
    )

    # 3b. Closing invitation links to the Consulting page.
    html_content = link_consulting_cta(html_content)

    # 4a. Infographic in the body (pumps/valves/water topics). Rendered by
    #     diagrams.py from content written in pvw_topics.py, so it cannot
    #     carry a wrong picture; uploaded once and reused as the featured
    #     image when no photograph passes.
    infographic_id, infographic_url = upload_infographic(topic)
    if infographic_id and infographic_url:
        fig = TOPICS[topic]["infographic"]
        html_content = insert_infographic(
            html_content, infographic_url, f"Infographic: {fig.title}", fig.caption)
        print("Infographic placed in the article body.", flush=True)

    # 4b. Featured image, now that there is an article to attach it to
    featured_media_id = None
    picked = choose_featured_image(topic, infographic_id)
    if picked and picked.get("existing_media_id"):
        featured_media_id = picked["existing_media_id"]
    elif picked:
        featured_media_id = upload_image_to_wp(picked.pop("image_bytes"), topic, **picked)
    else:
        print("Skipping featured image — will publish without one.", flush=True)

    # 5. Quality gate — a defective article is held as a draft rather than
    #    published, so readers and Googlebot never see it. Every rule in
    #    qc_check exists because that defect once shipped live.
    qc_media = None
    if featured_media_id:
        qc_media = {
            "alt_text": topic,
            "media_details": {"width": 1200, "height": 675},
        }

    issues = qc_check.check_post(post_title, html_content, qc_media)
    fatal = qc_check.blockers(issues)
    for severity, message in issues:
        print(f"  QC {severity}: {message}", flush=True)

    publish_status = "publish"
    if os.environ.get("HOLD_AS_DRAFT", "").strip().lower() in ("1", "true", "yes"):
        # [CHECK] marks are expected in a draft Arun finishes himself; they
        # keep the article from going live, not the draft from being saved.
        fatal = [m for m in fatal if "[CHECK]" not in m and "editor note" not in m]
        # Owner review before anything goes live: the article waits as a draft
        # so a real detail from his own work can be added first.
        publish_status = "draft"
        print("HOLD_AS_DRAFT is on — saving as DRAFT for the owner's review.", flush=True)
        html_content = editor_note(topic, html_content) + html_content
    if fatal:
        publish_status = "draft"
        print(
            f"QC FAILED ({len(fatal)} blockers) — saving as DRAFT for human review "
            "instead of publishing.",
            flush=True,
        )
    else:
        print("QC passed.", flush=True)

    # 6. Ad unit goes in after the gate: qc_check measures body length from
    #    stripped tags, and inline script text would count toward the
    #    thin-content threshold and mask a genuinely short article.
    html_content = inject_adsense_unit(html_content)

    # 6b. Provenance block — byline, last-updated, AI disclosure and further
    #     reading. Added here so a new article ships with it rather than
    #     waiting for editorial_provenance.py to sweep the site afterwards.
    #     Note what this is not: it carries *further reading*, not citations.
    #     Nothing in the pipeline records which document a given sentence came
    #     from, so nothing here may be presented as evidence for one. Adding
    #     per-claim sources means writing the article from recorded sources in
    #     the first place — see editorial_standards.md §8.
    try:
        import editorial_provenance
        html_content += "\n" + editorial_provenance.build_block(
            title=post_title,
            reviewer=editorial_provenance.DEFAULT_REVIEWER,
            role=editorial_provenance.DEFAULT_ROLE,
            reviewed=datetime.date.fromisoformat(_today_ist()).strftime("%d %B %Y"),
            body=html_content,
            news=news_items,
        )
        print("Provenance block added.", flush=True)
    except Exception as exc:
        # A missing byline is not worth losing a finished article over.
        print(f"WARNING: provenance block not added ({exc}).", flush=True)

    # 6c. Course lessons end with course navigation (course page, previous
    #     lesson). The previous lesson gets its "Next" link after publishing.
    course_links = None
    if ai_courses.lesson_info(topic):
        course_links = course_context(topic)
        html_content += "\n" + ai_courses.nav_block(
            topic, course_links["hub_url"], course_links["prev"], None)

    # 7. Publish to WordPress with topic-specific categories and SEO excerpt
    #    (slugs for the categories added in Nov 2026 are created on first use).
    # Plus the sections recategorise.py files existing posts under (22 Nov
    # 2026): Learn > Fundamentals for explainers, Pumps or Valves, and the
    # engineering subjects, so new posts land where the menu points.
    extra = []
    try:
        import recategorise
        extra, _ = recategorise.plan_for(post_title, [], {})
    except Exception as exc:
        print(f"    extra categories skipped ({exc})", flush=True)
    # Tools & Standards subjects (12 Dec 2026): a post that names SolidWorks,
    # FEA, API 520, ISO 9001, RLHF... in its title, or twice in its text, is
    # filed under that subject and tagged with the tool (tools_subjects.py).
    tool_tags = []
    try:
        import tools_subjects
        tool_cats, tool_names = tools_subjects.subjects_for(post_title, html_content)
        if tool_names:
            tools_subjects.register(wp_categories, WP_URL, auth)
            extra += tool_cats
            tool_tags = tools_subjects.tag_ids(tool_names, WP_URL, auth)
    except Exception as exc:
        print(f"    tools & standards subjects skipped ({exc})", flush=True)
    categories = wp_categories.resolve(
        list((TOPICS.get(topic) or {}).get("categories", [59])) + extra, WP_URL, auth)
    print(f"Sending to WordPress as '{publish_status}' (categories: {categories})...", flush=True)
    payload = {
        "title": post_title,
        "content": html_content,
        "status": publish_status,
        "categories": categories,
        "excerpt": make_excerpt(html_content),
    }
    if featured_media_id:
        payload["featured_media"] = featured_media_id
    if tool_tags:
        payload["tags"] = tool_tags

    wp_res = resilient.request_with_retry(
        "POST",
        f"{WP_URL}/wp-json/wp/v2/posts",
        attempts=3,
        label="wp/publish",
        headers=headers,
        auth=auth,
        json=payload,
        timeout=60,
    )
    if wp_res is not None and wp_res.status_code == 201:
        post_id = wp_res.json()["id"]
        print(
            f"SUCCESS: '{post_title}' saved as {publish_status} "
            f"(Post ID: {post_id}, Media ID: {featured_media_id}).",
            flush=True,
        )
        # Non-zero exit makes the workflow run go red so a held draft is visible
        # in the Actions tab instead of passing silently.
        if course_links is not None and publish_status == "publish":
            try:
                finish_lesson(topic, wp_res.json().get("link", ""), course_links)
            except Exception as exc:   # navigation is not worth failing the run over
                print(f"WARNING: course page/navigation not updated ({exc}).", flush=True)
        if publish_status == "draft" and not fatal:
            print("Held as a draft for the owner's review (HOLD_AS_DRAFT).", flush=True)
        elif publish_status == "draft":
            print("Review the draft in WordPress before publishing.", flush=True)
            print("recover_drafts.py will retry the image on its next run.", flush=True)
            exit(1)
    else:
        status = wp_res.status_code if wp_res is not None else "no response"
        print(f"ERROR: Publish failed — {status}", flush=True)
        if wp_res is not None:
            print(wp_res.text[:500], flush=True)
        exit(1)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Generate and publish one Avoltium article.")
    ap.add_argument("--dry-run", action="store_true", help="write a preview, publish nothing")
    ap.add_argument("--topic", default="", help="with --dry-run: draft this backlog topic")
    ap.add_argument("--simplify-post", type=int, default=0,
                    help="plain-English edit of an existing post (preview unless --apply)")
    ap.add_argument("--apply", action="store_true", help="with --simplify-post: update the post")
    cli = ap.parse_args()
    if cli.dry_run:
        DRY_RUN = True
    if cli.simplify_post:
        simplify_existing(cli.simplify_post, apply=cli.apply and not DRY_RUN)
    elif DRY_RUN and cli.topic:
        if cli.topic not in TOPICS:
            raise SystemExit(f"Unknown topic: {cli.topic!r}")
        pick_topic = lambda: (cli.topic, cli.topic)  # noqa: E731
        main()
    else:
        main()
