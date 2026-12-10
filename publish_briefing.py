#!/usr/bin/env python3
"""Weekly Pumps, Valves and Water Treatment Briefing — one post a week.

Why weekly, and why this shape
------------------------------
AdSense rejected avoltium.in for "low-value content" while the site was
publishing a rewritten news story every day (Oct-Nov 2026); those 67 posts
were moved to Draft. Arun still wants pumps, valves and water treatment news
on the site, so this publishes it in the one form that adds value of its own:

  * one post a week, not one per story;
  * 3-5 items, each with a short summary in our own words, a "why it matters
    for engineers" note, and a link to the publisher's article;
  * every fact must come from the publisher's article text, fetched and kept
    with its URL at the moment of writing (article_source.py). A summary
    carrying a number that is not in its source is dropped, and so is one
    that copies eight or more words in a row from it.

The model returns JSON and this script builds the HTML, so links, publisher
names and dates are never written by the model.

A featured card listing the week's items is drawn by diagrams.py (no stock or
generated photo). The post goes through qc_check like any article; a failure
holds it as a draft.

Run by .github/workflows/publish_briefing.yml (Sundays). Locally:
    python publish_briefing.py --dry-run     # fetch, write, print; publish nothing
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import io
import json
import os
import re
import sys
import urllib.parse
from dataclasses import dataclass

import requests

import article_source
import diagrams
import news_sources
import qc_check
import resilient
import wp_categories

WP_URL = os.environ.get("WP_URL", "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ.get("WP_USERNAME", ""), os.environ.get("WP_APP_PASSWORD", ""))
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

CATEGORIES = [29, 15]          # Pumps & Valves, Water Treatment
MIN_ITEMS, MAX_ITEMS = 3, 5
MAX_AGE_DAYS = 7
SOURCE_CHARS = 3000            # per item, into the prompt
# Same chain as the article generator: the lite models copy source phrases
# far more often, so the stronger ones are tried first.
MODELS = ["gemini-flash-latest", "gemini-3.7-flash", "gemini-pro-latest",
          "gemini-flash-lite-latest", "gemini-2.5-flash-lite"]

# Google News search feeds, global and Indian editions. Google News is used
# because it covers the trade press (Pumps & Systems, Flow Control, Valve
# World, Water World, ET Infra ...) in one place; article_source resolves each
# link to the publisher, so the post credits and links the real source.
_Q = {
    "pumps": '"industrial pumps" OR "pump manufacturer" OR "centrifugal pump" OR '
             '"slurry pump" OR "pumping station" OR "pump company"',
    "valves": '"industrial valves" OR "valve manufacturer" OR "control valve" OR '
              '"valve company" OR "valve automation"',
    "water": '"water treatment plant" OR "desalination plant" OR '
             '"wastewater treatment plant" OR "sewage treatment plant" OR '
             '"zero liquid discharge"',
}
_EDITIONS = [("en-US", "US", "US:en"), ("en-IN", "IN", "IN:en")]



def short_summary(text: str, limit: int = 155) -> str:
    """Summary for lists and search results: whole sentences that fit, else whole words and an ellipsis.

    Never cuts a word in half (a plain [:155] once left a briefing ending "We e").
    """
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    head = text[: limit + 1]
    end = max(head.rfind(". "), head.rfind("? "), head.rfind("! "))
    if end >= 50:
        return head[: end + 1]
    return head[: head.rfind(" ")].rstrip(",;:—–- ") + "…"

def feeds() -> list[tuple[str, str, str]]:
    """(sector, feed name, URL) for every search feed."""
    out = []
    for sector, q in BEAT.queries.items():
        for hl, gl, ceid in _EDITIONS:
            url = ("https://news.google.com/rss/search?" + urllib.parse.urlencode(
                {"q": f"{q} when:{MAX_AGE_DAYS}d", "hl": hl, "gl": gl, "ceid": ceid}))
            out.append((sector, f"Google News — {sector} ({gl})", url))
    if BEAT.key == "pvw":
        out += _trade_press_feeds()
    return out


# Trade press, added 10 Dec 2026 (Arun: "include such news from publications like
# World Pumps, and add products"). Only headlines and links come from here: the
# post is written in Avoltium's own words from the publisher's article, credits
# and links the source, and the copy check below rejects anything too close to it.
# Direct feeds, tested from GitHub Actions on 10 Dec 2026. World Pumps, Pumps &
# Systems, WaterWorld and Water Online refuse automatic reading, so those are
# reached through Google News searches limited to their own sites instead.
_DIRECT_FEEDS = [
    ("valves", "Valve World", "https://www.valve-world.net/rss"),
    ("water", "Water & Wastewater Asia", "https://waterwastewaterasia.com/feed/"),
]
_TRADE_SITES = {
    "pumps": ["worldpumps.com", "pumpsandsystems.com", "pumpindustry.com", "chemengonline.com"],
    "valves": ["valve-world.net", "flowcontrolnetwork.com", "valvemagazine.com"],
    "water": ["waterworld.com", "wateronline.com", "wwdmag.com", "waterbriefing.org",
              "smart-water-magazine.com", "waterwastewaterasia.com"],
}
# New products, the other thing engineers asked for: launches and upgrades.
_PRODUCT_Q = {
    "pumps": '(pump OR pumps) (launches OR unveils OR introduces OR "new range" OR "new series")',
    "valves": '(valve OR valves OR actuator) (launches OR unveils OR introduces OR "new range" OR "new series")',
    "water": '("water treatment" OR membrane OR "reverse osmosis" OR "ion exchange" OR "wastewater") '
             '(launches OR unveils OR introduces OR "new system" OR "new range")',
}


def _trade_press_feeds() -> list[tuple[str, str, str]]:
    out = list(_DIRECT_FEEDS)
    for sector, sites in _TRADE_SITES.items():
        q = " OR ".join(f"site:{d}" for d in sites)
        out.append((sector, f"Google News — {sector} trade press", "https://news.google.com/rss/search?"
                    + urllib.parse.urlencode({"q": f"({q}) when:{MAX_AGE_DAYS}d",
                                              "hl": "en-US", "gl": "US", "ceid": "US:en"})))
    for sector, q in _PRODUCT_Q.items():
        out.append((sector, f"Google News — {sector} new products", "https://news.google.com/rss/search?"
                    + urllib.parse.urlencode({"q": f"{q} when:{MAX_AGE_DAYS}d",
                                              "hl": "en-US", "gl": "US", "ceid": "US:en"})))
    return out


# What makes an item ours, and what makes it noise. Titles only: a headline
# that does not mention the equipment is rarely about it.
_SECTOR_TERMS = {
    "pumps": re.compile(r"\bpump(s|ing)?\b", re.I),
    "valves": re.compile(r"\bvalves?\b", re.I),
    "water": re.compile(r"\b(water|wastewater|sewage|effluent|desalination|"
                        r"STP|ETP|ZLD)\b", re.I),
}
_NOISE = re.compile(
    r"\b(heat pumps?|insulin|breast pump|petrol pump|gas pump|fuel pump|"
    r"pump and dump|pump-and-dump|crypto|bitcoin|meme ?coin|share price|stocks?|"
    r"shares|multibagger|sensex|nifty|target price|dividend|"
    r"heart valve|aortic|mitral|tricuspid|valvular|patient|surgery|cardiac|"
    r"defibrillators?|AED)\b", re.I)
# Industry events worth an engineer's attention score higher than generic
# features and opinion pieces.
_SIGNAL = re.compile(
    r"\b(contract|order|awarded|wins|commission\w*|launch\w*|unveil\w*|"
    r"acquir\w*|acquisition|merger|plant|factory|facility|expan\w*|"
    r"standard|regulation|tender|project|investment|capacity|MLD|MW)\b", re.I)
# Editorial rule (editorial_standards.md §10): the former employer is not named.
_FORBIDDEN = re.compile(r"new\s*trace", re.I)


@dataclass
class Beat:
    """Everything that differs between one weekly briefing and another."""
    key: str
    name: str                 # post title before ": Week to ..."
    categories: list          # IDs and/or slugs (wp_categories)
    queries: dict             # sector -> Google News query
    terms: dict               # sector -> headline must match
    noise: re.Pattern
    signal: re.Pattern
    labels: dict              # sector -> label shown in the post
    focus: str                # what counts as relevant, for the prompt
    note_hint: str            # what the engineer's note is about
    blurb: str                # paragraph under the insight box
    about: str                # closing paragraph
    card_title: str
    intro_default: str
    file_prefix: str
    sector_categories: dict | None = None   # sector -> extra category for posts that carry it
    one_per: re.Pattern | None = None       # at most one story per match (e.g. per company)
    weekday: int = 6                        # scheduled day, Monday=0 … Sunday=6 (see run_day)


PVW = Beat(
    key="pvw",
    name="Pumps, Valves and Water Treatment Briefing",
    categories=CATEGORIES,
    queries=_Q, terms=_SECTOR_TERMS, noise=_NOISE, signal=_SIGNAL,
    labels={"pumps": "Pumps", "valves": "Valves", "water": "Water treatment"},
    focus="not really about pumps, valves or water treatment",
    note_hint="design, selection, procurement, operation or standards",
    blurb="Each week Avoltium picks the pumps, valves and water treatment stories most useful to "
          "practising engineers, summarises them in plain English and adds a short note on what they "
          "mean for design, selection and operation. Follow the source links for the full reports.",
    about="Summaries are written by Avoltium from the publishers' own reports, which are linked "
          "above; figures are as reported by the source. For help with a pump, valve or water "
          "treatment problem of your own, contact Avoltium.",
    card_title="Pumps, Valves & Water Briefing",
    intro_default="This week's stories from across pumps, valves and water treatment.",
    file_prefix="pvw-briefing",
)

# AI news for engineers (Arun, 21 Nov 2026: "include AI news in AI categories").
# Three strands: AI used in industry and engineering, the models and tools
# engineers use, and the rules and standards taking shape.
_AI_WORDS = r"\b(AI|A\.I\.|artificial intelligence|machine learning|LLMs?|language models?|generative|" \
            r"GenAI|chatbot|neural|deep learning|AI model|AI agents?)\b"
AI_BEAT = Beat(
    key="ai",
    weekday=2,
    name="AI News for Engineers",
    categories=["ai-news", 90],
    queries={
        "industry": '"industrial AI" OR "AI in manufacturing" OR "predictive maintenance AI" OR '
                    '"digital twin" OR "generative design" OR "AI for engineering" OR "AI factory automation"',
        "models": '"AI model" OR "language model" OR "open-source model" OR "OpenAI" OR "Google Gemini" OR '
                  '"Anthropic" OR "Mistral AI" OR "Meta Llama" OR "AI agents"',
        "policy": '"AI Act" OR "AI regulation" OR "AI safety institute" OR "AI standard" OR '
                  '"ISO/IEC 42001" OR "NIST AI"',
    },
    terms={
        "industry": re.compile(_AI_WORDS, re.I),
        "models": re.compile(_AI_WORDS + r"|\b(OpenAI|ChatGPT|GPT-\d\w*|Gemini|Anthropic|Claude|Llama|"
                             r"Mistral|Copilot|DeepSeek|Qwen|Grok)\b", re.I),
        "policy": re.compile(_AI_WORDS, re.I),
    },
    noise=re.compile(
        r"\b(stocks?|shares|share price|crypto|bitcoin|meme ?coin|sensex|nifty|target price|dividend|"
        r"multibagger|horoscope|astrology|dating|celebrity|box office|movie|film|song|music video|"
        r"deepfake|nude|porn|lottery|betting|casino|smartphone deal|discount|coupon|price drop)\b", re.I),
    signal=re.compile(
        r"\b(launch\w*|release\w*|unveil\w*|open[- ]source|benchmark|standard|regulation|law|act|"
        r"factory|plant|manufactur\w*|deploy\w*|partnership|engineer\w*|industrial|robot\w*)\b", re.I),
    labels={"industry": "AI in industry", "models": "AI models and tools", "policy": "AI rules and standards"},
    focus="not really about artificial intelligence, or only about stock prices, celebrities or gadgets",
    note_hint="how engineers can use it, its limits, data and safety, or what it changes in engineering work",
    blurb="Each week Avoltium picks the AI news most useful to engineers: AI at work in industry, the "
          "new models and tools, and the rules taking shape. Each story is summarised in plain English "
          "with a short note on what it means for engineering work. Follow the source links for the "
          "full reports.",
    about="Summaries are written by Avoltium from the publishers' own reports, which are linked above; "
          "figures are as reported by the source. To learn to use AI well at work, see Avoltium's free "
          "AI courses, or contact Avoltium for help with an AI project.",
    card_title="AI News for Engineers",
    intro_default="This week's AI news that matters to engineers.",
    file_prefix="ai-news",
)

# Company news from the well-known makers (Arun, 22 Nov 2026: "company news from
# famous valves, pumps, water treatment, electrolyzers companies"). One post a
# week, same rules as the other briefings: own-words summaries from the
# publisher's text, a note for engineers, a link to the source. Headlines must
# name one of these companies; for the electrolyser makers that also sell other
# things (Siemens Energy, Topsoe, Bloom ...) the headline must be about hydrogen.
_PUMP_CO = r"Grundfos|KSB|Sulzer|Flowserve|Xylem|Ebara|Wilo|Kirloskar Brothers|Weir Group|Weir Minerals|Shakti Pumps|WPIL"
_VALVE_CO = r"Emerson|Velan|KITZ|IMI plc|Crane Company|Crane NXT|AVK|Valmet|L&T Valves|Baker Hughes|Curtiss-Wright|Flowserve"
_WATER_CO = r"Veolia|Suez|Ecolab|Kurita|Wabag|VA Tech Wabag|Ion Exchange|Pentair|Thermax|Toray|Xylem|Evoqua"
_H2_CO = r"Nel ASA|Nel Hydrogen|ITM Power|thyssenkrupp nucera|Plug Power|Siemens Energy|John Cockerill|Sunfire|" \
         r"Ohmium|Electric Hydrogen|Enapter|Accelera|Topsoe|Bloom Energy|Stiesdal|Hysata|L&T Electrolysers|Avaada"


def _quoted(names: str) -> str:
    return " OR ".join(f'"{n}"' for n in names.split("|"))


COMPANY_BEAT = Beat(
    key="companies",
    weekday=3,
    name="Company News for Engineers",
    categories=[13, 84],          # Industry News, Deals & Investment
    sector_categories={"pumps": 29, "valves": 29, "water": 15, "electrolysers": 81},
    queries={
        "pumps": _quoted(_PUMP_CO.replace("|Weir Minerals", "").replace("|WPIL", "")) ,
        "valves": "(" + _quoted(_VALVE_CO) + ") valves",
        "water": "(" + _quoted(_WATER_CO) + ") water",
        "electrolysers": "(" + _quoted(_H2_CO) + ") (electrolyser OR electrolyzer OR hydrogen)",
    },
    terms={
        "pumps": re.compile(rf"\b({_PUMP_CO})\b", re.I),
        "valves": re.compile(rf"^(?=.*\b(valves?|flow control|automation|actuat\w*)\b).*\b({_VALVE_CO})\b", re.I),
        "water": re.compile(rf"^(?=.*\b(water|wastewater|desalination|effluent|sewage|membrane|ZLD)\b).*\b({_WATER_CO})\b", re.I),
        "electrolysers": re.compile(rf"^(?=.*\b(hydrogen|electroly\w*|H2|ammonia)\b).*\b({_H2_CO})\b", re.I),
    },
    noise=re.compile(_NOISE.pattern + r"|\b(ONGC|BPCL|price target|stake sale|block deal|insider|"
                     r"short interest|analyst rating|upgrade[sd]?|downgrade[sd]?|buy rating|sell rating|"
                     r"fundamentals|financial results|stock|broker'?s?|shares? (fell|rose|jump\w*|slump\w*)|fell while|investors?|activist|hedge fund|pitches|winners|line replacement|water main|boil water|"
                     r"water rates?|rate (increase|hike)|service interruption|hydrant|streets?)\b", re.I),
    signal=re.compile(
        r"\b(contract|order|awarded|wins|commission\w*|launch\w*|unveil\w*|acquir\w*|acquisition|"
        r"merger|plant|factory|gigafactory|facility|expan\w*|standard|project|investment|capacity|"
        r"partnership|agreement|results|revenue|order intake|India|MW|GW|MLD)\b", re.I),
    labels={"pumps": "Pump makers", "valves": "Valve makers",
            "water": "Water treatment companies", "electrolysers": "Electrolyser makers"},
    focus="not really about the company's pumps, valves, water treatment or electrolyser business, "
          "or only about its share price",
    note_hint="what it changes for engineers who specify, buy or run this kind of equipment: technology "
              "direction, supply and lead times, local manufacturing or standards",
    blurb="Each week Avoltium picks news from the well-known makers of pumps, valves, water treatment "
          "plant and electrolysers: orders, new products, new factories and deals. Each story is "
          "summarised in plain English with a short note on what it means for engineers who specify, "
          "buy or run the equipment. Follow the source links for the full reports.",
    about="Summaries are written by Avoltium from the publishers' own reports, which are linked above; "
          "figures are as reported by the source. Avoltium is independent and is not paid by any company "
          "named here. Company names are used only to identify the news.",
    card_title="Company News for Engineers",
    intro_default="This week's news from the makers of pumps, valves, water treatment plant and electrolysers.",
    file_prefix="company-news",
    one_per=re.compile(rf"\b({_PUMP_CO}|{_VALVE_CO}|{_WATER_CO}|{_H2_CO})\b", re.I),
)

BEATS = {"pvw": PVW, "ai": AI_BEAT, "companies": COMPANY_BEAT}
BEAT = PVW


# Trade publications engineers actually read. A story from one of them is worth more than the
# same story from a local newspaper (the 10 Dec dry run picked a Las Vegas council row and an
# Ohio River health advisory over equipment news).
_TRADE_PUBLISHERS = re.compile(
    r"world pumps|pumps\s*(&|and)\s*systems|pump industry|valve world|valve magazine|flow control|"
    r"waterworld|water online|wwd|wastewater digest|water (&|and) wastewater|smart water|"
    r"water technology|water briefing|chemical engineering|process engineering|"
    r"the chemical engineer|international water|desalination", re.I)


@dataclass
class Candidate:
    """A feed item with its sector and, once fetched, the publisher article."""
    item: news_sources.NewsItem
    sector: str
    url: str = ""
    text: str = ""

    def score(self) -> float:
        fresh = -min(self.item.age_hours(), MAX_AGE_DAYS * 24) / (MAX_AGE_DAYS * 24)
        trade = 1.5 if _TRADE_PUBLISHERS.search(self.item.publisher or "") else 0.0
        return (2.0 if BEAT.signal.search(self.item.title) else 0.0) + trade + fresh


def relevant(title: str, sector: str) -> bool:
    """Whether a headline is about our equipment and not a lookalike."""
    return bool(BEAT.terms[sector].search(title)) and not BEAT.noise.search(title) \
        and not _FORBIDDEN.search(title)


def gather(fetch=news_sources.fetch_feed) -> list[Candidate]:
    """Fresh, relevant, de-duplicated candidates, best first."""
    cands, kept_sigs = [], []
    for sector, name, url in feeds():
        for it in fetch(name, url):
            if it.age_hours() > MAX_AGE_DAYS * 24 or not relevant(it.title, sector):
                continue
            sig = news_sources._sig(it.title)
            if news_sources._is_duplicate(sig, kept_sigs):
                continue
            kept_sigs.append(sig)
            cands.append(Candidate(it, sector))
    cands.sort(key=lambda c: c.score(), reverse=True)
    return cands


def recent_source_urls(days: int = 14) -> set[str]:
    """Publisher links already cited by posts of the last two weeks, so the
    company briefing never repeats a story the Sunday briefing carried."""
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    try:
        r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts",
                         params={"after": after, "per_page": 50, "_fields": "content"}, timeout=60)
        return {u.split("#")[0].rstrip("/") for p in r.json()
                for u in re.findall(r'href="(https?://[^"]+)"', p["content"]["rendered"])}
    except Exception:
        return set()


def pick(cands: list[Candidate], resolve=article_source.resolve_google_news,
         fetch_text=article_source.fetch_article_text, want: int = MAX_ITEMS + 3,
         skip_urls: set | None = None) -> list[Candidate]:
    """Resolve and fetch the best candidates until `want` have article text.

    Sector-balanced: one per sector first, then the best of the rest, so a
    week heavy with water contracts still carries a pump or valve story when
    there is one.
    """
    order, seen = [], set()
    for sector in BEAT.queries:
        first = next((c for c in cands if c.sector == sector), None)
        if first:
            order.append(first)
            seen.add(id(first))
    order += [c for c in cands if id(c) not in seen]

    chosen, owners = [], set()
    for c in order:
        if len(chosen) >= want:
            break
        owner = None
        if BEAT.one_per:
            m = BEAT.one_per.search(c.item.title)
            owner = m.group(1).lower().split()[0] if m else None
            if owner in owners:
                continue
        url = resolve(c.item.link)
        if not url or (skip_urls and url.split("#")[0].rstrip("/") in skip_urls):
            continue
        text = fetch_text(url)
        if len(text) < article_source.MIN_ARTICLE_CHARS or _FORBIDDEN.search(text):
            continue
        c.url, c.text = url, text
        chosen.append(c)
        if owner:
            owners.add(owner)
    return chosen


def build_prompt(chosen: list[Candidate]) -> str:
    """The drafting prompt: source texts in, JSON out."""
    blocks = []
    for i, c in enumerate(chosen):
        blocks.append(
            f"### ITEM {i}\nSector: {c.sector}\nHeadline: {c.item.title}\n"
            f"Publisher: {c.item.publisher}\nSource text:\n{c.text[:SOURCE_CHARS]}\n")
    return f"""You are the editor of Avoltium (avoltium.in), an independent engineering and AI consultancy
