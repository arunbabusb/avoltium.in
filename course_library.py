#!/usr/bin/env python3
"""Free course library for avoltium.in: free courses from universities and
open platforms around the world, collected weekly and published as one hub
page plus one page per engineering stream.

Arun asked (11 Dec 2026) for the course sections to grow automatically with
free courses from across the world, with a new design and new features that
bring more visitors. The hand-written learning paths (learning_paths.py) stay
as they are; this library sits beside them and links to them.

Sources (all free and public; no keys, no AI tokens):
  MIT OpenCourseWare + MITx   USA          MIT Learn public API
  NPTEL (IITs and IISc)       India        nptel.ac.in course catalogue
  Microsoft Learn             USA/global   Learn catalogue API
  openHPI                     Germany      MOOChub API
  iMooX                       Austria      MOOChub API
  FUN MOOC                    France       FUN public course API
  TU Delft OpenCourseWare     Netherlands  ocw.tudelft.nl course listing
  OpenStax textbooks          USA          OpenStax CMS API (free textbooks strip)

Each course shows facts from its provider: title, institution, country,
level, length, language, certificate terms and a one-line description quoted
from the provider, plus the date we last checked the link. Dead links are
dropped. data/course_library.json remembers when each course was first seen,
so pages can flag what is new this week.

Modes:
  (default)   dry run: write library_preview/<slug>.html, change nothing
  --execute   create or update the library pages (published), then check that
              each page and the home page still load. Only pages carrying the
              library marker are ever overwritten.
  --only a,b  limit --execute to these page slugs (stage-by-stage roll-out)
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

SITE_URL = os.getenv("WP_URL", "https://www.avoltium.in").rstrip("/")
UA = {"User-Agent": "AvoltiumCourseLibrary/1.0 (+https://www.avoltium.in/free-courses/)",
      "Accept": "application/json, text/html;q=0.9"}
STATE = "data/course_library.json"
MARKER = "<!-- avoltium:course-library -->"
TODAY = dt.date.today()
NEW_DAYS = 8
PER_PAGE_CAP = 60

# ── Streams ──────────────────────────────────────────────────────────────────
# words: matched against title (+ provider topics) for sources without a
# discipline code. nptel: NPTEL discipline codes. mit: MIT department ids.
STREAMS = {
    "mechanical": {
        "slug": "free-mechanical-engineering-courses",
        "title": "Free Mechanical Engineering Courses Online",
        "short": "Mechanical", "nptel": ["112"], "mit": ["2"], "delft": ["mechanical", "maritime", "marine"],
        "words": r"mechanic(al|s)\b|thermodynamic|fluid|heat transfer|machine design|manufactur|robot|vibration|"
                 r"materials science|solid mechanics|kinematic|(engineering|structural|rigid body|vehicle|machine) dynamics|\bcad\b|additive|casting|welding|turbo|pump|\bengines?\b|"
                 r"machining|tribolog|mechatronic|combustion|hvac|refrigerat",
        "ms": [], "path": "mechanical-engineering-learning-path",
        "intro": ("Thermodynamics, fluid mechanics, strength of materials, heat transfer, machine design and "
                  "manufacturing, taught by IITs, MIT, TU Delft and other universities. Everything here is free "
                  "to learn. Pumps, valves and electrolysers all start from these subjects, so this is the list "
                  "Avoltium would hand a junior engineer."),
        "desc": "Free mechanical engineering courses from IITs (NPTEL), MIT, TU Delft and more: thermodynamics, "
                "fluids, materials, machine design and manufacturing. Checked weekly.",
    },
    "aerospace": {
        "slug": "free-aerospace-engineering-courses",
        "title": "Free Aerospace Engineering Courses Online",
        "short": "Aerospace", "nptel": ["101"], "mit": ["16"], "delft": ["aerospace"],
        "words": r"aero|flight|aircraft|rocket|propulsion|satellite|spacecraft|space system|orbital|avionic|drone|uav",
        "ms": [], "path": "",
        "intro": ("Aerodynamics, flight mechanics, propulsion, structures and space systems from MIT's "
                  "Aeronautics and Astronautics department, IIT aerospace faculty on NPTEL and TU Delft. "
                  "A good next step for mechanical engineers moving into aircraft, drones or space hardware."),
        "desc": "Free aerospace engineering courses from MIT, IITs (NPTEL) and TU Delft: aerodynamics, propulsion, "
                "flight mechanics and space systems. Checked weekly.",
    },
    "electrical": {
        "slug": "free-electrical-electronics-courses",
        "title": "Free Electrical and Electronics Engineering Courses Online",
        "short": "Electrical", "nptel": ["108", "117"], "mit": ["6"], "delft": ["electrical"],
        "words": r"electric|electronic|circuit|power system|power electronic|signal|semiconductor|control system|"
                 r"embedded|microcontroller|antenna|telecom|5g|battery|photovolt|solar|grid|motor",
        "ms": ["iot"], "path": "",
        "intro": ("Circuits, power electronics, power systems, control and signals, from IIT electrical faculty on "
                  "NPTEL, MIT and European universities. Useful for anyone working on electrolyser power supplies, "
                  "motor drives, solar plants or plant electrics."),
        "desc": "Free electrical and electronics engineering courses from IITs (NPTEL), MIT and Europe: circuits, "
                "power electronics, power systems and control. Checked weekly.",
    },
    "civil": {
        "slug": "free-civil-engineering-courses",
        "title": "Free Civil and Environmental Engineering Courses Online",
        "short": "Civil", "nptel": ["105"], "mit": ["1"], "delft": ["civil", "water", "geoscience"],
        "words": r"civil|structural|\bstructures\b|construction|geotech|concrete|bridge|transport(ation)? (planning|"
                 r"engineering|systems)|traffic|hydraulic|hydrolog|water resource|environmental engineering|"
                 r"wastewater|surveying|soil|coastal|breakwater|dams?\b|foundation (engineering|design)|pile",
        "ms": [], "path": "",
        "intro": ("Structures, geotechnics, hydraulics, water and wastewater, construction and project management. "
                  "TU Delft is one of the world's leading civil and water engineering schools, and its course "
                  "material sits here next to IIT and MIT courses."),
        "desc": "Free civil and environmental engineering courses from TU Delft, IITs (NPTEL) and MIT: structures, "
                "geotechnics, hydraulics and water. Checked weekly.",
    },
    "chemical": {
        "slug": "free-chemical-process-engineering-courses",
        "title": "Free Chemical and Process Engineering Courses Online",
        "short": "Chemical & process", "nptel": ["103"], "mit": ["10"], "delft": ["chemical", "applied sciences", "process"],
        "words": r"chemical|process engineering|reactor|catalys|hydrogen|electrochem|polymer|separation|"
                 r"distillation|mass transfer|energy system|fuel cell|combustion|refin",
        "ms": [], "path": "",
        "intro": ("Mass and heat transfer, reaction engineering, separations, electrochemistry and process design. "
                  "This is the background for hydrogen, water treatment and any plant that moves fluids through "
                  "equipment, which is most of Avoltium's own work."),
        "desc": "Free chemical and process engineering courses from IITs (NPTEL), MIT and Europe: reaction "
                "engineering, separations, electrochemistry and process design. Checked weekly.",
    },
    "computer-science": {
        "slug": "free-computer-science-it-courses",
        "title": "Free Computer Science and IT Courses Online",
        "short": "Computer science & IT", "nptel": ["106"], "mit": ["6"], "delft": ["computer", "software"],
        "words": r"comput|program|python|java\b|software|algorithm|data structure|database|cyber|security|cloud|"
                 r"web|network|operating system|devops|sql|linux|data analy|data engineer",
        "ms": ["app-development", "custom-app-development", "databases", "devops", "security", "cloud-computing",
               "data-engineering", "data-analytics", "networking", "data-management"],
        "path": "",
        "intro": ("Programming, algorithms, databases, networks, security and cloud. NPTEL and MIT give the theory; "
                  "Microsoft Learn and openHPI give shorter, practical modules. Engineers who can script and handle "
                  "data get more done, so start with Python and data handling."),
        "desc": "Free computer science and IT courses from IITs (NPTEL), MIT, Microsoft Learn and openHPI: "
                "programming, algorithms, databases, security and cloud. Checked weekly.",
    },
    "ai": {
        "slug": "free-ai-machine-learning-courses",
        "title": "Free AI and Machine Learning Courses Online",
        "short": "AI & machine learning", "nptel": ["106"], "mit": ["6"], "delft": [],
        "words": r"machine learning|deep learning|artificial intelligence|\bai\b|neural|data science|"
                 r"reinforcement|computer vision|natural language|\bllm|generative|large language",
        "ms": ["artificial-intelligence", "machine-learning", "chatbots"], "path": "ai-for-engineers-learning-path",
        "intro": ("Machine learning, deep learning, generative AI and data science, from IIT and MIT courses to "
                  "short hands-on modules by Microsoft and openHPI. If you are an engineer new to AI, follow the "
                  "AI for Engineers path first, then come back here for depth."),
        "desc": "Free AI and machine learning courses from IITs (NPTEL), MIT, Microsoft Learn and openHPI: machine "
                "learning, deep learning and generative AI. Checked weekly.",
    },
}
AI_RE = re.compile(STREAMS["ai"]["words"], re.I)
HUB = {"slug": "free-courses", "title": "Free Online Engineering Courses from Universities Worldwide",
       "desc": "A weekly-checked library of free engineering, computer science and AI courses from MIT, IITs, "
               "TU Delft, openHPI, Microsoft Learn and more, with level, length and certificate terms."}

PROVIDERS = {  # name -> (country, certificate terms shown on every card)
    "MIT OpenCourseWare": ("USA", "Free · no certificate"),
    "MITx": ("USA", "Free to learn"),
    "NPTEL": ("India", "Free to learn · certificate needs a paid proctored exam"),
    "Microsoft Learn": ("USA", "Free · Microsoft Learn trophy, not a certificate"),
    "openHPI": ("Germany", "Free · free record of achievement if you pass"),
    "iMooX": ("Austria", "Free · free certificate of participation"),
    "FUN MOOC": ("France", "Free to learn"),
    "TU Delft OpenCourseWare": ("Netherlands", "Free · no certificate"),
}
NPTEL_INST = {"101": "IIT Bombay", "102": "IIT Delhi", "103": "IIT Guwahati", "104": "IIT Kanpur",
              "105": "IIT Kharagpur", "106": "IIT Madras", "107": "IIT Roorkee", "108": "IISc Bangalore"}


# ── Helpers ──────────────────────────────────────────────────────────────────

def http(url, timeout=60, raw=False, accept=None):
    h = dict(UA)
    if accept:
        h["Accept"] = accept
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return body if raw else body.decode("utf-8", "replace")


def get_json(url, **kw):
    return json.loads(http(url, **kw))


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def first_sentence(text, n=200):
    text = clean(text)
    if not text:
        return ""
    m = re.match(r"(.{40,%d}?[.!?])(\s|$)" % n, text)
    return m.group(1) if m else (text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…")


def norm(u):
    p = urllib.parse.urlsplit(u)
    return p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")


def strip_query(u):
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def level_from_title(title, default="Check level"):
    t = title.lower()
    if re.match(r"(an )?(introduction|intro\b|fundamentals|basics|basic |getting started|beginner|first steps|"
                r"elements of|principles of)", t) or "for beginners" in t:
        return "Beginner"
    if t.startswith(("advanced", "topics in")):
        return "Advanced"
    return default


def weeks_text(n):
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    return f"{n} weeks" if n > 1 else ("1 week" if n == 1 else "")


def iso_duration(d):
    m = re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?", (d or "").strip())
    if not m:
        return ""
    w, days, h, mi = (int(x) if x else 0 for x in m.groups())
    if w:
        return weeks_text(w)
    if days:
        return f"{days} days"
    if h or mi:
        return f"{h} h {mi} min".replace(" 0 min", "") if h else f"{mi} min"
    return ""


def course(**kw):
    base = dict(title="", url="", provider="", institution="", country="", level="Check level", length="",
                language="English", cert="", blurb="", instructors="", streams=[], rank=0.0)
    base.update(kw)
    base["country"] = base["country"] or PROVIDERS.get(base["provider"], ("", ""))[0]
    base["cert"] = base["cert"] or PROVIDERS.get(base["provider"], ("", ""))[1]
    base["url"] = base["url"].strip()
    return base


def streams_for_text(text, allow=None):
    out = []
    for key, st in STREAMS.items():
        if allow and key not in allow:
            continue
        if re.search(st["words"], text, re.I):
            out.append(key)
    if "ai" in out:  # an AI course belongs on the AI page only
        return ["ai"]
    return out


NON_EN = re.compile(r"\b(de|des|la|le|les|et|du|pour|une?|en|het|van|voor|der|die|das|und|für|im|mit|zur|y|el|los|"
                    r"las|del|para)\b|[äöüßéèêàçñó]|iek$|kunde\b|ologie\b|mechanica\b|systemen\b|inleiding|"
                    r"leer\b|statica|meten|\baan\b|\bover\b|\bnaar\b|\bbij\b", re.I)


def looks_english(text):
    """Rough filter for course titles and descriptions published in another language."""
    return len(NON_EN.findall(text or "")) < 2 if len((text or "").split()) > 6 else not NON_EN.search(text or "")


def fix_text(t):
    t = re.sub(r"(\w)\?(t|s|re|ll|ve|d|m)\b", r"\1'\2", t or "")
    return re.split(r"Instructors\s", t)[0].strip()


def log(*a):
    print(*a, flush=True)


# ── Collectors (each one optional: a failure is logged and skipped) ──────────

MIT_API = "https://api.learn.mit.edu/api/v1/learning_resources/"


def mit_level(x):
    codes = {(l.get("code") or "") for r in (x.get("runs") or []) for l in (r.get("level") or [])}
    lv = level_from_title(x["title"], "")
    if lv:
        return lv
    if "noncredit" in codes or "introductory" in codes:
        return "Beginner"
    if "undergraduate" in codes:
        return "Intermediate"
    if "graduate" in codes:
        return "Advanced"
    return "Check level"


def mit_instructors(x):
    names = [i.get("full_name") for r in (x.get("runs") or [])[:1] for i in (r.get("instructors") or [])]
    return ", ".join(n for n in names if n)[:90]


def collect_mit():
    out = []
    depts = sorted({d for st in STREAMS.values() for d in st["mit"]})
    for d in depts:
        data = get_json(MIT_API + "?" + urllib.parse.urlencode({
            "offered_by": "ocw", "resource_type": "course", "department": d, "sortby": "-views", "limit": 60}))
        for i, x in enumerate(data["results"]):
            if not (x.get("free") and x.get("url")):
                continue
            title = fix_text(x["title"])
            depts_of = [str(dd.get("department_id")) for dd in (x.get("departments") or [])]
            if depts_of and depts_of[0] != d:  # cross-listed: it belongs to its home department
                continue
            keys = [k for k, st in STREAMS.items() if d in st["mit"]]
            if d != "6" and AI_RE.search(title):
                keys = ["ai"]
            if d == "6":  # EECS: split by subject
                text = title
                if AI_RE.search(text):
                    keys = ["ai"]
                elif re.search(STREAMS["electrical"]["words"], text, re.I):
                    keys = ["electrical"]
                else:
                    keys = ["computer-science"]
            out.append(course(title=title, url=x["url"], provider="MIT OpenCourseWare", _dept=depts_of,
                              institution="Massachusetts Institute of Technology", level=mit_level(x),
                              blurb=first_sentence(x.get("description")), instructors=mit_instructors(x),
                              streams=keys, rank=1.0 - i / 80))
    data = get_json(MIT_API + "?" + urllib.parse.urlencode({"offered_by": "mitx", "resource_type": "course", "limit": 200}))
    for i, x in enumerate(data["results"]):
        if not (x.get("free") and x.get("url")):
            continue
        title = fix_text(x["title"])
        if not looks_english(title):
            continue
        keys = streams_for_text(title)
        if not keys:
            continue
        paid_cert = bool(x.get("certification")) and bool(x.get("prices") or x.get("resource_prices"))
        out.append(course(title=title, url=x["url"], provider="MITx", institution="Massachusetts Institute of Technology",
                          level=mit_level(x), blurb=first_sentence(fix_text(x.get("description"))), instructors=mit_instructors(x),
                          cert="Free to audit · paid certificate" if paid_cert else "Free · no certificate",
                          streams=keys, rank=0.8 - i / 400))
    return out


def nptel_decode(x):
    """NPTEL's catalogue props use a [type, value] encoding: 0 = value, 1 = array."""
    if isinstance(x, list) and len(x) == 2 and x[0] in (0, 1):
        return x[1] if x[0] == 0 else [nptel_decode(i) for i in x[1]]
    return x


