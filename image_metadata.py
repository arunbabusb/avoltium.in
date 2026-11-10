"""Keep image-generator metadata out of what readers see.

Pollinations embeds its request as JSON inside the JPEG it returns
({"prompt": ..., "seed": ..., "model": "sana", "isMature": false, ...}).
When that file is uploaded, WordPress reads the embedded description and
copies it into the attachment's caption unless the upload sets a caption
itself. The generator only set a caption for credited photos, so every
generated featured image went live with the raw JSON printed under it.

This module holds the pieces both the one-off cleanup (fix_image_captions.py)
and the generator use:

  * is_leaked_metadata  - does a caption/alt/title contain that JSON?
  * prompt_from_leak     - recover the human prompt from it
  * alt_from_prompt      - turn the prompt into readable alt text
  * fix_content_captions - repair <figcaption>/[caption] text in a post body
  * strip_metadata       - re-encode image bytes with no EXIF/comments
"""

from __future__ import annotations

import html
import io
import json
import re

# Shown under every AI-generated featured image. Honest, short, and it
# replaces the JSON in the same spot.
GENERATED_CAPTION = "AI-generated illustration"

_LEAK_KEYS = ('"seed"', '"model"', '"originalprompt"', '"width"', '"ismature"',
              '"trackingdata"', '"enhance"', '"nologo"')

# Prompt fragments that describe how the picture should look, not what is in
# it. They are noise in alt text.
_STYLE_PATTERNS = [
    r"photo[- ]?realistic", r"hyper[- ]?realistic", r"ultra[- ]?realistic",
    r"(?:ultra |very |extremely |highly )?(?:high|fine|sharp) detail(?:ed)?(?: engineering)?",
    r"highly detailed", r"detailed", r"sharp focus", r"\d+k(?: resolution)?",
    r"(?:professional |industrial |macro |commercial |editorial |technical )*"
    r"(?:product |industrial |documentary |engineering |technical )?photograph(?:y)?",
    r"(?:cinematic|dramatic|studio|soft|natural|professional|clean|bright) lighting",
    r"depth of field", r"shallow depth of field", r"bokeh", r"award[- ]winning",
    r"masterpiece", r"best quality", r"high resolution", r"high quality",
    r"realistic", r"photo", r"render(?:ing)?", r"octane render", r"unreal engine",
    r"wide angle(?: shot)?", r"close[- ]up(?: shot)?", r"centered composition",
]
_STYLE_RE = re.compile(r"^\s*(?:" + "|".join(_STYLE_PATTERNS) + r")\s*$", re.I)

_LEAD_STYLE_RE = re.compile(
    r"^\s*(?:an?\s+)?(?:[\w-]+\s+){0,4}?(?:photograph(?:y)?|photo|image|picture|shot|"
    r"illustration|render(?:ing)?)\s+of\s+", re.I)

ALT_MAX_CHARS = 150


def _plain(text: str | None) -> str:
    """Unescape HTML entities and drop tags, so escaped JSON is still caught."""
    if not text:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", " ", str(text)))


def is_leaked_metadata(text: str | None) -> bool:
    """True when `text` carries an image generator's JSON request.

    Requires "prompt" plus at least one other generator key, so an article
    that merely talks about prompts is never touched.
    """
    t = _plain(text).lower()
    if '"prompt"' not in t and "pollinations" not in t:
        return False
    if "pollinations" in t and "{" in t:
        return True
    return any(k in t for k in _LEAK_KEYS)


def prompt_from_leak(text: str | None) -> str:
    """The original image prompt inside leaked metadata, or '' if absent.

    Tries real JSON first, then a regex, because WordPress truncates long
    captions in some places and a cut-off object no longer parses.
    """
    t = _plain(text)
    start, end = t.find("{"), t.rfind("}")
    if start != -1 and end > start:
        try:
            data = json.loads(t[start:end + 1])
            for key in ("originalPrompt", "prompt"):
                val = data.get(key)
                if isinstance(val, str) and val.strip():
                    return val.strip()
        except (ValueError, AttributeError):
            pass
    for key in ("originalPrompt", "prompt"):
        m = re.search(r'"' + key + r'"\s*:\s*"((?:[^"\\]|\\.)*)', t)
        if m and m.group(1).strip():
            try:
                return json.loads('"' + m.group(1) + '"').strip()
            except ValueError:
                return m.group(1).strip()
    return ""