covering pumps, valves, water treatment, green hydrogen and AI for engineering. Readers are
practising engineers, buyers and students worldwide.

Write this week's "{BEAT.name}" from the source texts below, in plain English with short
sentences.

Return ONLY a JSON object, no code fences, in this shape:
{{"intro": "...", "items": [{{"id": 0, "heading": "...", "summary": "...", "engineer_note": "..."}}]}}

Rules:
1. Write an item for every source below that is useful to engineers, best first; skip only
   items that are marketing fluff, financial-market or investor stories, or {BEAT.focus}.
   (We keep the best {MAX_ITEMS} that pass our checks.)
2. heading: your own words, at most 70 characters. Do not copy the source headline. Any number
   in it follows rule 3.
3. summary: 3 sentences (50-80 words) stating what happened: who, what, where, scale, timing.
   Use ONLY facts in that item's source text. Every number you write must appear in the source
   text, written in digits exactly as the source has it (e.g. 3, 1.5 million, 23rd) — never
   spell numbers out as words. Paraphrase fully; never copy a phrase of 8 or more words; no
   quotation marks.
4. engineer_note: 2 sentences (25-50 words) on what it means for engineers — {BEAT.note_hint}.
   General insight, no new facts and no numbers. Do not speculate about the companies.
5. intro: 1-2 sentences introducing the week's themes. No numbers.
6. Do not name Newtrace. No hype words ("revolutionary", "game-changer"). Plain English.