def collect_nptel():
    out = []
    codes = sorted({c for st in STREAMS.values() for c in st["nptel"]})
    for code in codes:
        page = http(f"https://nptel.ac.in/courses?discipline={code}", timeout=90)
        m = re.search(r'component-url="/_astro/Catalogue[^"]*"[^>]*?props="([^"]+)"', page) or \
            re.search(r'props="(\{&quot;initial&quot;[^"]+)"', page)
        if not m:
            log(f"NPTEL {code}: catalogue data not found")
            continue
        props = json.loads(html.unescape(m.group(1)))
        rows = nptel_decode(props["initial"])
        log(f"NPTEL {code}: {len(rows)} courses in catalogue page")
        for i, r in enumerate(rows[:45]):
            cid, title, profs = str(r[0]), str(r[1]), str(r[2])
            weeks, lvl = r[6] if len(r) > 6 else "", (r[7] if len(r) > 7 else "") or ""
            if re.search(r"drug|pharma|dosage|clinical", title, re.I):
                continue
            if code == "106":
                keys = ["ai"] if AI_RE.search(title) else ["computer-science"]
            else:
                keys = [k for k, st in STREAMS.items() if code in st["nptel"]]
            level = level_from_title(title, "")
            if not level:
                level = {"UG": "Intermediate", "PG": "Advanced", "UG/PG": "Intermediate"}.get(str(lvl).upper(), "Check level")
            out.append(course(title=title, url=f"https://nptel.ac.in/courses/{cid}", provider="NPTEL",
                              institution=NPTEL_INST.get(cid[3:6], "NPTEL partner institute"), level=level,
                              length=weeks_text(weeks), instructors=profs[:90], streams=keys, rank=1.0 - i / 60,
                              _nptel_level=str(lvl)))
        time.sleep(1)
    # descriptions from each course page (polite: one request a second)
    for c in out[:400]:
        try:
            p = http(c["url"], timeout=40)
            d = re.search(r'<meta (?:name|property)="(?:og:)?description" content="([^"]*)"', p)
            c["blurb"] = first_sentence(d.group(1)) if d else ""
        except Exception as e:
            c["_dead"] = str(e)
        time.sleep(0.6)
    return out


