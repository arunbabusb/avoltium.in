"""Crop-safe cover images for posts that have no suitable photograph.

Why
---
Arun (21 Nov 2026): featured images "very not clear". On the live home page:
  * infographics used as featured images were cropped by the Newspaper theme
    to a strip of half-words ("nt around the electro..."), because a chart is
    made of text and the theme crops every card to its own shape;
  * one generic stock scene ("engineers reviewing a green hydrogen project")
    was reused on several unrelated posts, including a water-chemistry guide;
  * two posts had no image at all.

A cover card fixes all three. It is drawn here, so it always matches its post,
and it is laid out for the crops the theme makes: 16:9 for article heads,
2:1 strips, a near-square, and 0.81:1 portrait tiles in the home-page mosaic.
Everything that carries meaning — the icon, the section label and a short
keyword — sits inside the centre 680x700 px of a 1600x900 canvas, which every
one of those crops keeps. The edges carry only decoration, so losing them
loses nothing.

The keyword is short on purpose: the theme already prints the full post title
over or beside the image, so the card names the subject, not the headline.
"""
from __future__ import annotations

import math
import re

from PIL import Image, ImageDraw

import diagrams

W, H = 1600, 900
SAFE_W, SAFE_TOP, SAFE_BOT = 680, 110, 790     # what every theme crop keeps
# Light "paper" cards in the Graphite & Volt palette. Arun, 24 Nov 2026: the
# old charcoal-and-green cards made the pictures "too dark to identify".
BG_TOP = (247, 245, 240)       # paper
BG_BOT = (236, 233, 224)       # warm paper, a shade darker at the foot
GRID = (224, 220, 209)         # faint blueprint grid
ACCENT = (96, 128, 22)         # deep volt green: icon strokes and section label
SOFT = (150, 154, 140)         # secondary strokes
INK = (21, 23, 26)             # graphite: keyword, wordmark, key strokes
MUTED = (110, 114, 120)

SECTIONS = {
    "pump": "PUMPS",
    "valve": "VALVES",
    "water": "WATER TREATMENT",
    "hydrogen": "GREEN HYDROGEN",
    "design": "DESIGN",
    "manufacturing": "MANUFACTURING",
    "testing": "TESTING & QUALITY",
    "emissions": "EMISSION TESTING",
    "supply": "SUPPLY CHAIN",
    "ai": "AI FOR ENGINEERING",
    "ai_news": "AI NEWS",
    "course": "AI COURSE",
    "engineering": "ENGINEERING",
}

_KIND_RULES = [
    ("course", r"\blesson\b|\bcourse\b"),
    ("ai_news", r"\bai news\b|ai briefing"),
    ("ai", r"\b(ai|llm|llms|language models?|machine learning|neural|prompt|rag|agents?|digital twin|"
           r"generative|computer vision|anomaly detection|gpt|gemini)\b"),
    ("emissions", r"emission|ldar|iso 15848|api 62[24]|api 641|helium leak"),
    ("manufacturing", r"how .* (are|is) made"),
    ("testing", r"\btest|inspection|ndt|leakage class|vibration|hydrostatic|fire test|"
                r"api 598|api 607|quality"),
    ("supply", r"supply|supplier|procure|vendor|incoterm|lead time|spare|en 10204|"
               r"certificate|expedit"),
    ("manufacturing", r"\bcast(ing|ings)?\b|forg|machin|weld|hardfac|heat treat|surface finish|"
                      r"assembl|alignment|stellite"),
    ("water", r"water|sewage|effluent|desalination|\bzld\b|\betp\b|\bstp\b|reverse osmosis|"
              r"ultrafiltration|cooling tower|sludge|\bro\b"),
    ("valve", r"valve|positioner|actuator"),
    ("pump", r"pump|npsh|impeller|seal|cavitation|affinity|shaft"),
    ("hydrogen", r"hydrogen|electroly|fuel cell|ammonia|balance of plant|lcoh|\bpem\b|"
                 r"\baem\b|alkaline|refuell?ing|iso 14687|iso 22734|bipolar"),
    ("design", r"design|tolerance|gd&t|fea|dfm|dfmea|value engineering|flange|stack-up"),
]


def _f(px: float, bold: bool = False):
    """A font `px` real pixels tall (diagrams._font works in layout units)."""
    return diagrams._font(px / diagrams.SCALE, bold=bold)