{chr(10).join(blocks)}"""


_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in _NUM.findall(text)}


def _ngrams(text: str, n: int = 8) -> set[tuple]:
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def _copied(summary: str, source_text: str, n: int = 8) -> set[tuple]:
    """Word runs shared with the source, leaving out runs that are mostly
    figures ("139.59 crore in FY24 to 239.11 crore"): a reported number has to
    be written as the source has it, so those runs are facts, not copied prose."""
    return {g for g in _ngrams(summary, n) & _ngrams(source_text, n)
            if sum(t.isdigit() for t in g) < 2}


# Spelled-out numbers. The first live dry run (18 Nov 2026) wrote "three
# million liters" and "sixty-nine million dollar", which the digit check
# cannot compare with the source — so a number in words is refused outright.
# "one" is left alone: "one of the", "one plant" are ordinary English.
_NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
    r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|"
    r"fifty|sixty|seventy|eighty|ninety|hundred)(?:th|s)?\b"
    r"|\b(third|fifth|eighth|ninth|twelfth|\w+ieth)\b"
    r"|(?<![\d.,] )\b(thousand|million|billion|lakh|crore)\b", re.I)


def _copy_runs(summary: str, source_text: str, n: int = 8) -> list[int]:
    """Lengths, in words, of the runs a summary shares with its source."""
    w = re.findall(r"[a-z0-9]+", summary.lower())
    src = _ngrams(source_text, n)
    hits = [i for i in range(len(w) - n + 1)
            if tuple(w[i:i + n]) in src and sum(t.isdigit() for t in w[i:i + n]) < 2]
    runs, start = [], None
    for k, i in enumerate(hits):
        if start is None:
            start = i
        if k + 1 == len(hits) or hits[k + 1] != i + 1:
            runs.append(i - start + n)
            start = None
    return runs


def _copy_problem(summary: str, source_text: str) -> bool:
    """One short shared run (8-9 words) is allowed: a technical spec such as
    "200 megawatts of proton exchange membrane electrolysis capacity" or an
    event's name often has no other wording. A run of 10+ words, or copied
    runs in two places, means the summary leans on the source's prose."""
    runs = _copy_runs(summary, source_text)
    return any(r >= 10 for r in runs) or len(runs) >= 2


