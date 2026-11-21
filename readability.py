"""How easy an article is to read, measured, and a guarded plain-English rewrite.

Why this exists
---------------
Arun asked (21 Nov 2026) for Avoltium's articles to be much simpler to read
and understand. Measured on the live site that day, the three newest guides
scored 7-27 on the Flesch Reading Ease scale (0-30 is "very difficult",
graduate level), averaged 21-24 words a sentence, and a third of their
sentences ran past 25 words, with phrases like "among the myriad chemical
parameters" and the search phrase dropped in lower case mid-sentence
("a rigorous npsh calculation").

Two layers fix that. build_gemini_prompt now asks for plain English up front.
This module then measures the draft, and when it is still hard to read, asks
the model for a plain-English edit — and only accepts the edit if it kept
every number, every table and every section. A rewrite that drops a figure
or adds one is worse than a long sentence, so it is thrown away.

The scores are rough by design (syllables are counted by vowel groups), but
they are consistent, which is what a before/after comparison needs.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Targets for a technical guide. Plain English for a general audience is
# Flesch 60+; engineering vocabulary (impeller, electrolyser, tolerance) costs
# syllables that no rewrite can remove, so 45 is the realistic floor here.
TARGET_FRE = 45.0
TARGET_AVG_SENTENCE = 18.0
TARGET_PCT_LONG = 12.0          # % of sentences over LONG_SENTENCE words
LONG_SENTENCE = 25

# Words that make a page read as machine-written or padded. The prompt bans
# them; the measurement counts what slipped through.
FILLER = [
    "delve", "delves", "delving", "myriad", "plethora", "tapestry", "realm",
    "landscape", "paramount", "pivotal", "utilize", "utilise", "utilization",
    "leverage", "leveraging", "seamless", "seamlessly", "embark", "unlock",
    "unleash", "game-changer", "game changer", "cutting-edge", "state-of-the-art",
    "in today's", "fast-paced", "it is important to note", "it's important to note",
    "it is worth noting", "in conclusion", "furthermore", "moreover", "henceforth",
    "aforementioned", "a testament to", "navigate the complexities",
    "ever-evolving", "ever-changing", "meticulous", "meticulously", "underscore",
    "underscores", "multifaceted", "commence", "endeavour", "endeavor",
]

_NON_TEXT = re.compile(r"<(script|style|table|figure)\b.*?</\1\s*>", re.I | re.S)
_HEADING = re.compile(r"<h[1-6]\b[^>]*>.*?</h[1-6]\s*>", re.I | re.S)
_PROVENANCE = re.compile(r"<!-- avoltium:provenance -->.*", re.S)
_TAG = re.compile(r"<[^>]+>")
_ENTITY = re.compile(r"&(#\d+|#x[0-9a-f]+|[a-z]+);", re.I)
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])")
_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


@dataclass
class Stats:
    words: int = 0
    sentences: int = 0
    avg_sentence: float = 0.0
    pct_long: float = 0.0
    fre: float = 0.0
    filler: list = field(default_factory=list)

    def easy_enough(self) -> bool:
        """True when the text meets every target; False means rewrite it."""
        return (self.fre >= TARGET_FRE and self.avg_sentence <= TARGET_AVG_SENTENCE
                and self.pct_long <= TARGET_PCT_LONG and len(self.filler) <= 2)

    def line(self) -> str:
        """One log line: the numbers a reader of the run log needs."""
        return (f"reading ease {self.fre:.0f}, {self.avg_sentence:.1f} words/sentence, "
                f"{self.pct_long:.0f}% over {LONG_SENTENCE} words, {self.words} words"
                + (f", filler: {', '.join(self.filler[:5])}" if self.filler else ""))


def prose(html: str) -> str:
    """The running text a reader reads: no tables, figures, headings or byline block.

    List items are kept, each ending a sentence, because bullet points are
    read as sentences.
    """
    html = _PROVENANCE.sub(" ", html or "")
    html = _NON_TEXT.sub(" ", html)
    html = _HEADING.sub(" ", html)
    html = re.sub(r"</li\s*>", ". ", html, flags=re.I)
    html = re.sub(r"</(p|div|blockquote)\s*>", " \n ", html, flags=re.I)
    text = _ENTITY.sub(" ", _TAG.sub(" ", html))
    text = re.sub(r"\.\s*\.", ".", text)
    return re.sub(r"\s+", " ", text).strip()


def syllables(word: str) -> int:
    """Approximate syllable count (vowel groups, silent final e dropped)."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|[^laeiouy]ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def measure(html: str) -> Stats:
    """Readability numbers for an article body."""
    text = prose(html)
    sents = [s for s in _SENT_SPLIT.split(text) if len(_WORD.findall(s)) >= 3]
    words = _WORD.findall(text)
    if not sents or not words:
        return Stats()
    lengths = [len(_WORD.findall(s)) for s in sents]
    syl = sum(syllables(w) for w in words)
    asl = len(words) / len(sents)
    asw = syl / len(words)
    low = text.lower()
    hits = [f for f in FILLER if re.search(rf"(?<![\w-]){re.escape(f)}(?![\w-])", low)]
    return Stats(
        words=len(words),
        sentences=len(sents),
        avg_sentence=asl,
        pct_long=100.0 * sum(1 for n in lengths if n > LONG_SENTENCE) / len(sents),
        fre=206.835 - 1.015 * asl - 84.6 * asw,
        filler=hits,
    )