def collect_microsoft():
    data = get_json("https://learn.microsoft.com/api/learn/catalog/?locale=en-us&type=learningPaths", timeout=120)
    out = []
    for x in data.get("learningPaths", []):
        subj = set(x.get("subjects") or [])
        keys = [k for k, st in STREAMS.items() if subj & set(st["ms"])]
        roles = set(x.get("roles") or [])
        tech = {"ai-engineer", "data-scientist", "developer", "data-engineer", "student", "security-engineer",
                "devops-engineer", "data-analyst", "network-engineer"}
        if not keys or not roles & tech or re.search(r"microsoft 365|copilot studio|work smarter|productivity",
                                                     x["title"], re.I):
            continue
        if "ai" in keys and "computer-science" in keys:
            keys.remove("computer-science")
        mins = x.get("duration_in_minutes") or 0
        length = (f"{mins // 60} h {mins % 60} min" if mins >= 60 else f"{mins} min").replace(" 0 min", "") if mins else ""
        lv = (x.get("levels") or ["Check level"])[0].capitalize()
        out.append(course(title=x["title"], url=strip_query(x["url"]), provider="Microsoft Learn", institution="Microsoft",
                          level=lv, length=length, blurb=first_sentence(x.get("summary")), streams=keys,
                          rank=float(x.get("popularity") or 0) * 0.9))
    return out