def check_item(entry: dict, source_text: str) -> list[str]:
    """Problems with one drafted item; empty means it may be published."""
    problems = []
    summary = str(entry.get("summary", ""))
    note = str(entry.get("engineer_note", ""))
    heading = str(entry.get("heading", ""))
    if not (summary and note and heading):
        problems.append("missing field")
    src_nums = _numbers(source_text)
    if _NUMBER_WORDS.search(summary + " " + heading + " " + note):
        problems.append("number written in words")
    stray = sorted((_numbers(summary) | _numbers(heading)) - src_nums)
    if stray:
        problems.append(f"numbers not in source: {stray}")
    if _numbers(note) - src_nums:
        problems.append("engineer note adds numbers")
    if _copy_problem(summary, source_text):
        problems.append("copies 8+ words from source")
    if len(heading) > 90:
        problems.append("heading too long")
    if _FORBIDDEN.search(summary + note + heading):
        problems.append("forbidden name")
    if '"' in summary or "“" in summary:
        problems.append("quotation in summary")
    return problems


def copied_phrases(summary: str, source_text: str, n: int = 8) -> list[str]:
    """The word runs a summary shares with its source, for the repair prompt."""
    return sorted({" ".join(g) for g in _copied(summary, source_text, n)})[:6]


def repair_prompt(failed: list[tuple[dict, "Candidate", list[str]]]) -> str:
    """Ask once more for the items that broke a rule, saying exactly what broke."""
    blocks = []
    for entry, c, problems in failed:
        copied = copied_phrases(str(entry.get("summary", "")), c.text)
        blocks.append(
            f"### ITEM {entry.get('id')}\nProblems: {'; '.join(problems)}\n"
            + (f"Word runs copied from the source (do not reuse them): {' | '.join(copied)}\n" if copied else "")
            + f"Your draft: {json.dumps(entry, ensure_ascii=False)}\nSource text:\n{c.text[:SOURCE_CHARS]}\n")
    return f"""These briefing items broke the house rules. Rewrite each one so it passes.

Return ONLY a JSON object, no code fences: {{"items": [{{"id": 0, "heading": "...", "summary": "...", "engineer_note": "..."}}]}}
Keep each item's id.

Rules: heading at most 70 characters, your own words. summary 3 short sentences (50-80 words) using only
facts in the source text; write it as if explaining to a colleague, in your own sentence structure —
never 8 or more words in a row from the source; every number in digits exactly as the source has it;
no quotation marks. engineer_note 2 sentences (25-50 words) on {BEAT.note_hint}; no numbers, no new
facts. Do not name Newtrace.

{chr(10).join(blocks)}"""


