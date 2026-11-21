#!/usr/bin/env python3
"""Draw accurate process diagrams for topics no honest photograph covers.

Why draw instead of search
--------------------------
image_sourcing.find_image returns None for subjects like an EDI polishing
train or a PEM stack cutaway, because no correctly-licensed photograph of one
exists. The previous pipeline answered that gap by asking FLUX for a
photorealistic render, which produced a bedroom for the mixed-bed article.

A diagram does not have that failure mode. It contains exactly the boxes we
put in it, in the order we put them, with the labels we wrote. It cannot
hallucinate equipment, and being ours it needs no licence and carries no
attribution. For a process article a correct schematic is also simply more
useful than any photo — a reader wants the train order and the conductivity
targets, not a picture of a grey vessel.

Rendering
---------
Drawn directly to PNG with Pillow. WordPress rejects SVG uploads by default
for security, and cairosvg is not installed, so PNG is the format that can
actually become a featured image. 1200x675 matches the 16:9 the theme already
uses.

Adding a diagram means adding a DIAGRAMS entry — a title, a caption and the
stages. Everything in it is asserted by whoever writes it, so the numbers must
come from the article, not from the renderer.
"""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1200, 675
# Figures are laid out in 1200x675 units and drawn at SCALE times that, so a
# chart stays sharp on a phone or a retina screen and when a reader taps it
# to zoom. Until 21 Nov 2026 they were drawn at 1x with 16 px grey detail
# text, which Arun found unclear once the column shrank it.
SCALE = 2