def kind_for(title: str) -> str:
    """Which icon and section label suit a post title."""
    t = title.lower()
    for kind, pat in _KIND_RULES:
        if re.search(pat, t):
            return kind
    return "engineering"


def keyword_for(title: str) -> str:
    """The short subject line for the card: the title before its colon, trimmed."""
    t = re.split(r"[:—–]| - ", title, maxsplit=1)[0].strip()
    for _ in range(3):
        t = re.sub(r"\s*\b(Explained|A Practical Guide|for Engineers|Step-by-Step)\s*$", "", t).strip(" ,")
    words = t.split()
    stop = {"of", "for", "and", "to", "in", "on", "vs", "the", "a", "an", "with", "from", "how"}
    while len(words) > 2 and (len(" ".join(words)) > 36 or words[-1].lower() in stop):
        words = words[:-1]
    return " ".join(words) or title[:36]


# ── Icons: simple line drawings, P&ID-style where a symbol exists ────────────

def _ring(d, cx, cy, r, w=10, fill=None):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ACCENT, width=w, fill=fill)


def _icon(d, kind, cx, cy, s=1.0):
    """Draw the icon for `kind`, centred on (cx, cy), about 240*s px across."""
    w = int(10 * s)
    if kind == "pump":
        _ring(d, cx, cy + 10 * s, 85 * s, w)
        d.rectangle([cx + 20 * s, cy - 115 * s, cx + 85 * s, cy - 40 * s], outline=ACCENT, width=w)
        d.line([(cx - 190 * s, cy + 10 * s), (cx - 85 * s, cy + 10 * s)], fill=ACCENT, width=w)
        d.polygon([(cx - 70 * s, cy + 140 * s), (cx + 70 * s, cy + 140 * s), (cx, cy + 75 * s)],
                  outline=ACCENT, width=w)
        _ring(d, cx, cy + 10 * s, 18 * s, w, fill=ACCENT)
    elif kind == "valve":
        d.polygon([(cx - 130 * s, cy - 70 * s), (cx - 130 * s, cy + 70 * s), (cx, cy)], outline=ACCENT, width=w)
        d.polygon([(cx + 130 * s, cy - 70 * s), (cx + 130 * s, cy + 70 * s), (cx, cy)], outline=ACCENT, width=w)
        d.line([(cx, cy), (cx, cy - 140 * s)], fill=ACCENT, width=w)
        d.line([(cx - 60 * s, cy - 140 * s), (cx + 60 * s, cy - 140 * s)], fill=ACCENT, width=w)
        d.line([(cx - 220 * s, cy), (cx - 130 * s, cy)], fill=ACCENT, width=w)
        d.line([(cx + 130 * s, cy), (cx + 220 * s, cy)], fill=ACCENT, width=w)
    elif kind == "water":
        pts = []
        for i in range(0, 181, 10):
            a = math.radians(i)
            pts.append((cx + 95 * s * math.cos(a), cy + 40 * s + 95 * s * math.sin(a)))
        pts = [(cx, cy - 150 * s), (cx + 95 * s, cy + 40 * s)] + pts + [(cx - 95 * s, cy + 40 * s)]
        pts = [(x, y - 25 * s) for x, y in pts]
        d.polygon(pts, outline=ACCENT, width=w)
        for k in (0, 1):
            y = cy + (152 + 22 * k) * s
            d.line([(cx - 170 * s + 60 * s * j, y + (12 * s if j % 2 else -12 * s)) for j in range(7)],
                   fill=SOFT, width=max(2, w // 2))
    elif kind == "hydrogen":
        hexa = [(cx + 150 * s * math.cos(math.radians(60 * i + 30)),
                 cy + 150 * s * math.sin(math.radians(60 * i + 30))) for i in range(6)]
        d.polygon(hexa, outline=ACCENT, width=w)
        f = _f(220 * s, bold=True)
        tw = d.textlength("H", font=f)
        d.text((cx - tw / 2 - 30 * s, cy - 135 * s), "H", font=f, fill=INK)
        f2 = _f(110 * s, bold=True)
        d.text((cx + tw / 2 - 25 * s, cy - 5 * s), "2", font=f2, fill=ACCENT)
    elif kind in ("design", "engineering"):
        _ring(d, cx, cy - 20 * s, 95 * s, w)
        d.line([(cx - 135 * s, cy - 20 * s), (cx + 135 * s, cy - 20 * s)], fill=SOFT, width=max(2, w // 2))
        d.line([(cx, cy - 155 * s), (cx, cy + 115 * s)], fill=SOFT, width=max(2, w // 2))
        y = cy + 150 * s
        d.line([(cx - 95 * s, y), (cx + 95 * s, y)], fill=ACCENT, width=w)
        for sx in (-1, 1):
            tip = cx + sx * 95 * s
            d.polygon([(tip, y), (tip - sx * 26 * s, y - 14 * s), (tip - sx * 26 * s, y + 14 * s)], fill=ACCENT)
            d.line([(tip, y - 40 * s), (tip, y + 25 * s)], fill=ACCENT, width=max(2, w // 2))
    elif kind == "manufacturing":
        teeth, r1, r2 = 10, 150 * s, 115 * s
        pts = []
        for i in range(teeth * 2):
            a0 = math.pi * i / teeth
            r = r1 if i % 2 == 0 else r2
            for da in (-0.12, 0.12):
                a = a0 + da
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, outline=ACCENT, width=w)
        _ring(d, cx, cy, 45 * s, w)
    elif kind in ("testing", "emissions"):
        r = 150 * s
        d.arc([cx - r, cy - r + 40 * s, cx + r, cy + r + 40 * s], 180, 360, fill=ACCENT, width=w)
        for i in range(0, 11):
            a = math.radians(180 + 18 * i)
            x0, y0 = cx + (r - 10 * s) * math.cos(a), cy + 40 * s + (r - 10 * s) * math.sin(a)
            x1, y1 = cx + (r - 40 * s) * math.cos(a), cy + 40 * s + (r - 40 * s) * math.sin(a)
            d.line([(x0, y0), (x1, y1)], fill=SOFT, width=max(2, w // 2))
        a = math.radians(300)
        d.line([(cx, cy + 40 * s), (cx + 120 * s * math.cos(a), cy + 40 * s + 120 * s * math.sin(a))],
               fill=INK, width=w)
        _ring(d, cx, cy + 40 * s, 16 * s, w, fill=ACCENT)
        if kind == "emissions":
            for k in range(3):
                x = cx - 60 * s + 60 * s * k
                d.arc([x - 22 * s, cy - 175 * s, x + 22 * s, cy - 125 * s], 200, 340, fill=SOFT, width=max(2, w // 2))
    elif kind == "supply":
        for k, (dx, dy) in enumerate(((-150, 40), (0, -60), (150, 40))):
            x, y = cx + dx * s, cy + dy * s
            d.rectangle([x - 55 * s, y - 45 * s, x + 55 * s, y + 45 * s], outline=ACCENT, width=w)
            d.line([(x - 55 * s, y - 10 * s), (x + 55 * s, y - 10 * s)], fill=SOFT, width=max(2, w // 2))
        for (x0, y0, x1, y1) in ((-95, 15, -55, -25), (55, -25, 95, 15)):
            d.line([(cx + x0 * s, cy + y0 * s), (cx + x1 * s, cy + y1 * s)], fill=INK, width=max(3, w // 2))
    elif kind in ("ai", "ai_news", "course"):
        layers = [(-150, (-80, 0, 80)), (0, (-120, -40, 40, 120)), (150, (-60, 60))]
        nodes = [[(cx + lx * s, cy + ly * s) for ly in ys] for lx, ys in layers]
        for a, b in zip(nodes, nodes[1:]):
            for p in a:
                for q in b:
                    d.line([p, q], fill=GRID if kind != "ai" else (196, 206, 168), width=max(2, w // 3))
        for layer in nodes:
            for (x, y) in layer:
                d.ellipse([x - 24 * s, y - 24 * s, x + 24 * s, y + 24 * s], fill=BG_BOT, outline=ACCENT, width=w)
        if kind == "course":
            # Mortarboard over the network: a lesson, not just a topic.
            top = cy - 175 * s
            d.polygon([(cx, top - 45 * s), (cx + 120 * s, top), (cx, top + 45 * s), (cx - 120 * s, top)],
                      fill=ACCENT)
            d.line([(cx + 120 * s, top), (cx + 120 * s, top + 70 * s)], fill=INK, width=max(3, w // 2))


# The site's own logo mark (transparent PNG, 512x512), placed above the
# wordmark at the foot of the safe zone. Arun, 21 Nov 2026: the Avoltium logo
# in the centre wherever it fits.
LOGO_PATH = "/wp-content/uploads/2026/03/cropped-logoseems_-removebg-preview-1.png"
_LOGO = {}


def site_logo(wp_url: str):
    """The logo as an RGBA image, fetched once per run; None if unavailable."""
    if "img" in _LOGO:
        return _LOGO["img"]
    img = None
    try:
        import io
        import requests
        r = requests.get(wp_url.rstrip("/") + LOGO_PATH, timeout=30,
                         headers={"User-Agent": "avoltium-covers/1.0"})
        if r.status_code == 200:
            img = Image.open(io.BytesIO(r.content)).convert("RGBA")
    except Exception:
        img = None
    _LOGO["img"] = img
    return img


def render(title: str, kind: str | None = None, keyword: str | None = None,
           logo: Image.Image | None = None) -> Image.Image:
    """The cover image for a post: 1600x900, meaning kept inside the crop-safe centre."""
    kind = kind or kind_for(title)
    keyword = keyword or keyword_for(title)
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):                         # vertical gradient
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3)))
    for x in range(0, W, 80):                  # blueprint grid, decoration only
        d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=GRID, width=1)
    # Corner brackets of the safe zone, faint: frames the subject.
    x0, x1 = (W - SAFE_W) / 2, (W + SAFE_W) / 2
    for (x, sx) in ((x0, 1), (x1, -1)):
        for (y, sy) in ((SAFE_TOP, 1), (SAFE_BOT, -1)):
            d.line([(x, y), (x + sx * 50, y)], fill=SOFT, width=3)
            d.line([(x, y), (x, y + sy * 50)], fill=SOFT, width=3)

    size = 92
    while size > 50:
        f_kw = _f(size, bold=True)
        lines = diagrams._wrap(d, keyword, f_kw, SAFE_W - 40)
        if len(lines) <= 2:
            break
        size -= 4
    # Two lines need the room: smaller icon and type, everything moved up, so
    # the keyword never runs into the logo row (Arun's screenshot, 22 Nov 2026:
    # "Natural Hydrogen" over the Avoltium wordmark).
    two = len(lines) == 2
    if two and size > 70:
        size = 70
        f_kw = _f(size, bold=True)
        lines = diagrams._wrap(d, keyword, f_kw, SAFE_W - 40)
    _icon(d, kind, W / 2, 290 if two else 330, s=0.75 if two else 0.9)

    label = SECTIONS.get(kind, "ENGINEERING")
    f_lab = _f(36 if two else 38, bold=True)
    lw = d.textlength(label, font=f_lab)
    d.text(((W - lw) / 2, 455 if two else 520), label, font=f_lab, fill=ACCENT)
    y = 515 if two else 598
    for ln in lines[:2]:
        tw = d.textlength(ln, font=f_kw)
        d.text(((W - tw) / 2, y), ln, font=f_kw, fill=INK)
        y += int(size * 1.15)
    if logo is not None:
        # Logo mark + wordmark, centred together at the foot of the safe zone.
        mark = logo.copy()
        mark.thumbnail((64, 64))
        f_word = _f(34, bold=True)
        ww = d.textlength("Avoltium", font=f_word)
        total = mark.width + 14 + ww
        x = (W - total) / 2
        y = SAFE_BOT - 76
        img.paste(mark, (int(x), int(y)), mark)
        d.text((x + mark.width + 14, y + (mark.height - 40) / 2), "Avoltium", font=f_word, fill=INK)
    else:
        f_site = _f(30)
        sw = d.textlength("avoltium.in", font=f_site)
        d.text(((W - sw) / 2, SAFE_BOT - 40), "avoltium.in", font=f_site, fill=MUTED)
    return img


def png_bytes(title: str, **kw) -> bytes:
    import io
    buf = io.BytesIO()
    render(title, **kw).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def alt_text(title: str) -> str:
    return f"{SECTIONS.get(kind_for(title), 'Engineering').title()} cover: {keyword_for(title)}"