def parse_json(text: str) -> dict | None:
    """The JSON object in a model reply, tolerating code fences."""
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def run_day(today: dt.date, weekday: int) -> dt.date:
    """The scheduled day a run belongs to, even when GitHub starts it late.

    GitHub can start a scheduled run hours late. The Sunday 22 Nov 2026
    catch-up began at 00:11 IST on the Monday, so it labelled itself "Week to
    29 November" (a future date), did not recognise Sunday's briefing as the
    same week, and published a second one. A run up to two days after its
    scheduled weekday counts as that weekday's run.
    """
    back = (today.weekday() - weekday) % 7
    return today - dt.timedelta(days=back) if back <= 2 else today


def week_label(today: dt.date) -> str:
    """'22 November 2026' — the Sunday the briefing covers up to."""
    sunday = today + dt.timedelta(days=(6 - today.weekday()) % 7)
    return f"{sunday.day} {sunday.strftime('%B %Y')}"


def build_html(intro: str, items: list[tuple[dict, Candidate]]) -> str:
    """The post body. Every link, publisher name and date comes from the feed, not the model."""
    e = html.escape
    parts = [
        '<div style="background-color: #f8f9fa; border-left: 4px solid #1f6f4a; padding: 15px; '
        f'margin-bottom: 20px;"><strong>Engineering Insight:</strong> {e(intro)}</div>',
        f"<p>{e(BEAT.blurb)}</p>",
    ]
    labels = BEAT.labels
    for entry, c in items:
        date = c.item.published.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
        parts.append(f"<h2>{e(entry['heading'])}</h2>")
        parts.append(f'<p><em>{labels[c.sector]}</em></p>')
        parts.append(f"<p>{e(entry['summary'])}</p>")
        parts.append(f"<p><strong>Why it matters for engineers:</strong> {e(entry['engineer_note'])}</p>")
        parts.append(
            f'<p style="font-size: 0.9em;">Source: <a href="{e(c.url, quote=True)}" '
            f'target="_blank" rel="noopener nofollow">{e(c.item.publisher)}</a>, '
            f"{date.day} {date.strftime('%b %Y')}</p>")
    about = e(BEAT.about).replace(
        "contact Avoltium", f'<a href="{WP_URL}/consulting/">contact Avoltium</a>', 1)
    parts.append(f"<h2>About this briefing</h2><p>{about}</p>")
    return "\n".join(parts)