# Muted technical palette. Deliberately not the saturated blue-and-orange of
# stock infographics — this should read as a reference drawing.
BG = (247, 248, 250)
INK = (28, 34, 43)
MUTED = (104, 116, 132)
RULE = (206, 213, 222)
# Body text inside boxes and cells. MUTED grey on white was too faint to read
# at article-column size, so detail text is near-black now.
DETAIL = (55, 65, 81)
BOX_FILL = (255, 255, 255)
# Dark green, in keeping with the site's "Engineering the Green Future" line
# (and Arun asked for no blue). Was (10, 102, 148) until 19 Nov 2026; figures
# already uploaded keep their colour.
ACCENT = (31, 111, 74)
ACCENT_SOFT = (225, 240, 231)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """A TrueType face at `size` layout units (drawn at SCALE), or Pillow's bitmap font."""
    size = int(round(size * SCALE))
    names = (["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold
             else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"])
    for name in names:
        for path in glob.glob(f"/usr/share/fonts/**/{name}", recursive=True):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    # Pillow's built-in bitmap font is unreadable at these sizes, but a poor
    # diagram still beats crashing the publish.
    return ImageFont.load_default()


@dataclass
class Stage:
    """One labelled box in a diagram, with optional second-line detail."""
    label: str
    detail: str = ""


@dataclass
class Diagram:
    """A figure: a title, a caption, and the boxes to draw between them."""
    title: str
    caption: str
    stages: List[Stage] = field(default_factory=list)
    footnote: str = ""
    # Arrows assert that one box leads to the next. That is true of a
    # feedwater train and false of a comparison: drawing AEL -> PEM -> SOEC
    # claims a progression between three alternatives that a reader is
    # supposed to choose between. Comparisons set this False.
    sequential: bool = True
    # Terms of which at least one must appear in the article title for this
    # figure to be used. Matching on the key alone put "Balance of plant
    # around the electrolyser island" on "Fuel Cell Balance of Plant"
    # (18 Nov 2026): the key was right and the domain was wrong. Every
    # electrolyser figure therefore also needs a hydrogen word in the title.
    requires: tuple = ()


@dataclass
class Layer:
    """One band in a cross-section, drawn to scale-ish thickness."""
    label: str
    detail: str = ""
    weight: int = 1          # relative thickness
    tint: tuple = (255, 255, 255)


@dataclass
class CrossSection:
    """A layered cutaway, for articles about what a cell is made of.

    The stage renderer draws a left-to-right process. A membrane electrode
    assembly is not a process — it is a sandwich, and the thing a reader needs
    is which layer sits against which, and how thick each is relative to its
    neighbours. Drawing that as five boxes with arrows between them would
    assert a flow that does not exist.
    """
    title: str
    caption: str
    layers: List[Layer] = field(default_factory=list)
    footnote: str = ""
    left_note: str = ""
    right_note: str = ""


class _ScaledDraw:
    """ImageDraw in layout units: every coordinate and width is multiplied by
    SCALE on the way in, and text lengths are divided by it on the way out, so
    the layout code reads exactly as it did at 1x."""

    def __init__(self, img: Image.Image, k: float = SCALE):
        self._d = ImageDraw.Draw(img)
        self.k = k

    def _pt(self, xy):
        return [(x * self.k, y * self.k) for x, y in xy]

    def _box(self, box):
        return [v * self.k for v in box]

    def textlength(self, text, font=None):
        return self._d.textlength(text, font=font) / self.k

    def text(self, xy, text, font=None, fill=None):
        self._d.text((xy[0] * self.k, xy[1] * self.k), text, font=font, fill=fill)

    def line(self, xy, fill=None, width=1):
        self._d.line(self._pt(xy), fill=fill, width=max(1, int(round(width * self.k))))

    def polygon(self, xy, fill=None, outline=None):
        self._d.polygon(self._pt(xy), fill=fill, outline=outline)

    def rectangle(self, box, fill=None, outline=None, width=1):
        self._d.rectangle(self._box(box), fill=fill, outline=outline,
                          width=max(1, int(round(width * self.k))))

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        self._d.rounded_rectangle(self._box(box), radius=radius * self.k, fill=fill,
                                  outline=outline, width=max(1, int(round(width * self.k))))

    def ellipse(self, box, fill=None, outline=None, width=1):
        self._d.ellipse(self._box(box), fill=fill, outline=outline,
                        width=max(1, int(round(width * self.k))))


def _canvas():
    """A blank figure and a layout-unit drawing context on it."""
    img = Image.new("RGB", (int(WIDTH * SCALE), int(HEIGHT * SCALE)), BG)
    return img, _ScaledDraw(img)


def _wrap(draw, text, font, max_width) -> List[str]:
    """Word-wrap, honouring explicit newlines as hard breaks.

    Stage details hold separate facts on separate lines. Flowing them together
    reads as one garbled sentence — "Municipal or bore water Turbidity and
    hardness removal" — so a \\n has to stay a break rather than collapse into
    a space.
    """
    lines: List[str] = []
    for paragraph in (text or "").split("\n"):
        cur = ""
        for w in paragraph.split():
            trial = f"{cur} {w}".strip()
            if draw.textlength(trial, font=font) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return [ln for ln in lines if ln]


def render(diagram: Diagram) -> Image.Image:
    """Draw a diagram: one row of boxes for up to four stages, two rows for more.

    Six boxes in one row left each about 150 px wide, which forced 13-16 px
    detail text (Nov 2026). Two rows of three give each box twice the width,
    so the text can be large enough to read in an article column. Sequential
    diagrams number their boxes, so the order is clear across rows too.
    """
    img, d = _canvas()
    margin = 60
    rule_y = _header(d, diagram.title, diagram.caption, margin)

    n = len(diagram.stages)
    if n == 0:
        d.rectangle([0, HEIGHT - 6, WIDTH, HEIGHT], fill=ACCENT_SOFT)
        return img

    per_row = n if n <= 4 else (n + 1) // 2
    rows = [diagram.stages[i:i + per_row] for i in range(0, n, per_row)]
    gap_x, gap_y = 34, 26
    box_w = (WIDTH - 2 * margin - gap_x * (per_row - 1)) / per_row
    foot_h = 50 if diagram.footnote else 0
    avail_top, avail_bot = rule_y + 24, HEIGHT - 16 - foot_h
    avail_h = avail_bot - avail_top - gap_y * (len(rows) - 1)
    PAD_TOP, PAD_BOT, LABEL_GAP = 22, 18, 6
    badge = 30 if diagram.sequential else 0

    # Largest fonts at which every box fits: labels and details shrink
    # together, so no box's text is cut and none is drawn over its border.
    for lab_size, det_size in ((26, 21), (25, 20), (24, 19), (23, 18), (22, 17),
                               (21, 16), (20, 15), (19, 14), (18, 13)):
        f_box, f_detail = _font(lab_size, bold=True), _font(det_size)
        inner = box_w - 28
        longest = max((w for st in diagram.stages for w in st.label.split()),
                      key=lambda w: d.textlength(w, font=f_box), default="")
        if d.textlength(longest, font=f_box) > inner - badge:
            continue
        label_lh, detail_lh = lab_size + 6, det_size + 6
        wrapped = []
        for st in diagram.stages:
            lab = _wrap(d, st.label, f_box, inner - badge)[:3]
            det = _wrap(d, st.detail, f_detail, inner) if st.detail else []
            wrapped.append((lab, det))
        heights = [PAD_TOP + len(lab) * label_lh + (LABEL_GAP + len(det) * detail_lh if det else 0) + PAD_BOT
                   for lab, det in wrapped]
        row_h = [max(heights[i:i + per_row]) for i in range(0, n, per_row)]
        if sum(row_h) <= avail_h and all(len(det) <= 6 for _, det in wrapped):
            break
    wrapped = [(lab, det[:7]) for lab, det in wrapped]

    total_h = sum(row_h) + gap_y * (len(rows) - 1)
    y = avail_top + max(0, (avail_bot - avail_top - total_h) / 2)
    idx = 0
    for r, row in enumerate(rows):
        h = row_h[r]
        # A short last row is centred under the one above it.
        x_start = margin + (per_row - len(row)) * (box_w + gap_x) / 2
        for c, stage in enumerate(row):
            lab, det = wrapped[idx]
            x0 = x_start + c * (box_w + gap_x)
            x1 = x0 + box_w
            d.rounded_rectangle([x0, y, x1, y + h], radius=10, fill=BOX_FILL, outline=RULE, width=2)
            d.rounded_rectangle([x0, y, x1, y + 7], radius=3, fill=ACCENT)
            ty = y + PAD_TOP
            if diagram.sequential:
                # Step number: the order reads at a glance, row breaks included.
                d.ellipse([x0 + 12, ty - 2, x0 + 12 + 26, ty + 24], fill=ACCENT)
                num = str(idx + 1)
                f_num = _font(16, bold=True)
                d.text((x0 + 25 - d.textlength(num, font=f_num) / 2, ty + 1), num, font=f_num,
                       fill=(255, 255, 255))
            for line in lab:
                tw = d.textlength(line, font=f_box)
                cx = x0 + badge / 2 + (box_w - tw) / 2
                d.text((cx, ty), line, font=f_box, fill=INK)
                ty += label_lh
            if det:
                ty += LABEL_GAP
                for line in det:
                    tw = d.textlength(line, font=f_detail)
                    d.text((x0 + (box_w - tw) / 2, ty), line, font=f_detail, fill=DETAIL)
                    ty += detail_lh
            if diagram.sequential and c < len(row) - 1:
                ax0, ax1, ay = x1 + 7, x1 + gap_x - 7, y + h / 2
                d.line([(ax0, ay), (ax1 - 5, ay)], fill=ACCENT, width=3)
                d.polygon([(ax1, ay), (ax1 - 11, ay - 7), (ax1 - 11, ay + 7)], fill=ACCENT)
            idx += 1
        y += h + gap_y

    if diagram.footnote:
        f_foot = _font(17)
        fy = y - gap_y + 22
        for line in _wrap(d, diagram.footnote, f_foot, WIDTH - 2 * margin)[:2]:
            d.text((margin, fy), line, font=f_foot, fill=MUTED)
            fy += 23

    d.rectangle([0, HEIGHT - 6, WIDTH, HEIGHT], fill=ACCENT_SOFT)
    return img


@dataclass
class Matrix:
    """A comparison grid: options across the top, criteria down the side.

    The stage renderer draws a process, and arrows between alternatives would
    claim a progression that is not there (see Diagram.sequential). Selection
    articles — check valve types, pump materials, UF vs RO — need the reader
    to compare options criterion by criterion, which is a table, so this draws
    one as a figure.
    """
    title: str
    caption: str
    columns: List[str] = field(default_factory=list)     # option names
    rows: List[tuple] = field(default_factory=list)       # (criterion, [cell per column])
    footnote: str = ""


def _header(d, title: str, caption: str, margin: int) -> int:
    """Draw the shared title, caption and rule; return the y of the rule."""
    size = 40
    f_title = _font(size, bold=True)
    while size > 24 and d.textlength(title, font=f_title) > WIDTH - 2 * margin:
        size -= 2
        f_title = _font(size, bold=True)
    d.text((margin, 40 + (40 - size) // 2), title, font=f_title, fill=INK)
    y = 96
    f_cap = _font(22)
    for line in _wrap(d, caption, f_cap, WIDTH - 2 * margin)[:2]:
        d.text((margin, y), line, font=f_cap, fill=MUTED)
        y += 28
    d.line([(margin, y + 12), (WIDTH - margin, y + 12)], fill=RULE, width=2)
    return y + 12


def render_matrix(mx: Matrix) -> Image.Image:
    """Draw a comparison grid at the module's fixed canvas size."""
    img, d = _canvas()
    margin = 60
    rule_y = _header(d, mx.title, mx.caption, margin)

    ncol = len(mx.columns)
    if ncol == 0 or not mx.rows:
        return img
    # Label column as wide as its longest word needs, within limits.
    probe = _font(19, bold=True)
    longest = max((w for label, _ in mx.rows for w in label.split()),
                  key=lambda w: d.textlength(w, font=probe), default="")
    label_w = min(280, max(200, d.textlength(longest, font=probe) + 40))
    col_w = (WIDTH - 2 * margin - label_w) / ncol
    foot_h = 50 if mx.footnote else 0
    top, bottom = rule_y + 20, HEIGHT - 16 - foot_h

    # Largest cell font at which the whole grid fits under the rule.
    for size in (21, 20, 19, 18, 17, 16, 15, 14, 13):
        f_cell, f_head = _font(size), _font(size + 2, bold=True)
        f_lab = _font(size, bold=True)
        lh = size + 5
        head = [_wrap(d, c, f_head, col_w - 20)[:2] for c in mx.columns]
        head_h = 18 + max(len(h) for h in head) * (lh + 2)
        body = []
        for label, cells in mx.rows:
            lab = _wrap(d, label, f_lab, label_w - 20)[:3]
            cl = [_wrap(d, str(c), f_cell, col_w - 20)[:4] for c in cells]
            body.append((lab, cl, 16 + max([len(lab)] + [len(c) for c in cl]) * lh))
        total = head_h + sum(h for *_, h in body)
        if total <= bottom - top:
            break

    y0 = top + max(0, (bottom - top - total) / 2)
    x_end = WIDTH - margin
    # Header band.
    d.rounded_rectangle([margin + label_w, y0, x_end, y0 + head_h], radius=8, fill=ACCENT_SOFT)
    for j, lines in enumerate(head):
        cx = margin + label_w + j * col_w
        ty = y0 + (head_h - len(lines) * (lh + 2)) / 2
        for ln in lines:
            tw = d.textlength(ln, font=f_head)
            d.text((cx + (col_w - tw) / 2, ty), ln, font=f_head, fill=ACCENT)
            ty += lh + 2
    y = y0 + head_h
    for i, (lab, cl, h) in enumerate(body):
        if i % 2 == 0:
            d.rectangle([margin, y, x_end, y + h], fill=BOX_FILL)
        ty = y + (h - len(lab) * lh) / 2
        for ln in lab:
            d.text((margin + 12, ty), ln, font=f_lab, fill=INK)
            ty += lh
        for j, lines in enumerate(cl):
            cx = margin + label_w + j * col_w
            ty = y + (h - len(lines) * lh) / 2
            for ln in lines:
                tw = d.textlength(ln, font=f_cell)
                d.text((cx + (col_w - tw) / 2, ty), ln, font=f_cell, fill=DETAIL)
                ty += lh
        d.line([(margin, y + h), (x_end, y + h)], fill=RULE, width=1)
        y += h
    for j in range(ncol):
        cx = margin + label_w + j * col_w
        d.line([(cx, y0), (cx, y)], fill=RULE, width=1)

    if mx.footnote:
        fy = y + 20
        for line in _wrap(d, mx.footnote, _font(17), WIDTH - 2 * margin)[:2]:
            d.text((margin, fy), line, font=_font(17), fill=MUTED)
            fy += 23
    d.rectangle([0, HEIGHT - 6, WIDTH, HEIGHT], fill=ACCENT_SOFT)
    return img


def render_any(fig) -> Image.Image:
    """Render a Diagram, Matrix or CrossSection with the right renderer."""
    if isinstance(fig, Matrix):
        return render_matrix(fig)
    if isinstance(fig, CrossSection):
        return render_cross_section(fig)
    return render(fig)


def render_cross_section(cs: CrossSection) -> Image.Image:
    """Draw a layered cutaway with the stack running left to right."""
    img, d = _canvas()

    f_title = _font(38, bold=True)
    f_cap = _font(20)
    f_lab = _font(17, bold=True)
    f_det = _font(14)
    f_foot = _font(15)
    f_side = _font(16, bold=True)

    margin = 60
    size = 38
    while size > 24 and d.textlength(cs.title, font=f_title) > WIDTH - 2 * margin:
        size -= 2
        f_title = _font(size, bold=True)
    d.text((margin, 52 + (38 - size) // 2), cs.title, font=f_title, fill=INK)

    y = 108
    for line in _wrap(d, cs.caption, f_cap, WIDTH - 2 * margin)[:2]:
        d.text((margin, y), line, font=f_cap, fill=MUTED)
        y += 26
    d.line([(margin, y + 14), (WIDTH - margin, y + 14)], fill=RULE, width=2)

    if not cs.layers:
        return img

    # Bands run left-to-right; labels alternate above and below so adjacent
    # thin layers (a catalyst coat next to a membrane) do not collide. The
    # band has to start far enough down that a two-line label with a two-line
    # detail still clears the caption rule above it — at the first attempt the
    # "Cathode catalyst" label was drawn straight through the caption.
    rule_y = y + 14
    LEADER, MAX_LABEL_H = 14, 76
    top = rule_y + LEADER + MAX_LABEL_H + 16
    band_h = 150
    total_w = WIDTH - 2 * margin
    weights = sum(max(1, layer.weight) for layer in cs.layers)
    x = margin
    for i, layer in enumerate(cs.layers):
        w = total_w * max(1, layer.weight) / weights
        d.rectangle([x, top, x + w, top + band_h], fill=layer.tint, outline=RULE, width=2)

        above = i % 2 == 0
        cx = x + w / 2
        leader_y = top - 4 if above else top + band_h + 4
        tip_y = top - LEADER if above else top + band_h + LEADER
        d.line([(cx, leader_y), (cx, tip_y)], fill=RULE, width=2)

        lab = _wrap(d, layer.label, f_lab, max(w + 44, 120))[:2]
        det = _wrap(d, layer.detail, f_det, max(w + 44, 120))[:2] if layer.detail else []
        block_h = len(lab) * 20 + len(det) * 17
        ty = tip_y - block_h if above else tip_y
        for line in lab:
            tw = d.textlength(line, font=f_lab)
            d.text((cx - tw / 2, ty), line, font=f_lab, fill=INK)
            ty += 20
        for line in det:
            tw = d.textlength(line, font=f_det)
            d.text((cx - tw / 2, ty), line, font=f_det, fill=MUTED)
            ty += 17
        x += w

    # Electrode-side captions sit inside the outer faces, inset far enough not
    # to be clipped by the frame — right-aligning flush to the margin put
    # "H₂ out" half off the canvas.
    mid = top + band_h / 2
    INSET = 16
    if cs.left_note:
        d.text((margin + INSET, mid - 9), cs.left_note, font=f_side, fill=ACCENT)
    if cs.right_note:
        tw = d.textlength(cs.right_note, font=f_side)
        d.text((WIDTH - margin - INSET - tw, mid - 9), cs.right_note, font=f_side, fill=ACCENT)

    if cs.footnote:
        fy = HEIGHT - 58
        for line in _wrap(d, cs.footnote, f_foot, WIDTH - 2 * margin)[:2]:
            d.text((margin, fy), line, font=f_foot, fill=MUTED)
            fy += 20

    d.rectangle([0, HEIGHT - 6, WIDTH, HEIGHT], fill=ACCENT_SOFT)
    return img


# Cross-sections keyed the same way as DIAGRAMS. Every layer and figure is
# asserted by the articles these illustrate.
CROSS_SECTIONS: Dict[str, CrossSection] = {
    "pem electrolyzer": CrossSection(
        title="Inside a PEM electrolysis cell",
        caption="The membrane electrode assembly, anode on the left, cathode on the right.",
        left_note="O₂ out",
        right_note="H₂ out",
        layers=[
            Layer("Bipolar plate", "Titanium flow field", 3, (226, 232, 240)),
            Layer("Porous transport layer", "Sintered titanium", 2, (203, 213, 225)),
            Layer("Anode catalyst", "Iridium oxide", 1, (191, 219, 254)),
            Layer("PFSA membrane", "Proton conduction\nGas separation", 2, (255, 247, 214)),
            Layer("Cathode catalyst", "Platinum on carbon", 1, (187, 247, 208)),
            Layer("Porous transport layer", "Carbon paper", 2, (203, 213, 225)),
            Layer("Bipolar plate", "Flow field", 3, (226, 232, 240)),
        ],
        footnote="Band widths are relative, not to scale. The catalyst layers are the "
                 "thinnest and the most expensive part of the cell, and the two the "
                 "article's degradation section is about.",
    ),
    "bipolar plate": CrossSection(
        title="Where a bipolar plate sits, and what it has to survive",
        caption="The plate carries current and flow, and faces the harshest chemistry in the cell.",
        left_note="Anode side",
        right_note="Cathode side",
        layers=[
            Layer("Coating", "Passivation against\noxidation", 1, (254, 226, 226)),
            Layer("Substrate", "Titanium or coated\nstainless", 4, (226, 232, 240)),
            Layer("Flow field", "Machined or formed\nchannels", 3, (203, 213, 225)),
            Layer("Contact face", "Against the porous\ntransport layer", 2, (191, 219, 254)),
        ],
        footnote="Contact resistance at the plate interface and coating integrity set both "
                 "cell efficiency and how long the plate lasts under load cycling.",
    ),
}


def cross_section_for(title: str) -> Optional[CrossSection]:
    """Match an article title to a cross-section, longest key first."""
    t = (title or "").lower()
    for key in sorted(CROSS_SECTIONS, key=len, reverse=True):
        if key in t:
            return CROSS_SECTIONS[key]
    return None


# Diagrams keyed by a topic fragment matched case-insensitively against the
# article title. Every figure here is asserted by the article it illustrates;
# nothing is inferred by the renderer.
DIAGRAMS: Dict[str, Diagram] = {
    "mixed-bed": Diagram(
        title="Ultrapure feedwater train for PEM electrolysis",
        caption="Typical polishing sequence and the conductivity target at each stage.",
        stages=[
            Stage("Raw feed", "Municipal or bore water\nTurbidity and hardness removal"),
            Stage("Reverse osmosis", "Bulk ion rejection\n~95-99% of dissolved solids"),
            Stage("EDI", "Continuous electro-regeneration\nNo acid or caustic handling"),
            Stage("Mixed-bed polish", "Cation and anion resin\nFinal trace ion capture"),
            Stage("Stack feed", "Target >15 MΩ·cm\nContinuous resistivity monitoring"),
        ],
        footnote="EDI removes the regeneration chemistry a mixed bed needs; a polishing bed "
                 "downstream still guards the stack against resin bleed and EDI upset.",
    ),
    "electrodeionization": Diagram(
        title="Ultrapure feedwater train for PEM electrolysis",
        caption="Typical polishing sequence and the conductivity target at each stage.",
        stages=[
            Stage("Raw feed", "Municipal or bore water\nTurbidity and hardness removal"),
            Stage("Reverse osmosis", "Bulk ion rejection\n~95-99% of dissolved solids"),
            Stage("EDI", "Continuous electro-regeneration\nNo acid or caustic handling"),
            Stage("Mixed-bed polish", "Cation and anion resin\nFinal trace ion capture"),
            Stage("Stack feed", "Target >15 MΩ·cm\nContinuous resistivity monitoring"),
        ],
        footnote="EDI removes the regeneration chemistry a mixed bed needs; a polishing bed "
                 "downstream still guards the stack against resin bleed and EDI upset.",
    ),
    "balance of plant": Diagram(
        title="Balance of plant around the electrolyser island",
        caption="The systems outside the stack that determine plant availability.",
        stages=[
            Stage("Power conditioning", "Transformer and rectifier\nDC ripple control"),
            Stage("Water treatment", "RO, EDI and polishing\nFeed conductivity control"),
            Stage("Electrolyser island", "Stacks and process skids\nGas-liquid separation"),
            Stage("Gas processing", "Deoxygenation and drying\nPurity to specification"),
            Stage("Compression", "Storage or pipeline pressure\nBuffer management"),
        ],
        footnote="BOP typically dominates both installed cost and unplanned downtime, "
                 "which is why availability work rarely starts at the stack.",
    ),
    # Three separate BOP articles exist — strategies, pumps and
    # instrumentation, and testing and maintenance. Matching all of them to
    # one figure would put the identical image on three posts, which is the
    # duplicate-image problem the old pipeline carried a random seed to avoid.
    # More specific keys are checked first, so these win over "balance of plant".
    "pumps, cooling and instrumentation": Diagram(
        title="Pumps, cooling and instrumentation around the stack",
        caption="The rotating and measuring equipment an electrolyser island depends on.",
        stages=[
            Stage("Feedwater pumps", "Dosing and transfer duty\nNPSH margin at suction"),
            Stage("Circulation pumps", "Electrolyte or coolant loop\nSeal and material compatibility"),
            Stage("Control valves", "Flow and pressure regulation\nCv sizing to turndown"),
            Stage("Instrumentation", "Flow, pressure, temperature\nConductivity and gas purity"),
            Stage("Control system", "Interlocks and trips\nAlarm rationalisation"),
        ],
        footnote="Pump and valve selection sets the achievable turndown, which decides how "
                 "well the plant follows a variable renewable supply.",
    ),
    "testing and maintenance": Diagram(
        title="Balance of plant testing and maintenance cycle",
        caption="Commissioning through steady-state upkeep for an electrolyser plant.",
        stages=[
            Stage("Pre-commissioning", "Line flushing and cleanliness\nInstrument loop checks"),
            Stage("Functional testing", "Interlocks and trips\nControl loop tuning"),
            Stage("Performance test", "Output and purity against spec\nBaseline for later drift"),
            Stage("Planned maintenance", "Seals, filters and resin beds\nCalibration intervals"),
            Stage("Condition monitoring", "Vibration and leak detection\nTrend against baseline"),
        ],
        footnote="The performance test matters twice: once as acceptance, and again as the "
                 "baseline every later degradation measurement is compared against.",
    ),
    "thermal management": Diagram(
        title="Heat rejection path in an industrial electrolyser",
        caption="Where stack inefficiency ends up, and what removes it.",
        stages=[
            Stage("Stack losses", "Ohmic and overpotential heat\nRises with current density"),
            Stage("Process loop", "Deionised coolant\nStack outlet temperature control"),
            Stage("Heat exchanger", "Plate or shell-and-tube\nLoop isolation"),
            Stage("Rejection", "Cooling tower or dry cooler\nAmbient dependent"),
            Stage("Recovery", "Optional low-grade offtake\nDistrict or process heat"),
        ],
        footnote="Recovered heat is low grade. It is worth capturing only where an offtaker "
                 "sits close enough for the pipework to pay back.",
    ),
    # The six below cover articles whose subject is a comparison, a cost
    # structure or a shift in emphasis. None of them has an honest photograph:
    # a search for their subjects returns either abstractions or, in the worst
    # case, something actively misleading — "green hydrogen plant" on Commons
    # returns chlorophyll molecule renders. Every figure is taken from the
    # article it illustrates.
    "green hydrogen explained": Diagram(
        title="Three commercial electrolyser architectures",
        caption="How the mature routes differ where it matters for plant design.",
        stages=[
            Stage("Alkaline (AEL)", "KOH 20-30 wt%, nickel electrodes\n60-90 °C, up to 30 bar\n"
                                    "0.2-0.6 A/cm², slow to ramp"),
            Stage("PEM", "PFSA membrane, IrO₂ and Pt\n1.5-3.0 A/cm²\n"
                         "Sub-second ramp, 5-120% turndown"),
            Stage("Solid oxide (SOEC)", "Yttria-stabilised zirconia\n650-850 °C\n"
                                        "Trades electricity for heat"),
        ],
        footnote="Splitting water needs 33.3 kWh/kg H₂ on the lower heating value. Real "
                 "systems draw 48-65 kWh/kg once overpotentials, separation and rectification "
                 "are counted.",
        sequential=False,
    ),
    "lcoh": Diagram(
        title="What sets the levelised cost of hydrogen",
        caption="The five terms in the LCOH numerator, and the one that dominates.",
        stages=[
            Stage("Capital recovery", "CAPEX × capital recovery factor\nStack, power "
                                      "electronics, BoP"),
            Stage("Electricity", "Specific energy use × price\n65-85% of production cost"),
            Stage("Fixed O&M", "Annual operations\nIndependent of output"),
            Stage("Stack replacement", "Annualised set-aside\nDriven by degradation rate"),
            Stage("Feedwater", "Treatment to stack purity\nSmall but not zero"),
        ],
        footnote="Output scales as rated power × capacity factor × 8760 ÷ specific energy "
                 "consumption, so cheap intermittent power and high utilisation pull against "
                 "each other.",
    ),
    "degradation mitigation": Diagram(
        title="Where an electrolyser degrades, and what arrests it",
        caption="Three failure paths and the materials answer to each.",
        stages=[
            Stage("Anode catalyst", "Iridium dissolution\nPyrochlore-structured catalysts"),
            Stage("Porous transport layer", "Titanium oxidation\nALD-deposited coatings"),
            Stage("Membrane", "Radical attack on PFSA\nImmobilised radical scavengers"),
        ],
        footnote="The target is beyond 80,000 hours at 2.0-3.0 A/cm² under dynamic load "
                 "cycling, which no single one of these measures reaches alone.",
        sequential=False,
    ),
    "certification": Diagram(
        title="What a green hydrogen certificate has to prove",
        caption="Certification is continuous telemetry, not a post-audit paperwork step.",
        stages=[
            Stage("Renewable intake", "Power source and timing\nGrid coupling accounted"),
            Stage("Electrolyser", "Stack energy per kilogram\nDegradation tracked in service"),
            Stage("Water treatment", "Polishing energy included\nInside the system boundary"),
            Stage("Mass balance", "Metered production\nReconciled against inputs"),
            Stage("Certificate", "Issued against the record\nAuditable end to end"),
        ],
        footnote="India's National Green Hydrogen Mission caps lifecycle carbon intensity at "
                 "2.0 kg CO₂e per kg H₂, averaged over a rolling 12-month window.",
    ),
    "learning curve": Diagram(
        title="Why electrolysers will not repeat the solar cost curve",
        caption="Learning rates come from repeat-unit manufacturing, which a plant is not.",
        stages=[
            Stage("Solar PV", "~24% learning rate\nSolid-state modular product"),
            Stage("Li-ion cells", "Above 20% learning rate\nAutomated repeat-unit lines"),
            Stage("Electrolyser plant", "Electrochemical reactor plus\ndynamic chemical process"),
        ],
        footnote="The levers that remain are current-density intensification, power "
                 "electronics integration, and standardising the water treatment interface — "
                 "not assembly-line volume alone.",
        sequential=False,
    ),
    "pilot projects to commercial": Diagram(
        title="What changes between a megawatt pilot and a gigawatt plant",
        caption="The binding constraint moves off the stack.",
        stages=[
            Stage("Megawatt pilot", "Cell chemistry and stack\nefficiency dominate attention"),
            Stage("Water treatment", "High-recovery duty\nFeedstock at stack purity"),
            Stage("Thermal rejection", "Heat grows with capacity\nAmbient-limited"),
            Stage("Power conditioning", "Dynamic conversion\nRipple and ramp control"),
        ],
        footnote="Announced pipelines convert into operable assets on balance-of-plant "
                 "engineering, which is where utility-scale schedules are won or lost.",
    ),
}


# On this site an unqualified "balance of plant" means the electrolyser's,
# so a key match alone is right for most titles. What it must not do is cross
# into another machine: "Fuel Cell Balance of Plant" got the electrolyser
# figure on 18 Nov 2026, and the pumps/valves/water articles reuse words such
# as "testing and maintenance". A title naming another domain needs a hydrogen
# word as well before an electrolyser figure is used.
HYDROGEN_TERMS = ("electroly", "hydrogen", "pem ", "pem:", "alkaline", "aem ",
                  "soec", "stack", "lcoh", " h2")
OTHER_DOMAIN_TERMS = ("fuel cell", "pump", "valve", "seal", "wastewater",
                      "sewage", "effluent", "slurry", "mining", "food", "pharma",
                      "cooling tower", "boiler", "desalination")

# Keys whose figure is not specific to electrolysers and may match any title.
_DOMAIN_FREE = {"mixed-bed", "electrodeionization"}


def _in_domain(dg: Diagram, key: str, t: str) -> bool:
    """Whether figure `dg` (matched on `key`) belongs on an article titled `t`."""
    if dg.requires:
        return any(term in t for term in dg.requires)
    if key in _DOMAIN_FREE:
        return True
    foreign = any(term in t for term in OTHER_DOMAIN_TERMS)
    return not foreign or any(term in t for term in HYDROGEN_TERMS)


def diagram_for(title: str) -> Optional[Diagram]:
    """Match an article title to a diagram, longest key first.

    Longest-first matters: "mixed-bed" and "electrodeionization" can both
    appear in one title and must not resolve by dict order. A key match is
    not enough on its own: the title must also be in the figure's domain
    (see _in_domain).
    """
    t = " " + (title or "").lower() + " "
    for key in sorted(DIAGRAMS, key=len, reverse=True):
        if key in t and _in_domain(DIAGRAMS[key], key, t):
            return DIAGRAMS[key]
    return None


def render_for_title(title: str, out_path: str) -> Optional[str]:
    """Render the diagram matching `title` to `out_path`, or None if none match."""
    diagram = diagram_for(title)
    if diagram is None:
        return None
    render(diagram).save(out_path, "PNG", optimize=True)
    return out_path


if __name__ == "__main__":
    import sys
    title = " ".join(sys.argv[1:]) or "Electrodeionization (EDI) vs Mixed-Bed Polishing"
    out = render_for_title(title, "diagram_preview.png")
    print(f"wrote {out}" if out else f"no diagram defined for {title!r}")