def collect_moochub(url, provider, institution):
    data = get_json(url, accept="application/vnd.api+json, application/json", timeout=120)
    out = []
    first = True
    for i, item in enumerate(data.get("data", [])):
        a = item.get("attributes") or {}
        if first:
            log(f"{provider} attribute keys:", sorted(a))
            first = False
        langs = a.get("inLanguage") or []
        if "en" not in [str(l).lower()[:2] for l in langs]:
            continue
        link = a.get("url") or (a.get("courseUrl") if isinstance(a.get("courseUrl"), str) else "")
        if isinstance(link, list):
            link = link[0] if link else ""
        if not link:
            continue
        ends = [e for e in (a.get("endDate") or []) if e]
        name = clean(a.get("name"))
        if not (looks_english(name) and looks_english(first_sentence(a.get("description")))):
            continue
        keys = streams_for_text(name)
        if not keys:
            continue
        cert = PROVIDERS[provider][1]
        ended = bool(ends) and max(ends)[:10] < TODAY.isoformat()
        if ended and provider == "openHPI":  # openHPI keeps finished courses open as a self-paced archive
            cert, ended = "Free · self-paced archive", False
        out.append(course(title=name, url=link, provider=provider, institution=institution,
                          level=level_from_title(name), length=iso_duration(a.get("duration") or ""),
                          blurb=first_sentence(a.get("description")),
                          instructors=", ".join(p.get("name", "") for p in (a.get("instructor") or [])[:3])[:90],
                          cert=cert, streams=keys, rank=0.6 - i / 400,
                          _ended=ended))
    return out


def collect_fun():
    out, offset = [], 0
    while offset < 1200:
        data = get_json(f"https://www.fun-mooc.fr/api/v1.0/courses/?limit=100&offset={offset}", timeout=90)
        objs = data.get("objects") or []
        for x in objs:
            runs = x.get("course_runs") or []
            en = [r for r in runs if "en" in (r.get("languages") or [])]
            if not en:
                continue
            open_runs = [r for r in en if (r.get("offer") or "free") == "free"
                         and (not r.get("enrollment_end") or r["enrollment_end"][:10] >= TODAY.isoformat())]
            if not open_runs:
                continue
            title = clean(x.get("title"))
            if not looks_english(title):
                continue
            keys = streams_for_text(title)
            if not keys:
                continue
            r = open_runs[0]
            cert = "Free to learn · paid certificate" if r.get("certificate_offer") == "paid" else (
                "Free · free certificate" if r.get("certificate_offer") == "free" else "Free to learn")
            out.append(course(title=title, url="https://www.fun-mooc.fr" + x.get("absolute_url", ""), provider="FUN MOOC",
                              institution="France Université Numérique", level=level_from_title(title),
                              length=re.sub(r"semaines?", "weeks", re.sub(r"heures?", "hours", clean(x.get("duration") or ""))),
                              blurb=(lambda b: b if looks_english(b) else "")(first_sentence(x.get("introduction"))),
                              cert=cert, streams=keys, rank=0.55))
        if len(objs) < 100:
            break
        offset += 100
        time.sleep(1)
    return out


def collect_delft():
    page = http("https://ocw.tudelft.nl/courses/", timeout=90)
    out = []
    chunks = re.split(r'<h4 class="expand">', page)[1:]
    for ch in chunks:
        prog = clean(re.split(r'<span class="course-count"', ch, 1)[0])
        if len(prog) > 70 or prog.lower().startswith("teachers"):
            continue
        pl = prog.lower()
        keys = [k for k, st in STREAMS.items() if any(w in pl for w in st["delft"])]
        body = ch.split("</ul>", 1)[0] if "</ul>" in ch else ch
        links = re.findall(r'<a href="(https://ocw\.tudelft\.nl/courses/[^"#?]+)"[^>]*>(.*?)</a>', body, re.S)
        for i, (u, t) in enumerate(links):
            title = clean(t)
            if not title or len(title) < 4 or not looks_english(title):
                continue
            k2 = keys or streams_for_text(title)
            if not k2:
                continue
            out.append(course(title=title, url=u, provider="TU Delft OpenCourseWare",
                              institution=f"Delft University of Technology · {prog}", level=level_from_title(title),
                              streams=k2, rank=0.5 - i / 200))
    return out


def collect_openstax():
    data = get_json("https://openstax.org/apps/cms/api/v2/pages/?type=books.Book&fields=title,book_state,book_subjects&limit=250")
    want = {
        "mechanical": r"physics|calculus|additive manufacturing|statics|thermo",
        "aerospace": r"physics|calculus|astronomy",
        "electrical": r"physics|calculus",
        "civil": r"physics|calculus|statistics",
        "chemical": r"chemistry|physics|calculus",
        "computer-science": r"computer science|information systems|python|statistics|data science",
        "ai": r"data science|statistics|python|machine learning|linear algebra",
    }
    books = []
    for x in data.get("items", []):
        if x.get("book_state") != "live":
            continue
        t = x["title"]
        if re.search(r"AP®|for AP|High School|Corequisite|Prealgebra|Elementary|College Success", t):
            continue
        keys = [k for k, pat in want.items() if re.search(pat, t, re.I)]
        if keys:
            books.append({"title": t, "url": f"https://openstax.org/details/books/{x['meta']['slug']}", "streams": keys})
    return books


SOURCES = [
    ("MIT", collect_mit),
    ("NPTEL", collect_nptel),
    ("Microsoft Learn", collect_microsoft),
    ("openHPI", lambda: collect_moochub("https://open.hpi.de/bridges/moochub/courses", "openHPI", "Hasso Plattner Institute")),
    ("FUN MOOC", collect_fun),
    ("TU Delft", collect_delft),
]


