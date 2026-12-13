"""Tools, standards and methods as subjects for Avoltium content.

Arun asked (12 Dec 2026) for the "Tools, standards and methods" on his profile
(SolidWorks, AutoCAD, Autodesk Inventor, FEA, CFD, hydraulic calculations,
GD&T, SAP ERP, PLM/PDM, API 520/521, ASME, ISO 9001, ISO 22734, CMMI Level 3,
RLHF & model evaluation, prompt & rubric design, generative AI) to become
categories or subjects for the site's content.

Structure (seventeen categories would crowd the menu, so they are grouped):

  Technical Guides (59)
    Tools & Standards                 tools-standards
      CAD & Design Software           cad-design-software   SolidWorks, AutoCAD, Autodesk Inventor
      Simulation & Calculations       simulation-calculations FEA, CFD, Hydraulic calculations
      Drawings & GD&T                 drawings-gdt          GD&T
      ERP & PLM                       erp-plm               SAP ERP, PLM/PDM
      Codes & Quality Standards       codes-standards       API 520/521, ASME, ISO 9001, ISO 22734, CMMI Level 3
  AI for Engineering (90)
    Model Evaluation & RLHF           ai-model-evaluation   RLHF & model evaluation
    Prompt & Rubric Design            prompt-rubric-design  Prompt & rubric design
    Generative AI                     generative-ai         Generative AI

Every tool is also a tag ("SolidWorks", "API 520"...), so each has its own
archive page at /tag/<name>/ without adding to the menu.

A post gets a subject when the tool is named in its title, or at least twice
in its text, so a passing mention does not file it. Acronyms are matched case
sensitively (SAP, not "asap"; CFD, not "cfd" in a URL).
"""
from __future__ import annotations

import re

import requests

TOOLS_PARENT = "tools-standards"

# slug -> (name, parent (ID or slug), description)
CATEGORIES = {
    TOOLS_PARENT: ("Tools & Standards", 59,
                   "Engineering software, calculation methods, drawing practice, enterprise systems "
                   "and the codes and standards behind pumps, valves and hydrogen equipment."),
    "cad-design-software": ("CAD & Design Software", TOOLS_PARENT,
                            "SolidWorks, AutoCAD and Autodesk Inventor for mechanical design."),
    "simulation-calculations": ("Simulation & Calculations", TOOLS_PARENT,
                                "FEA, CFD and hydraulic calculations for equipment design."),
    "drawings-gdt": ("Drawings & GD&T", TOOLS_PARENT,
                     "Engineering drawings, tolerances and geometric dimensioning and tolerancing."),
    "erp-plm": ("ERP & PLM", TOOLS_PARENT,
                "SAP ERP, PLM and PDM: how engineering data and parts move through a company."),
    "codes-standards": ("Codes & Quality Standards", TOOLS_PARENT,
                        "API 520/521, ASME, ISO 9001, ISO 22734 and CMMI: what they require, in plain English."),
    "ai-model-evaluation": ("Model Evaluation & RLHF", 90,
                            "How AI models are evaluated and trained with human feedback (RLHF)."),
    "prompt-rubric-design": ("Prompt & Rubric Design", 90,
                             "Writing prompts and grading rubrics for AI systems."),
    "generative-ai": ("Generative AI", 90, "Generative AI for engineers: what it can and cannot do."),
}

