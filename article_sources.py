#!/usr/bin/env python3
"""Standards, references and trade-press news for an article.

Arun (21 Nov 2026): articles should carry "the standards used, the
references ... the competing benchmarks and the articles in hydrogen news
publications, pump news, valves news, AI news". Three things come from here:

  * Standards used — every standard the article names that is in STANDARDS,
    shown with its full title and the body that publishes it. Only codes in
    this list are shown, so a standard the model invented is never promoted
    to a "Standards used" line; qc_check flags it instead (unknown_standards).
  * In the news — recent headlines on the article's subject from the trade
    press of its sector (H2 View, Hydrogen Insight, Pumps & Systems, Valve
    World, MIT Technology Review ...), found through Google News and linked
    to the publisher's own page. The headlines also go into the drafting
    prompt, so the article can say what is happening now.
  * The benchmark table and per-figure sources are prompt rules
    (prompt_rules); the links under "References and further reading" are the
    checked library in editorial_provenance.

Every standards-body link below was fetched on 21 Nov 2026 and answered with
its own standards page. MSS's site did not answer, so MSS standards are named
without a link rather than linked blind.
"""
from __future__ import annotations

import datetime as dt
import html
import re
import urllib.parse
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional

# ── Standards ────────────────────────────────────────────────────────────────

BODIES = {
    "ISO": ("ISO", "https://www.iso.org/standards.html"),
    "IEC": ("IEC", "https://webstore.iec.ch/en"),
    "API": ("American Petroleum Institute", "https://www.api.org/products-and-services/standards"),
    "ASME": ("ASME", "https://www.asme.org/codes-standards"),
    "HI": ("Hydraulic Institute", "https://www.pumps.org/standards/"),
    "MSS": ("MSS", ""),
    "CEN": ("CEN-CENELEC", "https://www.cencenelec.eu/european-standardization/european-standards/"),
    "NFPA": ("NFPA", "https://www.nfpa.org/codes-and-standards"),
    "SAE": ("SAE International", "https://www.sae.org/"),
    "ASTM": ("ASTM International", "https://www.astm.org/products-services/standards-and-publications.html"),
    "FCI": ("Fluid Controls Institute", "https://www.fluidcontrolsinstitute.org/"),
    "EU-AI": ("EUR-Lex", "https://eur-lex.europa.eu/eli/reg/2024/1689/oj"),
    "EU-PED": ("EUR-Lex", "https://eur-lex.europa.eu/eli/dir/2014/68/oj"),
}


@dataclass(frozen=True)
class Standard:
    code: str                 # as displayed
    title: str
    body: str                 # key into BODIES
    tags: tuple               # sectors it belongs to (for the prompt list)
    aliases: tuple = ()       # other ways the article may write it
    series: bool = False      # matches "IEC 62282-2-100" etc.

    @property
    def publisher(self) -> str:
        return BODIES[self.body][0]

    @property
    def url(self) -> str:
        return BODIES[self.body][1]