def alive(url):
    """(link opens, provider's own one-line description from the page, if any)."""
    try:
        req = urllib.request.Request(url, headers={**UA, "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = r.read(600_000).decode("utf-8", "replace") if r.status == 200 else ""
            d = re.search(r'<meta (?:name|property)="(?:og:)?description" content="([^"]{30,})"', page)
            return r.status == 200, first_sentence(d.group(1)) if d else ""
    except Exception:
        return False, ""


# ── Selection ────────────────────────────────────────────────────────────────

EXCLUDE = re.compile(r"k[-–]12|for educators|in education\b|financ|stock|adaptive markets|quantum mechanic|"
                     r"\blaw\b|development policy|social programs|software construction|copilot(?! fundamentals)|"
                     r"power platform|intune|business process|workforce|dynamics 365|microsoft 365|medicinal|"
                     r"antimicrob|drug|pharma|\bbusiness\b|ethics of ai", re.I)


def pick(courses, key, state):
    pool = [c for c in courses if key in c["streams"] and not c.get("_dead") and not c.get("_ended")
            and not EXCLUDE.search(c["title"]) and looks_english(c["title"])]
    seen, uniq = set(), []
    for c in sorted(pool, key=lambda c: -c["rank"]):
        k = norm(c["url"])
        tk = (c["provider"], c["title"].lower())
        if k in seen or tk in seen:
            continue
        seen.update({k, tk})
        uniq.append(c)
    by_p = defaultdict(list)
    for c in uniq:
        by_p[c["provider"]].append(c)
    # round robin across providers so no single catalogue floods a page
    cap_ms = 12
    by_p["Microsoft Learn"] = by_p["Microsoft Learn"][:cap_ms]
    out = []
    while len(out) < PER_PAGE_CAP and any(by_p.values()):
        for p in sorted(by_p, key=lambda p: -len(by_p[p])):
            if by_p[p]:
                out.append(by_p[p].pop(0))
                if len(out) >= PER_PAGE_CAP:
                    break
    for c in out:
        c["first_seen"] = state.get(norm(c["url"]), {}).get("first_seen", TODAY.isoformat())
        c["new"] = (TODAY - dt.date.fromisoformat(c["first_seen"])).days < NEW_DAYS and bool(state)
    return out


# ── Page design (Graphite & Volt, no blue) ───────────────────────────────────

CSS = """body:has(.avcl) .td-page-title,body:has(.avcl) .tdb-title-text,body:has(.avcl) h1.entry-title,body:has(.avcl) .page-header .page-title,body:has(.avcl) .entry-header h1{display:none!important}
.avcl{--ink:#15171A;--ink2:#1E2226;--line:#2F343A;--paper:#F5F3EE;--rule:#DAD6CC;--muted:#4A4F56;--soft:#B9BEC4;--volt:#C8F04A;--green:#3F6B12;
max-width:1160px;margin:0 auto 48px;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:var(--ink);line-height:1.55}
.avcl *{box-sizing:border-box;font-family:inherit}
.avcl a{text-decoration:none!important;text-transform:none!important;letter-spacing:normal!important}
.avcl .mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace!important;font-size:12.5px;letter-spacing:.08em;text-transform:uppercase}
.avcl .hero{background:var(--ink);color:#F5F3EE;border-radius:14px;padding:40px 36px 34px;margin:0 0 22px;position:relative;overflow:hidden}
.avcl .hero:after{content:"";position:absolute;right:-60px;top:-60px;width:240px;height:240px;border-radius:50%;border:40px solid rgba(200,240,74,.10)}
.avcl .hero .mono{color:var(--volt);margin:0 0 12px}
.avcl .hero h1{font-family:"Space Grotesk",Inter,system-ui,sans-serif!important;font-size:clamp(1.9rem,4vw,2.9rem);line-height:1.08;font-weight:600;margin:0 0 14px;color:#F5F3EE!important;letter-spacing:-.015em;max-width:860px}
.avcl .hero p.lede{color:var(--soft);font-size:17.5px;max-width:760px;margin:0}
.avcl .stats{display:flex;flex-wrap:wrap;gap:12px;margin:26px 0 0}
.avcl .stat{border:1px solid var(--line);background:var(--ink2);border-radius:10px;padding:12px 16px;min-width:130px}
.avcl .stat b{display:block;font-family:"Space Grotesk",Inter,sans-serif;font-size:26px;line-height:1.1;color:var(--volt)}
.avcl .stat span{font-size:13px;color:var(--soft)}
.avcl .note{background:var(--paper);border:1px solid var(--rule);border-left:4px solid var(--volt);border-radius:10px;padding:14px 18px;margin:0 0 18px;font-size:16px}
.avcl .note p{margin:0}
.avcl .note a,.avcl .txt a{color:var(--green)!important;text-decoration:underline!important;text-underline-offset:3px}
.avcl h2{font-family:"Space Grotesk",Inter,sans-serif!important;font-size:24px;line-height:1.25;font-weight:600;margin:34px 0 12px;color:var(--ink)!important;padding-top:18px;border-top:1px solid var(--rule)}
.avcl .f{position:absolute!important;opacity:0!important;width:1px!important;height:1px!important;pointer-events:none}
.avcl .bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0 6px}
.avcl .bar .lbl{font-size:12.5px;color:var(--muted);margin-right:4px}
.avcl .chip{display:inline-block;cursor:pointer;border:1px solid var(--rule);background:#fff;color:var(--ink);border-radius:999px;padding:7px 14px;font-size:14px;font-weight:500;line-height:1.2;user-select:none}
.avcl .chip:hover{border-color:var(--ink)}
.avcl .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;margin:16px 0 8px}
.avcl .cc{display:flex;flex-direction:column;border:1px solid var(--rule);border-radius:12px;background:#fff;padding:18px 18px 16px;position:relative;transition:border-color .15s,transform .15s}
.avcl .cc:hover{border-color:var(--ink);transform:translateY(-2px)}
.avcl .cc .pv{display:flex;justify-content:space-between;gap:8px;color:var(--muted)}
.avcl .cc .new{background:var(--volt);color:var(--ink);border-radius:4px;padding:2px 7px;font-weight:700}
.avcl .cc h3{font-family:"Space Grotesk",Inter,sans-serif!important;font-size:18.5px;line-height:1.3;font-weight:600;margin:10px 0 6px;color:var(--ink)!important}
.avcl .cc .who{font-size:13.5px;color:var(--muted);margin:0 0 8px}
.avcl .cc .bl{font-size:14.5px;color:#2A2E33;margin:0 0 12px;flex:1}
.avcl .pills{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.avcl .pill{font-size:12.5px;border-radius:6px;padding:3px 8px;background:var(--paper);border:1px solid var(--rule);color:var(--ink)}
.avcl .pill.cert{background:#EEF6D8;border-color:#CFE59A}
.avcl .go{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:42px;border-radius:8px;background:var(--ink);color:#F5F3EE!important;font-weight:600;font-size:14.5px;padding:0 14px}
.avcl .go:hover{background:#000}
.avcl .streams{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px;margin:12px 0}
.avcl .sc{display:block;border:1px solid var(--rule);border-radius:12px;padding:18px;background:#fff;color:var(--ink)!important}
.avcl .sc:hover{border-color:var(--ink)}
.avcl .sc b{display:block;font-family:"Space Grotesk",Inter,sans-serif;font-size:19px;margin:6px 0 4px}
.avcl .sc .mono{color:var(--green)}
.avcl .sc span.d{font-size:14px;color:var(--muted)}
.avcl table{width:100%;border-collapse:collapse;font-size:14.5px;margin:10px 0}
.avcl th,.avcl td{border:1px solid var(--rule);padding:9px 11px;text-align:left;vertical-align:top}
.avcl th{background:var(--paper);font-weight:600}
.avcl .books{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.avcl .books a{border:1px solid var(--rule);border-radius:999px;padding:7px 13px;font-size:14px;color:var(--ink)!important;background:#fff}
.avcl .books a:hover{border-color:var(--ink)}
.avcl .txt p,.avcl .txt li{font-size:16px;color:#2A2E33}
.avcl details{border:1px solid var(--rule);border-radius:10px;padding:12px 16px;margin:8px 0;background:#fff}
.avcl summary{cursor:pointer;font-weight:600}
.avcl .empty{display:none;color:var(--muted)}
@media (max-width:640px){.avcl .hero{padding:28px 20px}.avcl .grid{grid-template-columns:1fr}.avcl .stat{min-width:46%}}"""


CSS_1L = CSS.replace("\n", "")


def filter_css(levels, providers):
    rules = [".avcl:has(#lv-%s:checked) .cc:not(.lv-%s){display:none}" % (l, l) for l in levels]
    rules += [".avcl:has(#pv-%s:checked) .cc:not(.pv-%s){display:none}" % (p, p) for p in providers]
    rules += [".avcl:has(#fc-on:checked) .cc:not(.fc){display:none}",
              ".avcl:has(#nw-on:checked) .cc:not(.nw){display:none}"]
    on = ",".join([f".avcl:has(#lv-{x}:checked) label[for=lv-{x}]" for x in ["all"] + levels] +
                  [f".avcl:has(#pv-{x}:checked) label[for=pv-{x}]" for x in ["all"] + providers] +
                  [".avcl:has(#fc-on:checked) label[for=fc-on]", ".avcl:has(#nw-on:checked) label[for=nw-on]"])
    rules.append(on + "{background:var(--ink)!important;color:#F5F3EE!important;border-color:var(--ink)!important}")
    return "".join(rules)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def card_html(c):
    lv = slugify(c["level"]) if c["level"] != "Check level" else "x"
    free_cert = "free certificate" in c["cert"].lower() or "free record" in c["cert"].lower()
    cls = f"cc lv-{lv} pv-{slugify(c['provider'])}" + (" fc" if free_cert else "") + (" nw" if c.get("new") else "")
    pills = [c["level"] if c["level"] != "Check level" else "", c["length"], c["language"], c["country"]]
    pills_html = "".join(f'<span class="pill">{html.escape(p)}</span>' for p in pills if p)
    pills_html += f'<span class="pill cert">{html.escape(c["cert"])}</span>'
    who = c["institution"] + (f" · {c['instructors']}" if c["instructors"] else "")
    new = '<span class="mono new">NEW</span>' if c.get("new") else ""
    blurb = f'<p class="bl">{html.escape(c["blurb"])}</p>' if c["blurb"] else '<p class="bl"></p>'
    return (f'<article class="{cls}"><div class="pv mono"><span>{html.escape(c["provider"])}</span>{new}</div>'
            f'<h3>{html.escape(c["title"])}</h3><p class="who">{html.escape(who)}</p>{blurb}'
            f'<div class="pills">{pills_html}</div>'
            f'<a class="go" href="{html.escape(c["url"])}" target="_blank" rel="noopener">Open the course →</a></article>')


def jsonld(items, name, url):
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": name, "url": url,
            "numberOfItems": len(items), "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "item": {
                    "@type": "Course", "name": c["title"], "url": c["url"],
                    "description": c["blurb"] or f'{c["title"]}, a free course from {c["institution"]}.',
                    "provider": {"@type": "Organization", "name": c["institution"].split(" · ")[0]},
                    "isAccessibleForFree": True, "inLanguage": "en",
                    **({"educationalLevel": c["level"]} if c["level"] != "Check level" else {})}}
                for i, c in enumerate(items[:40])]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def hero(kicker, title, lede, stats):
    s = "".join(f'<div class="stat"><b>{html.escape(str(v))}</b><span>{html.escape(k)}</span></div>' for k, v in stats)
    return (f'<header class="hero"><p class="mono">{html.escape(kicker)}</p><h1>{html.escape(title)}</h1>'
            f'<p class="lede">{html.escape(lede)}</p><div class="stats">{s}</div></header>')