# (tag name, category slug, pattern, case sensitive). In case-sensitive patterns the
# spelled-out alternatives are wrapped in (?i:...) so only the acronyms need capitals.
TOOLS = [
    ("SolidWorks", "cad-design-software", r"solid\s?works", False),
    ("AutoCAD", "cad-design-software", r"auto\s?cad", False),
    ("Autodesk Inventor", "cad-design-software", r"autodesk inventor|\binventor (?:cad|model|assembl\w*|part)s?\b", False),
    ("FEA", "simulation-calculations", r"\bFEA\b|(?i:finite[- ]element)", True),
    ("CFD", "simulation-calculations", r"\bCFD\b|(?i:computational fluid dynamics)", True),
    ("Hydraulic calculations", "simulation-calculations",
     r"hydraulic calculations?|head[- ]loss calculations?|system curves?|pipe sizing", False),
    ("GD&T", "drawings-gdt", r"GD&(?:amp;)?T|(?i:geometric dimensioning)", True),
    ("SAP ERP", "erp-plm", r"\bSAP\b(?: ERP| S/4HANA| MM| PP)?", True),
    ("PLM/PDM", "erp-plm", r"\bPLM\b|\bPDM\b|(?i:product lifecycle management|product data management)", True),
    ("API 520", "codes-standards", r"\bAPI\s?52[06]\b", True),
    ("API 521", "codes-standards", r"\bAPI\s?521\b", True),
    ("ASME", "codes-standards", r"\bASME\b", True),
    ("ISO 9001", "codes-standards", r"\bISO\s?9001\b", True),
    ("ISO 22734", "codes-standards", r"\bISO\s?22734\b", True),
    ("CMMI Level 3", "codes-standards", r"\bCMMI\b", True),
    ("RLHF", "ai-model-evaluation",
     r"\bRLHF\b|(?i:reinforcement learning from human feedback|model evaluations?|LLM evaluations?)", True),
    ("Prompt design", "prompt-rubric-design", r"prompt (?:engineering|design)|grading rubrics?|scoring rubrics?", False),
    ("Generative AI", "generative-ai", r"\bGenAI\b|\bLLMs?\b|(?i:generative AI|large language models?)", True),
]


def _rx(pattern: str, case_sensitive: bool) -> re.Pattern:
    # Acronyms are matched case sensitively; spelled-out words carry (?i:...).
    return re.compile(pattern, 0 if case_sensitive else re.I)


AI_CATS = ("ai-model-evaluation", "prompt-rubric-design", "generative-ai")

_COMPILED = [(name, cat, _rx(p, c)) for name, cat, p, c in TOOLS]


def _text(html_text: str) -> str:
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", html_text or "", flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t.replace("&amp;", "&").replace("&#038;", "&"))


def subjects_for(title: str, html_text: str = "") -> tuple[list[str], list[str]]:
    """(category slugs, tag names) for a post. Named in the title, or twice in the text."""
    body = _text(html_text)
    cats, tags = [], []
    # An AI article quotes engineering standards as examples in its prompts; only a
    # title mention files it under an engineering tool.
    ai_post = any(rx.search(title or "") for _, cat, rx in _COMPILED if cat in AI_CATS) or bool(
        re.search(r"(?i)\b(prompt|lesson \d|AI for engineers|machine learning)\b", title or ""))
    for name, cat, rx in _COMPILED:
        in_title = bool(rx.search(title or ""))
        if in_title or (len(rx.findall(body)) >= 2 and not (ai_post and cat not in AI_CATS)):
            tags.append(name)
            if cat not in cats:
                cats.append(cat)
    if any(c in cats for c in ("cad-design-software", "simulation-calculations", "drawings-gdt",
                               "erp-plm", "codes-standards")):
        cats.insert(0, TOOLS_PARENT)
    return cats, tags


def register(wp_categories, wp_url: str, auth, session=requests) -> None:
    """Teach wp_categories the new slugs; the parent is created first so children can point at its ID."""
    for slug, (name, parent, desc) in CATEGORIES.items():
        if parent != TOOLS_PARENT:
            wp_categories.DEFS.setdefault(slug, (name, parent, desc))
    parent_id = wp_categories.resolve([TOOLS_PARENT], wp_url, auth, session=session)[0]
    for slug, (name, parent, desc) in CATEGORIES.items():
        if parent == TOOLS_PARENT:
            wp_categories.DEFS[slug] = (name, parent_id, desc)


_tag_cache: dict[str, int] = {}


def tag_ids(names, wp_url: str, auth, session=requests) -> list[int]:
    """Tag IDs for names, creating a tag on first use. A failure skips that tag, never fatal."""
    base = f"{wp_url.rstrip('/')}/wp-json/wp/v2/tags"
    out = []
    for name in names or []:
        if name in _tag_cache:
            out.append(_tag_cache[name])
            continue
        try:
            r = session.get(base, params={"search": name, "per_page": 20, "_fields": "id,name"}, auth=auth, timeout=30)
            hit = next((t["id"] for t in (r.json() if r.status_code == 200 else [])
                        if t["name"].replace("&amp;", "&").lower() == name.lower()), None)
            if not hit:
                r = session.post(base, json={"name": name}, auth=auth, timeout=30)
                data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                hit = data.get("id") or (data.get("data") or {}).get("term_id")
            if hit:
                _tag_cache[name] = int(hit)
                out.append(int(hit))
        except Exception as exc:
            print(f"Tag {name!r} not resolved ({exc}).", flush=True)
    return out