S = Standard
STANDARDS: List[Standard] = [
    # Hydrogen
    S("ISO 22734", "Hydrogen generators using water electrolysis — Industrial, commercial and residential applications", "ISO", ("hydrogen",)),
    S("ISO 14687", "Hydrogen fuel quality — Product specification", "ISO", ("hydrogen",)),
    S("ISO 19880-1", "Gaseous hydrogen — Fuelling stations — Part 1: General requirements", "ISO", ("hydrogen",)),
    S("ISO 15916", "Basic considerations for the safety of hydrogen systems", "ISO", ("hydrogen",)),
    S("IEC 62282", "Fuel cell technologies (series)", "IEC", ("hydrogen",), series=True),
    S("NFPA 2", "Hydrogen Technologies Code", "NFPA", ("hydrogen",)),
    S("SAE J2601", "Fueling Protocols for Light Duty Gaseous Hydrogen Surface Vehicles", "SAE", ("hydrogen",)),
    S("ASME B31.12", "Hydrogen Piping and Pipelines", "ASME", ("hydrogen", "mech")),
    # Pumps
    S("API 610", "Centrifugal Pumps for Petroleum, Petrochemical and Natural Gas Industries", "API", ("pumps",), ("ISO 13709",)),
    S("API 674", "Positive Displacement Pumps — Reciprocating", "API", ("pumps",)),
    S("API 675", "Positive Displacement Pumps — Controlled Volume", "API", ("pumps",)),
    S("API 676", "Positive Displacement Pumps — Rotary", "API", ("pumps",)),
    S("API 682", "Pumps — Shaft Sealing Systems for Centrifugal and Rotary Pumps", "API", ("pumps",)),
    S("API 686", "Machinery Installation and Installation Design", "API", ("pumps", "mech")),
    S("ASME B73.1", "Specification for Horizontal End Suction Centrifugal Pumps for Chemical Process", "ASME", ("pumps",)),
    S("ISO 5199", "Technical specifications for centrifugal pumps — Class II", "ISO", ("pumps",)),
    S("ISO 9906", "Rotodynamic pumps — Hydraulic performance acceptance tests — Grades 1, 2 and 3", "ISO", ("pumps", "testing")),
    S("ANSI/HI 9.6.1", "Rotodynamic Pumps — Guideline for NPSH Margin", "HI", ("pumps",), ("HI 9.6.1",)),
    S("ANSI/HI 9.6.3", "Rotodynamic Pumps — Guideline for Operating Regions", "HI", ("pumps",), ("HI 9.6.3",)),
    S("ANSI/HI 9.6.4", "Rotodynamic Pumps for Vibration Measurements and Allowable Values", "HI", ("pumps", "testing"), ("HI 9.6.4",)),
    S("ANSI/HI 14.6", "Rotodynamic Pumps for Hydraulic Performance Acceptance Tests", "HI", ("pumps", "testing"), ("HI 14.6",)),
    S("ANSI/HI 9.8", "Rotodynamic Pumps for Pump Intake Design", "HI", ("pumps",), ("HI 9.8",)),
    # Valves
    S("API 6D", "Specification for Pipeline and Piping Valves", "API", ("valves",)),
    S("API 598", "Valve Inspection and Testing", "API", ("valves", "testing")),
    S("API 600", "Steel Gate Valves — Flanged and Butt-welding Ends, Bolted Bonnets", "API", ("valves",)),
    S("API 602", "Gate, Globe and Check Valves for Sizes DN 100 (NPS 4) and Smaller", "API", ("valves",)),
    S("API 607", "Fire Test for Quarter-turn Valves and Valves Equipped with Nonmetallic Seats", "API", ("valves", "testing")),
    S("API 608", "Metal Ball Valves — Flanged, Threaded and Welding Ends", "API", ("valves",)),
    S("API 609", "Butterfly Valves: Double-flanged, Lug- and Wafer-type", "API", ("valves",)),
    S("API 6FA", "Specification for Fire Test for Valves", "API", ("valves", "testing")),
    S("API 622", "Type Testing of Process Valve Packing for Fugitive Emissions", "API", ("valves", "emissions")),
    S("API 624", "Type Testing of Rising Stem Valves Equipped with Graphite Packing for Fugitive Emissions", "API", ("valves", "emissions")),
    S("API 641", "Type Testing of Quarter-turn Valves for Fugitive Emissions", "API", ("valves", "emissions")),
    S("API 520", "Sizing, Selection and Installation of Pressure-relieving Devices", "API", ("valves",)),
    S("API 521", "Pressure-relieving and Depressuring Systems", "API", ("valves",)),
    S("API 526", "Flanged Steel Pressure-relief Valves", "API", ("valves",)),
    S("ASME B16.34", "Valves — Flanged, Threaded and Welding End", "ASME", ("valves",)),
    S("ASME B16.10", "Face-to-Face and End-to-End Dimensions of Valves", "ASME", ("valves",)),
    S("ASME B16.5", "Pipe Flanges and Flanged Fittings: NPS 1/2 Through NPS 24", "ASME", ("valves", "mech")),
    S("ANSI/FCI 70-2", "Control Valve Seat Leakage", "FCI", ("valves", "testing"), ("FCI 70-2",)),
    S("IEC 60534", "Industrial-process control valves (series)", "IEC", ("valves",), series=True),
    S("ISO 5208", "Industrial valves — Pressure testing of metallic valves", "ISO", ("valves", "testing")),
    S("ISO 15848-1", "Industrial valves — Measurement, test and qualification procedures for fugitive emissions — Part 1: Classification system and qualification procedures for type testing of valves", "ISO", ("valves", "emissions"), ("ISO 15848",)),
    S("EN 13555", "Flanges and their joints — Gasket parameters and test procedures relevant to the design rules for gasketed circular flange connections", "CEN", ("mech", "valves")),
    S("EN 12266-1", "Industrial valves — Testing of metallic valves — Part 1: Pressure tests, test procedures and acceptance criteria", "CEN", ("valves", "testing")),
    S("MSS SP-61", "Pressure Testing of Valves", "MSS", ("valves", "testing")),
    # Castings, inspection, materials
    S("MSS SP-55", "Quality Standard for Steel Castings — Visual Method for Evaluation of Surface Irregularities", "MSS", ("mech", "testing")),
    S("MSS SP-53", "Quality Standard for Steel Castings and Forgings — Magnetic Particle Examination Method", "MSS", ("mech", "testing")),
    S("MSS SP-54", "Quality Standard for Steel Castings — Radiographic Examination Method", "MSS", ("mech", "testing")),
    S("MSS SP-93", "Quality Standard for Steel Castings and Forgings — Liquid Penetrant Examination Method", "MSS", ("mech", "testing")),
    S("MSS SP-94", "Quality Standard for Ferritic and Martensitic Steel Castings — Ultrasonic Examination Method", "MSS", ("mech", "testing")),
    S("ASTM A216", "Steel Castings, Carbon, Suitable for Fusion Welding, for High-Temperature Service", "ASTM", ("mech",)),
    S("ASTM A351", "Castings, Austenitic, for Pressure-Containing Parts", "ASTM", ("mech",)),
    S("ASTM A105", "Carbon Steel Forgings for Piping Applications", "ASTM", ("mech",)),
    S("NACE MR0175", "Materials for use in H2S-containing environments in oil and gas production", "ISO", ("mech",), ("ISO 15156",)),
    S("EN 10204", "Metallic products — Types of inspection documents", "CEN", ("mech", "supply")),
    # Mechanical design and manufacturing
    S("ASME Y14.5", "Dimensioning and Tolerancing", "ASME", ("mech",)),
    S("ISO 1101", "Geometrical product specifications (GPS) — Geometrical tolerancing", "ISO", ("mech",)),
    S("ISO 2768", "General tolerances", "ISO", ("mech",), ("ISO 2768-1",)),
    S("ASME B31.3", "Process Piping", "ASME", ("mech", "hydrogen")),
    S("ASME BPVC Section VIII", "Boiler and Pressure Vessel Code — Rules for Construction of Pressure Vessels", "ASME", ("mech",), ("ASME Section VIII",)),
    S("ASME BPVC Section IX", "Boiler and Pressure Vessel Code — Welding, Brazing and Fusing Qualifications", "ASME", ("mech",), ("ASME Section IX",)),
    S("ISO 20816-1", "Mechanical vibration — Measurement and evaluation of machine vibration — Part 1: General guidelines", "ISO", ("mech", "pumps", "testing")),
    S("ISO 21940-11", "Mechanical vibration — Rotor balancing — Part 11: Procedures and tolerances for rotors with rigid behaviour", "ISO", ("mech", "pumps")),
    S("IEC 60812", "Failure modes and effects analysis (FMEA and FMECA)", "IEC", ("mech",)),
    S("ISO 9001", "Quality management systems — Requirements", "ISO", ("mech", "supply")),
    S("ISO 28000", "Security and resilience — Security management systems — Requirements", "ISO", ("supply",)),
    S("PED 2014/68/EU", "Pressure Equipment Directive", "EU-PED", ("mech", "valves"), ("Directive 2014/68/EU",)),
    # Safety and automation
    S("IEC 60079", "Explosive atmospheres (series)", "IEC", ("hydrogen", "safety"), series=True),
    S("IEC 61511", "Functional safety — Safety instrumented systems for the process industry sector", "IEC", ("safety", "valves")),
    S("IEC 61508", "Functional safety of electrical/electronic/programmable electronic safety-related systems", "IEC", ("safety",)),
    S("IEC 62443", "Security for industrial automation and control systems (series)", "IEC", ("safety", "ai"), series=True),
    # AI
    S("ISO/IEC 42001", "Information technology — Artificial intelligence — Management system", "ISO", ("ai",)),
    S("ISO/IEC 23894", "Information technology — Artificial intelligence — Guidance on risk management", "ISO", ("ai",)),
    S("ISO/IEC 22989", "Information technology — Artificial intelligence — Artificial intelligence concepts and terminology", "ISO", ("ai",)),
    S("EU AI Act", "Regulation (EU) 2024/1689 laying down harmonised rules on artificial intelligence", "EU-AI", ("ai",), ("Regulation (EU) 2024/1689",)),
]