def checked_line():
    return f"{TODAY.day} {TODAY:%B %Y}"


def stream_page(key, items, books):
    st = STREAMS[key]
    levels = [l for l in ("beginner", "intermediate", "advanced") if any(slugify(c["level"]) == l for c in items)]
    provs = []
    for c in items:
        p = slugify(c["provider"])
        if p not in provs:
            provs.append(p)
    pnames = {slugify(c["provider"]): c["provider"] for c in items}
    n_new = sum(1 for c in items if c.get("new"))
    n_fc = sum(1 for c in items if "free certificate" in c["cert"].lower() or "free record" in c["cert"].lower())
    countries = sorted({c["country"] for c in items if c["country"]})
    parts = [MARKER, f"<style>{CSS_1L}{filter_css(levels, provs)}</style>", '<div class="avcl google-anno-skip">',
             hero("Avoltium · Free course library · " + st["short"], st["title"], st["intro"],
                  [("free courses", len(items)), ("providers", len(provs)), ("countries", len(countries)),
                   ("last checked", checked_line())])]
    if st["path"]:
        parts.append(f'<div class="note"><p><strong>New to this subject?</strong> Start with our step-by-step '
                     f'<a href="/{st["path"]}/">{html.escape(st["short"])} learning path</a>, which puts the best '
                     f'courses in order with notes from a working engineer. Use this library for everything else.</p></div>')
    parts.append('<div class="note"><p>Every course on this page is free to learn. Details come from each provider and '
                 'every link is checked weekly; a course that stops answering is removed. Certificate terms differ by '
                 'provider, so they are shown on each card.</p></div>')
    # filters (CSS only; works without JavaScript)
    f = ['<input class="f" type="radio" name="lv" id="lv-all" checked>']
    f += [f'<input class="f" type="radio" name="lv" id="lv-{l}">' for l in levels]
    f += ['<input class="f" type="radio" name="pv" id="pv-all" checked>']
    f += [f'<input class="f" type="radio" name="pv" id="pv-{p}">' for p in provs]
    if n_fc >= 3:
        f += ['<input class="f" type="checkbox" id="fc-on">']
    if n_new:
        f += ['<input class="f" type="checkbox" id="nw-on">']
    parts.append("".join(f))
    parts.append('<h2 id="courses">Browse the courses</h2>')
    parts.append('<div class="bar"><span class="lbl mono">Level</span><label class="chip" for="lv-all">All</label>' +
                 "".join(f'<label class="chip" for="lv-{l}">{l.capitalize()}</label>' for l in levels) + "</div>")
    parts.append('<div class="bar"><span class="lbl mono">Provider</span><label class="chip" for="pv-all">All</label>' +
                 "".join(f'<label class="chip" for="pv-{p}">{html.escape(pnames[p])}</label>' for p in provs) + "</div>")
    show = ((f'<label class="chip" for="fc-on">Free certificate only ({n_fc})</label>' if n_fc >= 3 else "") +
            (f'<label class="chip" for="nw-on">New this week ({n_new})</label>' if n_new else ""))
    if show:
        parts.append(f'<div class="bar"><span class="lbl mono">Show</span>{show}</div>')
    parts.append('<div class="grid">' + "".join(card_html(c) for c in items) + "</div>")
    if books:
        parts.append('<h2 id="textbooks">Free textbooks to go with these courses</h2><p class="txt">Open, peer-reviewed '
                     'textbooks from OpenStax (Rice University), free to read online or download as PDF.</p><div class="books">' +
                     "".join(f'<a href="{html.escape(b["url"])}" target="_blank" rel="noopener">{html.escape(b["title"])}</a>'
                             for b in books) + "</div>")
    others = "".join(f'<a class="sc" href="/{v["slug"]}/"><span class="mono">Free courses</span><b>{html.escape(v["short"])}</b></a>'
                     for k2, v in STREAMS.items() if k2 != key)
    parts.append(f'<h2 id="more">More free course libraries</h2><div class="streams">{others}'
                 f'<a class="sc" href="/free-courses/"><span class="mono">All streams</span><b>Free course library</b></a></div>')
    parts.append(faq_html())
    parts.append(jsonld(items, st["title"], f"{SITE_URL}/{st['slug']}/"))
    parts.append("</div>")
    return "".join(parts)