# ── The guarded plain-English edit ──────────────────────────────────────────

def numbers(html: str) -> list[str]:
    """Every number in the visible text, tables included, as written (sorted, with repeats)."""
    text = _ENTITY.sub(" ", _TAG.sub(" ", _PROVENANCE.sub(" ", html or "")))
    return sorted(n.replace(",", "").rstrip(".") for n in _NUM.findall(text))


def _count(tag: str, html: str) -> int:
    return len(re.findall(rf"<{tag}[\s>]", html or "", re.I))


def simplify_prompt(html: str) -> str:
    """Ask for a plain-English edit of a finished article, facts untouched."""
    return f"""You are a senior engineering editor. Edit the HTML article below so that a
final-year engineering student or an equipment buyer can follow it on the first read.
It is already technically right: your job is the writing only.

DO:
- Split long sentences. Aim for 12-18 words a sentence; none over 25.
- One idea per paragraph, 2-4 sentences each. Use "you" and the active voice.
- Swap fancy words for plain ones (use, not utilise; many, not myriad; check, not verify
  where both work). Explain a technical term in a few plain words the first time it appears.
- Keep the friendly, direct tone of an experienced engineer talking to a colleague.

DO NOT:
- Do not change, add, round or remove ANY number, unit, standard number, formula or table.
  Every number in the original must appear in your version exactly as written, and you must
  not introduce any number that is not in the original.
- Do not remove or rename sections: keep every <h2> and <h3> heading, every <table>, every
  list, the Engineering Insight box and the FAQ, in the same order.
- Do not add new facts, examples, claims, links or sections. Do not add a summary at the end.
- Do not use these words: {", ".join(FILLER[:24])}.
- Output raw HTML only, no code fences, no <h1>, no <style>, no LaTeX. Keep all inline styles.

ARTICLE:
{html}"""


def accept_rewrite(original: str, rewrite: str | None) -> tuple[bool, str]:
    """Whether a plain-English edit may replace the original, and why not if not."""
    if not rewrite or len(rewrite) < 0.6 * len(original):
        return False, "rewrite missing or truncated"
    if "```" in rewrite or re.search(r"<style", rewrite, re.I):
        return False, "rewrite has code fences or <style>"
    # Same set of numbers both ways. Not the same count: splitting a sentence
    # in two can fairly repeat "80 °C"; losing it or inventing "85 °C" cannot.
    orig, new = set(numbers(original)), set(numbers(rewrite))
    if orig != new:
        return False, f"numbers changed (lost {sorted(orig - new)[:6]}, added {sorted(new - orig)[:6]})"
    for tag in ("h2", "h3", "table", "ul", "ol"):
        if _count(tag, original) != _count(tag, rewrite):
            return False, f"<{tag}> count changed {_count(tag, original)} -> {_count(tag, rewrite)}"
    if "Engineering Insight" in original and "Engineering Insight" not in rewrite:
        return False, "Engineering Insight box lost"
    before, after = measure(original), measure(rewrite)
    if after.words < 0.75 * before.words:
        return False, f"too much cut ({before.words} -> {after.words} words)"
    if not (after.fre > before.fre and after.avg_sentence < before.avg_sentence):
        return False, f"not easier to read ({before.line()} -> {after.line()})"
    return True, f"{before.line()} -> {after.line()}"