def card(items: list[tuple[dict, Candidate]], label: str) -> bytes:
    """Featured image: the week's items drawn as a card, no photo needed."""
    labels = BEAT.labels
    fig = diagrams.Diagram(
        title=BEAT.card_title,
        caption=f"Week to {label}: what engineers should know.",
        stages=[diagrams.Stage(labels[c.sector], entry["heading"]) for entry, c in items],
        sequential=False,
        footnote="Summaries by Avoltium from the publishers' reports; sources linked in the article.",
    )
    buf = io.BytesIO()
    diagrams.render(fig).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def upload_card(png: bytes, label: str) -> int | None:
    """Upload the card with alt text; return its media ID."""
    res = resilient.request_with_retry(
        "POST", f"{WP_URL}/wp-json/wp/v2/media", attempts=3, label="wp/media-upload",
        headers={"Content-Type": "image/png",
                 "Content-Disposition": f'attachment; filename="{BEAT.file_prefix}-{label.replace(" ", "-").lower()}.png"'},
        auth=AUTH, data=png, timeout=60)
    if res is None or res.status_code != 201:
        return None
    mid = res.json()["id"]
    alt = f"{BEAT.name} for the week to {label}"
    resilient.request_with_retry(
        "POST", f"{WP_URL}/wp-json/wp/v2/media/{mid}", attempts=3, label="wp/media-alt",
        auth=AUTH, json={"alt_text": alt, "title": alt, "caption": ""}, timeout=30)
    return mid