FAQ = [
    ("Are these courses really free?", "Yes, every course here can be studied for free. Some providers charge only "
     "for an optional certificate: NPTEL certificates need a paid, proctored exam, and some MITx and FUN MOOC courses "
     "sell a verified certificate. MIT OpenCourseWare and TU Delft OpenCourseWare give no certificate at all."),
    ("Which courses give a free certificate?", "openHPI gives a free record of achievement to people who pass a course "
     "while it is running; finished openHPI courses stay open as a free self-paced archive. Microsoft Learn gives "
     "trophies on your Learn profile rather than certificates. Each card shows the provider's terms."),
    ("How are courses chosen?", "A script collects free courses from each provider's own public catalogue every week, "
     "keeps the most-used ones per subject, checks that each link still opens and removes any that do not. Avoltium "
     "takes no payment from providers for a place on these pages."),
    ("Which course should I start with?", "Start with a beginner course from a university you trust, finish it, and "
     "work every problem set. For mechanical engineering and AI, our learning paths put the best courses in order."),
]


def faq_html():
    return ('<h2 id="faq">Questions</h2>' + "".join(
        f"<details><summary>{html.escape(q)}</summary><p class=\"txt\">{html.escape(a)}</p></details>" for q, a in FAQ))


def hub_page(per_stream, all_items):
    provs = sorted({c["provider"] for c in all_items})
    countries = sorted({c["country"] for c in all_items if c["country"]})
    uniq_n = len({norm(c["url"]) for c in all_items})
    new = [c for c in all_items if c.get("new")]
    seen, new_u = set(), []
    for c in new:
        if norm(c["url"]) not in seen:
            seen.add(norm(c["url"]))
            new_u.append(c)
    parts = [MARKER, f"<style>{CSS_1L}</style>", '<div class="avcl google-anno-skip">',
             hero("Avoltium · Free course library", HUB["title"],
                  "Free courses from universities and open platforms in " + ", ".join(countries) +
                  ", sorted by engineering stream, with level, length and certificate terms on every card. "
                  "The list is rebuilt from each provider's own catalogue every week.",
                  [("free courses", uniq_n), ("providers", len(provs)), ("countries", len(countries)),
                   ("last checked", checked_line())])]
    cards = "".join(f'<a class="sc" href="/{STREAMS[k]["slug"]}/"><span class="mono">{len(v)} free courses</span>'
                    f'<b>{html.escape(STREAMS[k]["short"])}</b><span class="d">{html.escape(first_sentence(STREAMS[k]["intro"], 150))}</span></a>'
                    for k, v in per_stream.items() if v)
    parts.append(f'<h2 id="streams">Choose a stream</h2><div class="streams">{cards}</div>')
    parts.append('<div class="note"><p>Want a guided route instead of a library? Our step-by-step '
                 '<a href="/mechanical-engineering-learning-path/">Mechanical Engineering</a> and '
                 '<a href="/ai-for-engineers-learning-path/">AI for Engineers</a> learning paths put the best courses in '
                 'order, and <a href="/ai-courses/">Avoltium\'s own free AI lessons</a> teach AI with engineering examples.</p></div>')
    if new_u:
        parts.append(f'<h2 id="new">New this week</h2><div class="grid">' + "".join(card_html(c) for c in new_u[:12]) + "</div>")
    else:
        top = []
        for k, v in per_stream.items():
            top += v[:2]
        parts.append('<h2 id="popular">Popular right now</h2><div class="grid">' + "".join(card_html(c) for c in top[:12]) + "</div>")
    rows = "".join(f"<tr><td><strong>{html.escape(p)}</strong></td><td>{html.escape(PROVIDERS[p][0])}</td>"
                   f"<td>{html.escape(PROVIDERS[p][1])}</td><td>{sum(1 for c in all_items if c['provider'] == p)}</td></tr>"
                   for p in provs)
    parts.append('<h2 id="providers">Where the courses come from</h2><div class="txt"><table><tr><th>Provider</th>'
                 f'<th>Country</th><th>Cost and certificate</th><th>Courses listed</th></tr>{rows}</table></div>')
    parts.append(faq_html())
    parts.append(jsonld(new_u or all_items, HUB["title"], f"{SITE_URL}/{HUB['slug']}/"))
    parts.append("</div>")
    return "".join(parts)