def _pattern(code: str, series: bool) -> str:
    esc = r"\s*".join(re.escape(part) for part in code.split(" "))
    esc = esc.replace(r"\-", r"\s*-\s*")
    tail = r"(?:\s*-\s*\d+)*" if series else ""
    # Not followed by another digit or a ".digit"/"-digit": API 61 ≠ API 610,
    # ISO 15848-1 ≠ ISO 15848-2, ASME B16.5 ≠ ASME B16.54.
    # An edition year may follow: ASME B16.34-2020, ISO 22734:2019.
    year = r"(?:\s*[-:]\s*(?:19|20)\d{2}(?!\d))?"
    return rf"(?<![\w/]){esc}{tail}{year}(?![\d])(?!\.\d)(?!\s*-\s*\d)"


_MATCHERS = [(st, re.compile("|".join(_pattern(c, st.series) for c in (st.code,) + st.aliases), re.I))
             for st in STANDARDS]


def _text(body: str) -> str:
    """Article text without tags, entities decoded, and without our own
    provenance block (which lists standards and would count itself)."""
    body = re.sub(r"<!-- avoltium:provenance -->.*?<!-- /avoltium:provenance -->", " ", body, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", body or ""))


def standards_in(body: str) -> List[Standard]:
    """Known standards the article names, in the order it first names them."""
    text = _text(body)
    hits = []
    for st, rx in _MATCHERS:
        m = rx.search(text)
        if m:
            hits.append((m.start(), st))
    hits.sort(key=lambda t: t[0])
    return [st for _, st in hits]


# A standard-looking reference: body prefix, then a number.
_ANY_STANDARD = re.compile(
    r"(?<![\w/])(ISO/IEC|ISO|IEC|API|ASME|ASTM|EN|NFPA|SAE|ANSI/HI|HI|MSS\s*SP|ANSI/FCI|NACE)"
    r"[\s-]*(?:RP\s*)?([A-Z]?\d[\dA-Z.]*(?:-\d+)*)", re.I)


def unknown_standards(body: str) -> List[str]:
    """Standard codes the article names that are not in STANDARDS.

    Not necessarily wrong — the list is not every standard there is — but
    each is one a person should check exists before the article goes out.
    """
    text = _text(body)
    known = [rx for _, rx in _MATCHERS]
    out = []
    for m in _ANY_STANDARD.finditer(text):
        ref = re.sub(r"\s+", " ", m.group(0)).strip().rstrip(".")
        if m.group(1).upper() in ("EN", "HI") and not re.search(r"\d{3}", m.group(2)):
            continue   # "EN 1" or "HI 9" in ordinary text is noise
        if any(rx.search(ref) for rx in known):
            continue
        if ref.upper() not in (o.upper() for o in out):
            out.append(ref)
    return out


def standards_for(sector: str) -> List[Standard]:
    """Standards the prompt offers for an article in this sector."""
    want = {sector} | ({"mech", "testing"} if sector in ("manufacturing", "testing") else set())
    if sector in ("pumps", "valves"):
        want |= {"testing", "emissions"} if sector == "valves" else {"testing"}
    if sector == "emissions":
        want |= {"valves"}
    return [st for st in STANDARDS if want & set(st.tags)]


def standards_html(found: Iterable[Standard]) -> str:
    items = []
    for st in found:
        pub = html.escape(st.publisher)
        who = (f'<a href="{html.escape(st.url)}" rel="nofollow noopener" target="_blank">{pub}</a>'
               if st.url else pub)
        items.append(f"<li><strong>{html.escape(st.code)}</strong> — {html.escape(st.title)} ({who})</li>")
    if not items:
        return ""
    return ('<h3>Standards used in this article</h3>'
            '<p class="av-fr-note">Titles as published; check the current edition before you design or buy to one.</p>'
            f'<ul class="av-standards">{"".join(items)}</ul>')


# ── Trade-press news ─────────────────────────────────────────────────────────

# The trade press for each sector. Google News restricts a search to these with
# site: filters; the publisher's name and link come from the feed itself.
PUBLICATIONS = {
    "hydrogen": ["h2-view.com", "hydrogeninsight.com", "fuelcellsworks.com",
                 "hydrogenfuelnews.com", "rechargenews.com", "energy.economictimes.indiatimes.com"],
    "pumps": ["pumpsandsystems.com", "worldpumps.com", "flowcontrolnetwork.com",
              "processingmagazine.com", "pumpindustry.com.au"],
    "valves": ["valve-world.net", "valvemagazine.com", "flowcontrolnetwork.com",
               "processingmagazine.com"],
    "water": ["waterworld.com", "smartwatermagazine.com", "wwdmag.com",
              "waterworld.com", "infra.economictimes.indiatimes.com"],
    "ai": ["technologyreview.com", "venturebeat.com", "theverge.com", "techcrunch.com",
           "artificialintelligence-news.com", "spectrum.ieee.org"],
    "manufacturing": ["themanufacturer.com", "manufacturingdive.com", "assemblymag.com",
                      "qualitymag.com", "spectrum.ieee.org"],
    "supply": ["supplychaindive.com", "supplychainbrain.com", "manufacturingdive.com"],
}
PUBLICATIONS["testing"] = PUBLICATIONS["manufacturing"]
PUBLICATIONS["emissions"] = PUBLICATIONS["valves"]

# Broad subject for each sector, used when the article's own subject has no news.
SECTOR_TERMS = {
    "hydrogen": ["electrolyser", "green hydrogen"],
    "pumps": ["pump"],
    "valves": ["valve"],
    "water": ["water treatment"],
    "ai": ["AI engineering", "artificial intelligence"],
    "manufacturing": ["manufacturing"],
    "testing": ["quality inspection"],
    "emissions": ["fugitive emissions", "valve"],
    "supply": ["supply chain"],
}

NEWS_MAX_AGE_DAYS = 180
_NOISE = re.compile(r"\b(heat pumps?|insulin|breast pump|petrol pump|gas pump|fuel pump|"
                    r"pump and dump|crypto|bitcoin|share price|stocks?|shares|sensex|nifty|"
                    r"target price|dividend|heart valve|aortic|mitral|patient|surgery|"
                    r"webinar|podcast|sponsored)\b", re.I)
_FORBIDDEN = re.compile(r"new\s*trace", re.I)   # editorial_standards.md §10


def sector_for(title: str, cluster: str = "") -> str:
    """Which trade press an article belongs with."""
    t = title.lower()
    if cluster in ("ai", "course") or re.search(r"\b(ai|llms?|machine learning|prompt|language model)\b", t):
        return "ai"
    if re.search(r"emission|fugitive|ldar|helium leak", t):
        return "emissions"
    if re.search(r"valve|actuator|positioner|packing|seat leakage", t):
        return "valves"
    if re.search(r"pump|npsh|impeller|cavitation|mechanical seal", t):
        return "pumps"
    if re.search(r"incoterm|supplier|vendor|lead time|spare|procure|supply chain|logistic", t):
        return "supply"
    if re.search(r"test|inspection|ndt|hydrostatic|fat\b|quality", t):
        return "testing"
    if cluster == "hydrogen" or re.search(r"hydrogen|electroly|fuel cell|ammonia|\bpem\b|\baem\b", t):
        return "hydrogen"
    if re.search(r"water|desalination|effluent|sewage|reverse osmosis", t):
        return "water"
    return "manufacturing"


@dataclass
class NewsLink:
    title: str
    url: str
    publisher: str
    published: dt.datetime

    def date(self) -> str:
        return self.published.strftime("%d %b %Y").lstrip("0")


def _feed_url(term: str, sites: List[str], days: int) -> str:
    q = f"{term} (" + " OR ".join(f"site:{s}" for s in dict.fromkeys(sites)) + f") when:{days}d"
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"})


def _keywords(text: str) -> set:
    import image_sourcing
    return image_sourcing.keywords(text)


def news_for(title: str, terms: Iterable[str], sector: str, n: int = 4,
             fetch: Optional[Callable] = None, resolve: Optional[Callable] = None) -> List[NewsLink]:
    """Up to `n` recent trade-press headlines about this article's subject.

    Tries the article's own subject terms first, then the sector's broad
    terms. A headline must share a content word with the term searched, and
    is linked only once Google's redirect resolves to the publisher's page —
    an unresolved news.google.com link is dropped rather than published.
    """
    if fetch is None:
        import news_sources
        fetch = news_sources.fetch_feed
    if resolve is None:
        import article_source
        resolve = article_source.resolve_google_news
    sites = PUBLICATIONS.get(sector, PUBLICATIONS["manufacturing"])
    out: List[NewsLink] = []
    seen = set()
    for term in list(dict.fromkeys([t for t in terms if t] + SECTOR_TERMS.get(sector, []))):
        if len(out) >= n:
            break
        want = _keywords(term)
        items = fetch(f"Trade press — {sector}", _feed_url(term, sites, NEWS_MAX_AGE_DAYS))
        items = sorted(items, key=lambda it: it.published, reverse=True)
        for it in items:
            if len(out) >= n:
                break
            key = re.sub(r"[^a-z0-9]+", "", it.title.lower())[:50]
            if key in seen or _NOISE.search(it.title) or _FORBIDDEN.search(it.title):
                continue
            if want and not (want & _keywords(it.title)):
                continue
            if it.age_hours() > NEWS_MAX_AGE_DAYS * 24:
                continue
            url = resolve(it.link) if "news.google.com" in it.link else it.link
            if not url or "news.google.com" in url or _FORBIDDEN.search(url):
                continue
            seen.add(key)
            out.append(NewsLink(it.title.strip(), url, it.publisher.strip(), it.published))
    return out


def news_html(items: Iterable[NewsLink]) -> str:
    rows = "".join(
        f'<li><a href="{html.escape(i.url)}" rel="nofollow noopener" target="_blank">'
        f'{html.escape(i.title)}</a> — <em>{html.escape(i.publisher)}</em>, {i.date()}</li>'
        for i in items)
    if not rows:
        return ""
    return ('<h3>In the news</h3>'
            '<p class="av-fr-note">Recent reporting on this subject from the trade press. '
            'Links go to the publishers; Avoltium is not affiliated with them.</p>'
            f'<ul class="av-news">{rows}</ul>')


def news_prompt(items: Iterable[NewsLink]) -> str:
    items = list(items)
    if not items:
        return ""
    lines = "\n".join(f"   - {i.title} — {i.publisher}, {i.date()}" for i in items)
    return ("H. RECENT TRADE-PRESS HEADLINES on this subject (for context only):\n" + lines + "\n"
            "   You may add one short paragraph headed <h2>What is happening now</h2>, just before the\n"
            "   FAQ, that mentions one or two of these. Say only what the headline says, name the\n"
            "   publication and month, and add no detail the headline does not give. No links (the\n"
            "   site lists them). Skip the section if none of them is useful to an engineer.\n")


# ── Prompt rules: standards and benchmarks ───────────────────────────────────

def prompt_rules(sector: str, lesson: bool = False) -> str:
    """Drafting rules for standards, named sources and the benchmark table."""
    codes = ", ".join(st.code for st in standards_for(sector)) or "none listed"
    bench = "" if lesson else (
        "   - an <h2>Benchmarks: how the options compare</h2> section with one <table>: the\n"
        "     competing technologies, designs, products or methods side by side, the parameters a\n"
        "     designer or buyer compares, typical published values as ranges, and a final\n"
        "     \"Source\" column naming where each value comes from (a standard by number, a public\n"
        "     body such as IEA, IRENA, US DOE or NIST, or \"typical vendor data\"). Write \"varies\"\n"
        "     rather than guess. Do not name individual vendors' products.\n")
    return (
        "I. STANDARDS, SOURCES AND BENCHMARKS:\n"
        "   - When a rule, test, limit or class comes from a standard, name it by number. Prefer\n"
        f"     these where they apply: {codes}.\n"
        "     Cite any other standard only if you are certain it exists and says what you state.\n"
        "     Never invent a clause number, test value or edition.\n"
        "   - Name the source of every figure in the sentence that gives it, e.g. \"ANSI/HI 9.6.1\n"
        "     recommends ...\", \"the IEA's Global Hydrogen Review puts ...\".\n" + bench)