def already_published(title: str) -> bool:
    """True if a post with this title exists in any status (one briefing per week)."""
    try:
        r = requests.get(f"{WP_URL}/wp-json/wp/v2/posts",
                         params={"search": BEAT.name, "per_page": 20,
                                 "status": "publish,draft,pending,future", "_fields": "title"},
                         auth=AUTH, timeout=30)
        titles = {html.unescape(p["title"]["rendered"]).strip() for p in r.json()}
    except Exception:
        return False
    return title in titles


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="write the briefing, publish nothing")
    ap.add_argument("--beat", choices=sorted(BEATS), default="pvw",
                    help="pvw = pumps, valves and water (Sundays); ai = AI news (Wednesdays); "
                         "companies = company news (Thursdays)")
    args = ap.parse_args(argv)
    global BEAT
    BEAT = BEATS[args.beat]

    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    label = week_label(run_day(today, BEAT.weekday))
    title = f"{BEAT.name}: Week to {label}"
    if not args.dry_run and already_published(title):
        print(f"Already posted: {title!r}. Nothing to do.", flush=True)
        return 0

    cands = gather()
    print(f"{len(cands)} relevant stories in the last {MAX_AGE_DAYS} days.", flush=True)
    chosen = pick(cands, skip_urls=recent_source_urls())
    print(f"{len(chosen)} with publisher text: " + "; ".join(c.item.title[:60] for c in chosen), flush=True)
    if len(chosen) < MIN_ITEMS:
        print(f"Fewer than {MIN_ITEMS} usable stories — no briefing this week.", flush=True)
        return 0

    reply, model = resilient.generate_text(GEMINI_API_KEY, build_prompt(chosen), models=MODELS, attempts_per_model=2, timeout=180)
    data = parse_json(reply)
    if not data or not isinstance(data.get("items"), list):
        print("ERROR: model returned no usable JSON.", flush=True)
        return 1
    print(f"Drafted with {model}.", flush=True)

    items, failed = [], []

    def take(entries, second_try=False):
        for entry in entries:
            try:
                c = chosen[int(entry.get("id"))]
            except (TypeError, ValueError, IndexError):
                continue
            if len(items) == MAX_ITEMS or any(c is kept for _, kept in items):
                continue
            problems = check_item(entry, c.text)
            if problems:
                copied = copied_phrases(str(entry.get("summary", "")), c.text)
                print(f"  {'still ' if second_try else ''}dropped item {entry.get('id')}: {'; '.join(problems)}"
                      + (f" [{' | '.join(copied[:2])}]" if copied else ""), flush=True)
                if not second_try and "forbidden name" not in problems:
                    failed.append((entry, c, problems))
                continue
            items.append((entry, c))

    take(data["items"])
    # One repair pass: a smaller model often copies a phrase or spells a
    # number out; telling it exactly what broke usually fixes it.
    if failed and len(items) < MAX_ITEMS:
        reply2, model2 = resilient.generate_text(GEMINI_API_KEY, repair_prompt(failed), models=MODELS, attempts_per_model=2, timeout=180)
        fixed = parse_json(reply2)
        if fixed and isinstance(fixed.get("items"), list):
            print(f"Repair pass with {model2}.", flush=True)
            take(fixed["items"], second_try=True)
    if len(items) < MIN_ITEMS:
        print(f"Only {len(items)} items passed the source checks — no briefing this week.", flush=True)
        return 0

    intro = str(data.get("intro", "")).strip()
    if _numbers(intro):
        intro = BEAT.intro_default
    body = build_html(intro, items)

    issues = qc_check.check_post(title, body, {"alt_text": f"Briefing for the week to {label}",
                                               "media_details": {"width": 1200, "height": 675}})
    for sev, msg in issues:
        print(f"  QC {sev}: {msg}", flush=True)
    status = "draft" if qc_check.blockers(issues) else "publish"

    try:
        import editorial_provenance
        body += "\n" + editorial_provenance.build_block(
            title=title, reviewer=editorial_provenance.DEFAULT_REVIEWER,
            role=editorial_provenance.DEFAULT_ROLE, reviewed=today.strftime("%d %B %Y"))
    except Exception as exc:
        print(f"WARNING: provenance block not added ({exc}).", flush=True)

    png = card(items, label)
    if args.dry_run:
        with open("briefing_preview.html", "w", encoding="utf-8") as f:
            f.write(f"<h1>{html.escape(title)}</h1>\n{body}")
        with open("briefing_card.png", "wb") as f:
            f.write(png)
        print(f"DRY RUN: would post {title!r} as {status} with {len(items)} items "
              "(briefing_preview.html, briefing_card.png).", flush=True)
        return 0

    media_id = upload_card(png, label)
    # Featured image: a real photo (crops cleanly in the home grid); the
    # headline card goes inside the post, under the intro (Arun, 22 Nov 2026).
    try:
        import briefing_photos
        from backfill_images import session as wp_session
        s = wp_session()
        week = int(today.strftime("%V"))
        photo_id = briefing_photos.photo_media(s, BEAT.key, week, label)
        if photo_id and media_id:
            card_url = s.get(f"{WP_URL}/wp-json/wp/v2/media/{media_id}", params={"_fields": "source_url"},
                             timeout=60).json().get("source_url", "")
            if card_url:
                body = briefing_photos.with_card(body, card_url, f"{BEAT.name} for the week to {label}")
            media_id = photo_id
    except Exception as exc:
        print(f"WARNING: no photo for the briefing ({exc}); the card stays the featured image.", flush=True)
    excerpt = short_summary(html.unescape(re.sub(r"<[^>]+>", "", intro)))
    cats = list(BEAT.categories)
    for _, c in items:
        extra = (BEAT.sector_categories or {}).get(c.sector)
        if extra is not None and extra not in cats:
            cats.append(extra)
    payload = {"title": title, "content": body, "status": status,
               "categories": wp_categories.resolve(cats, WP_URL, AUTH), "excerpt": excerpt}
    if media_id:
        payload["featured_media"] = media_id
    res = resilient.request_with_retry("POST", f"{WP_URL}/wp-json/wp/v2/posts", attempts=3,
                                       label="wp/publish", auth=AUTH, json=payload, timeout=60)
    if res is None or res.status_code != 201:
        print(f"ERROR: publish failed — {res.status_code if res is not None else 'no response'}", flush=True)
        return 1
    print(f"SUCCESS: {title!r} saved as {status} (Post ID {res.json()['id']}).", flush=True)
    return 1 if status == "draft" else 0


if __name__ == "__main__":
    sys.exit(main())