# ── WordPress ────────────────────────────────────────────────────────────────

def wp_req(method, route, body=None, params=None, ns="wp/v2"):
    user, pw = os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]
    auth = "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode()
    url = f"{SITE_URL}/?rest_route=/{ns}/{route}" + ("&" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": auth, "User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache",
        **({"Content-Type": "application/json"} if data else {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def load_check(url, marker=None):
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(f"{url}{sep}_ts={int(time.time())}", headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=90) as r:
        body = r.read().decode("utf-8", "replace")
        ok = r.status == 200 and (marker is None or marker in body)
        return ok, r.status, round(time.time() - t, 1), len(body) // 1024


def upsert(slug, title, desc, content):
    ex = wp_req("GET", "pages", params={"slug": slug, "status": "publish,draft,private,pending",
                                        "context": "edit", "_fields": "id,status,content"})
    if ex and MARKER not in (ex[0].get("content") or {}).get("raw", ""):
        log(f"{slug}: a page with this slug exists and was not made by the library; leaving it alone")
        return None
    body = {"title": title, "slug": slug, "content": content, "status": "publish", "comment_status": "closed"}
    r = wp_req("POST", f"pages/{ex[0]['id']}" if ex else "pages", body)
    log(f"{slug}: {'updated' if ex else 'created'} id={r.get('id')} status={r.get('status')} {r.get('link')}")
    try:
        wp_req("POST", "tweaks/meta", {"id": r["id"], "meta": {"rank_math_description": desc}}, ns="av/v1")
    except Exception as e:
        log(f"{slug}: description not set ({e})")
    return r.get("link") or f"{SITE_URL}/{slug}/"


def purge():
    try:
        wp_req("POST", "purge", {}, ns="av/v1")
        log("page cache purged")
    except Exception as e:
        log(f"cache purge skipped ({e})")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated page slugs to write")
    ap.add_argument("--from-cache", default="", help="rebuild pages from a saved raw.json (no fetching)")
    args = ap.parse_args()
    try:
        state = json.load(open(STATE))
    except Exception:
        state = {}

    courses, report, books, checked = [], {}, [], {}
    if args.from_cache:
        raw = json.load(open(args.from_cache))
        courses, books, checked, report = raw["courses"], raw["books"], raw["alive"], raw.get("report", {})
    for name, fn in ([] if args.from_cache else SOURCES):
        try:
            got = fn()
            courses += got
            report[name] = len(got)
            log(f"{name}: {len(got)} courses")
        except Exception as e:
            report[name] = f"failed: {e}"
            log(f"{name}: FAILED {e}")
    if not args.from_cache:
        try:
            books = collect_openstax()
            log(f"OpenStax: {len(books)} textbooks")
        except Exception as e:
            log(f"OpenStax: FAILED {e}")

    per_stream = {k: pick(courses, k, state) for k in STREAMS}
    # link check every chosen course once (NPTEL pages were already fetched)
    for k, items in per_stream.items():
        keep = []
        for c in items:
            u = norm(c["url"])
            if c["provider"] == "NPTEL" and c.get("blurb") is not None and not c.get("_dead"):
                checked[u] = True
            if u not in checked:
                ok, desc = alive(c["url"])
                checked[u] = ok
                if ok and desc and not c["blurb"] and looks_english(desc):
                    c["blurb"] = desc
                time.sleep(0.3)
            if checked[u]:
                keep.append(c)
            else:
                log(f"dropped (link did not open): {c['url']}")
        per_stream[k] = keep
        log(f"{k}: {len(keep)} courses on the page, {sum(1 for c in keep if c.get('new'))} new, providers "
            f"{sorted({c['provider'] for c in keep})}")

    new_state = dict(state)
    for items in per_stream.values():
        for c in items:
            u = norm(c["url"])
            new_state.setdefault(u, {"first_seen": TODAY.isoformat(), "title": c["title"]})
            new_state[u]["last_seen"] = TODAY.isoformat()
    all_items = [c for v in per_stream.values() for c in v]

    pages = {HUB["slug"]: (HUB["title"], HUB["desc"], hub_page(per_stream, all_items))}
    for k, st in STREAMS.items():
        if len(per_stream[k]) < 12:
            log(f"{k}: only {len(per_stream[k])} courses; page not built this week")
            continue
        b = [x for x in books if k in x["streams"]][:10]
        pages[st["slug"]] = (st["title"], st["desc"], stream_page(k, per_stream[k], b))

    os.makedirs("library_preview", exist_ok=True)
    for slug, (title, _, content) in pages.items():
        with open(f"library_preview/{slug}.html", "w", encoding="utf-8") as fh:
            fh.write("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                     f"<title>{html.escape(title)}</title><body style='margin:0;padding:16px;background:#fff'>{content}</body>")
    json.dump({"sources": report, "pages": {s: len(c) for s, (_, _, c) in pages.items()}},
              open("library_preview/report.json", "w"), indent=1)
    if not args.from_cache:
        json.dump({"courses": courses, "books": books, "alive": checked, "report": report},
                  open("library_preview/raw.json", "w"))
    log("preview written:", ", ".join(pages))
    if not args.execute:
        log("Dry run: nothing changed on the site.")
        return 0

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    order = [HUB["slug"]] + [st["slug"] for st in STREAMS.values()]
    failed = False
    for slug in order:
        if slug not in pages or (only and slug not in only):
            continue
        title, desc, content = pages[slug]
        link = upsert(slug, title, desc, content)
        if not link:
            continue
        purge()
        time.sleep(4)
        for label, url, mk in (("page", link, "avcl"), ("home", SITE_URL + "/", None)):
            try:
                ok, code, secs, kb = load_check(url, mk)
                log(f"check {label}: HTTP {code}, {secs}s, {kb} KB, {'OK' if ok else 'PROBLEM'}")
                failed |= not ok
            except Exception as e:
                log(f"check {label}: FAILED {e}")
                failed = True
        if failed:
            log("Stopping: a page did not load normally after the change.")
            break
    os.makedirs("data", exist_ok=True)
    json.dump(new_state, open(STATE, "w"), indent=0, sort_keys=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