def alt_from_prompt(prompt: str, fallback: str = "") -> str:
    """Readable alt text from a generation prompt.

    Drops style instructions ("photorealistic", "macro product photography"),
    keeps what is actually depicted, capitalises it and cuts it at a comma
    so it never ends mid-phrase.
    """
    # "Editorial documentary photography of <subject>" -> "<subject>"
    prompt = _LEAD_STYLE_RE.sub("", prompt or "")
    parts = [re.sub(r"\breal[- ]world\s+", "", p, flags=re.I).strip()
             for p in re.split(r"[,;]", prompt) if p.strip()]
    kept = [p for p in parts if p and not _STYLE_RE.match(p)]
    if not kept:
        return fallback.strip()
    alt = kept[0]
    for p in kept[1:]:
        if len(alt) + 2 + len(p) > ALT_MAX_CHARS:
            break
        alt += ", " + p
    if len(alt) > ALT_MAX_CHARS:
        alt = alt[:ALT_MAX_CHARS].rsplit(" ", 1)[0]
    alt = re.sub(r"\s+", " ", alt).strip(" ,.-")
    return (alt[:1].upper() + alt[1:]) if alt else fallback.strip()


_FIGCAPTION_RE = re.compile(r"(<figcaption\b[^>]*>)(.*?)(</figcaption>)", re.I | re.S)
_SHORTCODE_RE = re.compile(r"(\[caption\b[^\]]*\])(.*?)(\[/caption\])", re.I | re.S)


def fix_content_captions(content: str, caption: str = GENERATED_CAPTION) -> tuple[str, int]:
    """Replace leaked-JSON caption text inside a post body.

    Handles block-editor <figcaption> and classic [caption] shortcodes. Only
    the caption text changes; the image markup around it is left exactly as
    it was. Returns (new_content, number_of_captions_fixed).
    """
    fixed = 0

    def _fig(m: re.Match) -> str:
        nonlocal fixed
        if not is_leaked_metadata(m.group(2)):
            return m.group(0)
        fixed += 1
        return f"{m.group(1)}{html.escape(caption, quote=False)}{m.group(3)}"

    def _short(m: re.Match) -> str:
        nonlocal fixed
        body = m.group(2)
        if not is_leaked_metadata(body):
            return m.group(0)
        # Keep the <img> (and a wrapping <a>) — the caption is the text after it.
        img = re.match(r"\s*((?:<a\b[^>]*>\s*)?<img\b[^>]*>(?:\s*</a>)?)", body, re.I | re.S)
        if not img:
            return m.group(0)
        fixed += 1
        return f"{m.group(1)}{img.group(1)} {html.escape(caption, quote=False)}{m.group(3)}"

    out = _FIGCAPTION_RE.sub(_fig, content or "")
    out = _SHORTCODE_RE.sub(_short, out)
    return out, fixed


def strip_metadata(image_bytes: bytes) -> bytes:
    """Re-encode an image with no EXIF, XMP, comments or text chunks.

    Pillow carries a JPEG comment over to the saved file unless info is
    cleared, so the pixels are copied into an image with empty info.
    Returns the original bytes if the image cannot be decoded, so a decode
    problem never costs the article its picture.
    """
    try:
        from PIL import Image
        src = Image.open(io.BytesIO(image_bytes))
        fmt = (src.format or "JPEG").upper()
        if fmt == "PNG":
            clean = src.copy()
            clean.info = {}
            buf = io.BytesIO()
            clean.save(buf, "PNG", optimize=True)
        else:
            clean = src.convert("RGB")
            clean.info = {}
            buf = io.BytesIO()
            clean.save(buf, "JPEG", quality=88, optimize=True, progressive=True)
        return buf.getvalue()
    except Exception:
        return image_bytes
