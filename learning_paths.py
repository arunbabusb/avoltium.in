#!/usr/bin/env python3
"""Learning paths on avoltium.in: curated course pages by engineering stream.

Arun (29 Nov 2026): engineering and AI learning paths with links to the world's
free and top courses, with Avoltium's recommendations and (later) affiliate links.

Stage 1 (this file): the Mechanical Engineering path, saved as a WordPress
DRAFT only. Nothing is public until Arun approves it. Every course link was
checked against the provider's own page on 29 Nov 2026. Links are plain for now;
affiliate links are swapped in later through AFFILIATE (provider -> tracking URL).

Dry run by default: writes learning_preview/<slug>.html and changes nothing.
--execute creates or updates the page as a draft (never publishes).
"""
from __future__ import annotations

import argparse
import html
import os
import sys

os.environ.setdefault("SITE", "avoltium")
from legal_pages import C, CSS, WP, wp, site_logo  # noqa: E402  (shared styling and WordPress helper)

import datetime as _dt
UPDATED = f"{_dt.date.today().day} {_dt.date.today():%B %Y}"
AFFILIATE: dict = {}  # e.g. {"coursera": "https://...tracking-url"}; empty = plain links

# (title, provider, url, cost, who it suits, Avoltium note)
MECH_PATH = [
    ("Beginner: build the foundations", [
        ("Engineering Thermodynamics", "NPTEL · IIT Madras (Prof. V. Raghavan)",
         "https://nptel.ac.in/courses/112106320", "Free",
         "First-level thermodynamics for mechanical, chemical and aerospace students; also useful for GATE.",
         "Start here if you want an Indian-syllabus course with worked tutorials."),
        ("Introduction to Fluid Mechanics and Fluid Engineering", "NPTEL · IIT Kharagpur (Prof. S. Chakraborty)",
         "https://nptel.ac.in/courses/112105183", "Free",
         "Fluid properties, statics, kinematics and flow analysis, taught from first principles.",
         "The base for pumps, valves and piping work. Do it before any pump design course."),
        ("Introduction to Thermodynamics: Transferring Energy from Here to There", "Coursera · University of Michigan",
         "https://www.coursera.org/learn/thermodynamics-intro", "Free to learn (audit where offered); certificate is paid",
         "Beginner level, 8 modules, quizzes with practice problems. Good for energy-systems thinking.",
         "A lighter, more visual alternative to the NPTEL course. Check the page for the current audit and certificate options."),
    ]),
    ("Intermediate: strength, heat and machine design", [
        ("Mechanics & Materials I (2.001)", "MIT OpenCourseWare",
         "https://ocw.mit.edu/courses/2-001-mechanics-materials-i-fall-2006/", "Free (no certificate)",
         "Statics and the mechanics of deformable solids: rods, shafts, beams and trusses, with problem sets.",
         "The most rigorous free course on stress and deflection. Do the problem sets, not just the lectures."),
        ("Mechanics of Materials I: Stress & Strain and Axial Loading", "Coursera · Georgia Tech (Dr. Wayne Whiteman, PE)",
         "https://www.coursera.org/learn/mechanics-1/", "Free to learn where audit is offered; certificate is paid",
         "Stress, strain, Mohr's circle and axial loading, in short modules with quizzes.",
         "A friendlier start than MIT if your mechanics is rusty. Continue to Parts II to IV for torsion, bending and buckling."),
        ("Fundamentals of Heat Transfer", "NPTEL · IIT Kharagpur (Prof. Somnath Roy)",
         "https://nptel.ac.in/courses/112105771", "Free (paid proctored exam for the NPTEL certificate)",
         "Conduction, convection and radiation, with problem-solving practice. Needs fluid mechanics and thermodynamics first.",
         "Essential for heat exchangers, electrolysers and cooling systems."),
        ("Design of Machine Elements I", "NPTEL · IIT Kharagpur (Prof. B. Maiti)",
         "https://nptel.ac.in/courses/112105124", "Free",
         "Design philosophy, stresses in machine parts, failure theories, fatigue, shafts and springs.",
         "The bridge from textbook stress analysis to designing real parts with a factor of safety."),
    ]),
    ("Advanced: design, simulation and real systems", [
        ("Elements of Mechanical Design (2.72)", "MIT OpenCourseWare",
         "https://ocw.mit.edu/courses/2-72-elements-of-mechanical-design-spring-2009/", "Free (no certificate)",
         "Bearings, springs, gears, cams and mechanisms, with a build-and-test design project.",
         "Shows how to combine mechanics, materials and manufacturing into one working machine."),
        ("Mechanics of Materials IV: Deflections, Buckling, Combined Loading & Failure Theories", "Coursera · Georgia Tech",
         "https://www.coursera.org/learn/materials-structures", "Free to learn where audit is offered; certificate is paid",
         "Deflections, buckling, combined loading and failure theories.",
         "Take this before doing finite element analysis, so you can sanity-check what the software tells you."),
    ]),
]


AI_PATH = [
    ("Beginner: Python and the basic ideas", [
        ("Python and Intro to Machine Learning (Kaggle Learn)", "Kaggle",
         "https://www.kaggle.com/learn", "Free, with a free certificate of completion",
         "Short in-browser micro-courses with nothing to install. Python, pandas, then Intro to Machine Learning (how models work, validation, overfitting, random forests).",
         "The fastest way to write your first working model. Needs a free Kaggle account to save work and get certificates."),
        ("CS50's Introduction to Programming with Python", "Harvard University",
         "https://cs50.harvard.edu/python/", "Free to learn; a free certificate or a paid verified certificate through edX",
         "Ten weeks of Python for people with or without programming experience: functions, loops, files, tests.",
         "Choose this if you have never programmed. Do the problem sets, not just the lectures."),
        ("Machine Learning Crash Course", "Google",
         "https://developers.google.com/machine-learning/crash-course", "Free",
         "Animated videos, interactive visuals and exercises covering regression, classification, neural networks and large language models.",
         "Good for intuition. Google expects some Python, NumPy and pandas before you start, so do the Kaggle or CS50 course first."),
    ]),
    ("Intermediate: machine learning properly", [
        ("Machine Learning Specialization", "DeepLearning.AI and Stanford Online (Andrew Ng) on Coursera",
         "https://www.coursera.org/specializations/machine-learning-introduction", "Free to preview; certificate is paid",
         "Three beginner-level courses: supervised learning, neural networks and decision trees, then unsupervised learning and reinforcement learning.",
         "The standard first serious ML course, with little maths needed. Check the page for current audit and certificate options."),
        ("Machine Learning for Engineering and Science Applications", "NPTEL · IIT Madras (Prof. Balaji Srinivasan)",
         "https://nptel.ac.in/courses/106106198", "Free to watch; optional paid exam for the NPTEL certificate",
         "Taught by a mechanical engineering professor, with engineering examples. Expects multivariable calculus, linear algebra, probability, statistics and some Python.",
         "The best fit for working engineers because the examples are engineering problems, not website clicks."),
    ]),
    ("Advanced: deep learning and AI systems", [
        ("Practical Deep Learning for Coders", "fast.ai",
         "https://course.fast.ai/", "Free",
         "A hands-on course for people with some coding experience who want to apply deep learning to practical problems.",
         "Learn by building working models first, then the theory underneath."),
        ("CS50's Introduction to Artificial Intelligence with Python", "Harvard University",
         "https://cs50.harvard.edu/ai/", "Free to learn; free or paid verified certificate",
         "A follow-up to CS50x: write your own Python programs using machine learning libraries and core AI principles.",
         "Strong on search, knowledge, uncertainty and optimisation, which suit engineers who like first principles."),
    ]),
]

AI_HOW_TO = [
    "<strong>Learn Python first.</strong> Almost every AI course expects it. A few weeks of Python saves months of confusion later.",
    "<strong>Use your own engineering data.</strong> Pump curves, test logs or sensor data make better practice projects than textbook examples.",
    "<strong>Check AI against physics.</strong> A model can fit past data and still break the laws of thermodynamics. Always compare its answers with hand calculations and standards.",
    "<strong>Start free.</strong> Pay for a certificate only after you have finished the course and want proof for your CV.",
]

CERT_NOTE = (
    "<strong>About certificates.</strong> Most of these courses are free to learn. An NPTEL certificate needs a paid, "
    "proctored exam when the course is running. Coursera certificates are paid, and audit access varies by course and "
    "country. MIT OpenCourseWare gives no certificate at all. Check each provider's page for the current terms."
)

MECH_HOW_TO = [
    "<strong>Do the problems.</strong> Watching lectures is not learning. Work every problem set and check answers against a textbook.",
    "<strong>Learn in this order:</strong> thermodynamics and fluid mechanics, then mechanics of materials, then heat transfer, then machine design, then simulation.",
    "<strong>Check software with hand calculations.</strong> Simulation tools only give useful answers if you know roughly what the answer should be.",
    "<strong>One course at a time.</strong> Finish one before starting the next. Four half-finished courses teach less than one finished course.",
]


LIBRARY_LINKS = [
    ("free-mechanical-engineering-courses", "Mechanical"), ("free-aerospace-engineering-courses", "Aerospace"),
    ("free-electrical-electronics-courses", "Electrical"), ("free-civil-engineering-courses", "Civil"),
    ("free-chemical-process-engineering-courses", "Chemical and process"),
    ("free-computer-science-it-courses", "Computer science and IT"), ("free-ai-machine-learning-courses", "AI and machine learning"),
]


# ---------------------------------------------------------------------------
# AI agent skills for mechanical engineers (Arun, 15 Dec 2026).
# BaratiLab/mechanical-engineering-skills (Carnegie Mellon, MIT licence):
# 33 skills, 19 of them packaging the Barati Farimani Lab's own papers.
# The descriptions below are Avoltium's own wording, not the repo's text.
# (name, research_backed, what it does, Avoltium note)
# ---------------------------------------------------------------------------
BARATI_REPO = "https://github.com/BaratiLab/mechanical-engineering-skills"
SKILL_PROVIDER = "BaratiLab, Carnegie Mellon"
SKILL_COST = "Free, MIT licence"

SKILLS_DESIGN = [
    ("cadsmith-text-to-cad", True, "Writes a CadQuery model from a part described in words, then measures the result to check it matches.",
     "The quickest way to see whether text-to-CAD is good enough for your parts. Treat it as a first draft, not a drawing."),
    ("query2cad-freecad", True, "Turns a plain-language request into a FreeCAD macro and repairs its own errors when the macro fails.",
     "Useful if your shop already runs FreeCAD, since you keep the native file rather than a one-off export."),
    ("parametric-part-cad", False, "Builds a parametric CadQuery script from a plain-English spec, so the dimensions stay drivable afterwards.",
     "Better than text-to-CAD for production parts: you can change a bore or a wall thickness later without starting again."),
    ("sketch-to-cad", False, "Converts a hand sketch, a photo or frames from a video into a dimensioned CAD model.",
     "Handy for site work, where a part is measured by hand and sketched on paper before anyone opens CAD."),
    ("drawing-gdt-review", False, "Audits an engineering drawing for missing dimensions and geometric tolerancing mistakes.",
     "A cheap second pair of eyes before a drawing goes to a vendor. It will not replace a checker, but it catches the obvious gaps."),
    ("linkage-synthesis", True, "Designs a four-bar or six-bar linkage that follows a motion path you specify.",
     "A genuinely hard textbook problem. Worth trying on any mechanism where the path matters more than the geometry."),
    ("rocketsmith", True, "Supports high-power rocket design: stability margin, fin sizing and flight prediction.",
     "Narrow, but a good example of a skill that carries real domain rules rather than generic advice."),
    ("llm-mechanical-designer", True, "Runs a design loop for trusses: the model proposes structures and finite element analysis ranks them.",
     "The pattern here matters more than trusses. Propose, simulate, rank, repeat is how most optimisation work will be done."),
    ("machine-element-sizing", False, "Sizes bolts, shafts, bearings, springs, gears and welds, with safety factors shown.",
     "The closest thing here to day-to-day design office work. Always check the standard it used against the one your client requires."),
]

SKILLS_ANALYSIS = [
    ("cfd-simulation-setup", True, "Sets up, runs and diagnoses OpenFOAM cases, with physics checks on the result.",
     "OpenFOAM setup is where most beginners lose weeks. This is the skill most likely to save real time."),
    ("stress-field-surrogate", True, "Predicts a full stress field from geometry, supports and loads, far faster than solving it.",
     "For early concept screening, not for a sign-off calculation. Use it to narrow options, then run the real analysis."),
    ("lattice-inverse-design", True, "Finds a printable TPMS or hybrid lattice cell that matches a stiffness you ask for.",
     "Relevant if you are designing for additive manufacturing and want weight out without guessing at cell sizes."),
    ("equation-discovery", True, "Derives a readable equation from test data, aimed at one that still holds outside the test range.",
     "More useful than a black-box fit when you have to defend the result to a client or a reviewer."),
    ("quick-fea", False, "Runs linear static and modal FEA and requires a hand calculation alongside it as a check.",
     "The forced hand check is the best idea in this whole repository. Keep that habit whatever tool you use."),
    ("tolerance-stackup", False, "Does worst-case, RSS and Monte Carlo tolerance stack-ups.",
     "Boring, error-prone, and exactly the kind of arithmetic worth handing over. Check the assumptions, not the sums."),
    ("thermal-fluids-calc", False, "Calculates pipe pressure drop, heat exchangers and fins using real fluid properties.",
     "Directly useful for pump, piping and process work. Confirm which property database it used before quoting a number."),
    ("material-selection", False, "Ranks materials using performance indices and Ashby charts.",
     "Good for shortlisting. Availability and price in your market will still decide the answer."),
    ("design-review-package", False, "Produces requirements, an FMEA, a bill of materials cost roll-up and a review checklist.",
     "A strong starting template for a design review, especially for a small team with no formal process."),
    ("engineering-calc-report", False, "Turns a set of calculations into a calculation report laid out for sign-off.",
     "Presentation work that eats hours. Just make sure your name on the sign-off means you checked every line."),
]

SKILLS_MANUFACTURING = [
    ("agentscad-fdm-dfam", True, "Adjusts a STEP part so it prints on FDM: orientation, hole shapes and chamfers.",
     "Saves the usual two or three failed prints before a part comes out clean."),
    ("dfm-review", False, "Reviews a design for manufacturability across machining, sheet metal, moulding and additive.",
     "Run this before sending anything out for quotation. Vendor redesign requests are slower than a five-minute check."),
    ("mechanical-teardown", False, "Takes an existing product apart on paper: a costed bill of materials, a design-for-assembly index, a should-cost estimate, repairability and an FMEA, written up as an HTML report.",
     "The most directly commercial skill here. This is competitor teardown and should-cost work that consultancies charge well for."),
    ("image2gcode", True, "Converts a photo or a sketch into G-code for 2D and 2.5D parts.",
     "For simple profiles and engraving. Dry-run the toolpath before you cut anything."),
    ("lpbf-defect-prediction", True, "Predicts keyholing, lack of fusion or balling from the laser settings you plan to use.",
     "Metal powder and machine time are expensive. Screening parameters on screen first is worth real money."),
    ("am-alloy-screening", True, "Estimates alloy properties and ranks how printable they are.",
     "Useful when a client asks whether their preferred alloy can be printed at all."),
    ("sls-process-optimization", True, "Recommends the next batch's SLS settings from the test results of the last one.",
     "Turns trial and error into something closer to a designed experiment."),
    ("meltpool-geometry", True, "Estimates melt-pool depth, width, length and the melting mode.",
     "The physics underneath most laser powder bed defects. Learn this before trusting any defect prediction."),
    ("llm-3d-print-monitor", True, "Watches each printed layer through a camera and makes limited corrections on Klipper printers.",
     "The corrections are deliberately bounded, which is the right design. Do not leave a printer unattended because of it."),
    ("thermal-porosity", True, "Estimates how many pores formed and where, per layer, from thermal images.",
     "In-process quality evidence, which is otherwise only available by cutting the part up."),
    ("lpbf-superres", True, "Turns low-cost webcam layer images into high-resolution images and edge roughness figures.",
     "A way to get useful monitoring data without buying an instrumented machine."),
    ("am-literature-rag", True, "Answers additive manufacturing questions from your own library of papers, with page citations.",
     "The citations are the point. An answer you can trace back to a page is one you can put in a report."),
]

SKILLS_TEACHING = [
    ("worked-problem-generator", False, "Creates textbook-style problems whose solutions are verified by running code.",
     "For teachers and for anyone revising for GATE or a competitive exam who has run out of practice problems."),
    ("mechanics-visuals", False, "Draws free-body diagrams, Mohr's circles, beam diagrams and S-N curves.",
     "Useful for teaching notes and for reports where a clear diagram explains more than a paragraph."),
]


def _skill_cards(group):
    out = []
    for name, research, what, note in group:
        label = SKILL_PROVIDER + (", from a published paper" if research else "")
        out.append((name, label, f"{BARATI_REPO}/tree/main/skills/{name}", SKILL_COST, what, note))
    return out


SKILLS_PATH = [
    ("Design and CAD", _skill_cards(SKILLS_DESIGN)),
    ("Analysis and simulation", _skill_cards(SKILLS_ANALYSIS)),
    ("Manufacturing and 3D printing", _skill_cards(SKILLS_MANUFACTURING)),
    ("Teaching and study", _skill_cards(SKILLS_TEACHING)),
]

SKILLS_HOW_TO = [
    "Start with one skill that matches work you already do, so you can judge the output against something you know.",
    "Check every number. These produce engineering calculations, not answers you can sign without reading.",
    "Prefer the skills that show their working. The ones that force a hand check or give page citations are the ones you can defend.",
    "Keep the underlying tool installed. Several of these need CadQuery, FreeCAD or OpenFOAM on your machine to do anything.",
    "Learn the engineering first. A skill that sizes a shaft is useless if you cannot tell when its answer is wrong.",
]


PAGES = {
    "mechanical-engineering-learning-path": {
        "title": "Mechanical Engineering Learning Path: Best Free and Paid Courses",
        "path": MECH_PATH, "how": MECH_HOW_TO,
        "extra": ('<div class="lp-box"><p><strong>Want more than this path?</strong> Our '
                  '<a href="/free-mechanical-engineering-courses/">free mechanical engineering course library</a> lists '
                  'dozens more free courses from IITs, MIT, TU Delft and others, checked every week.</p></div>'),
        "blurb": "Thermodynamics, fluids, strength of materials, heat transfer and machine design, from first year to simulation.",
        "summary": ("A step-by-step route from first-year basics to design and simulation, built from free courses by IIT, "
                    "MIT and Georgia Tech plus a few paid options. Avoltium is run by a mechanical engineer with 15+ years in "
                    "pumps and hydrogen systems, so the order and notes come from field experience, not a random course list."),
    },
    "ai-agent-skills-for-mechanical-engineers": {
        "title": "AI Agent Skills for Mechanical Engineers: 33 Free Tools from Carnegie Mellon",
        "path": SKILLS_PATH, "how": SKILLS_HOW_TO,
        "link_label": "Open the skill on GitHub",
        "blurb": "Free, open-source agent skills for CAD, FEA, CFD and 3D printing, with the courses that teach the engineering behind them.",
        "extra": ('<div class="lp-box"><p><strong>What these are.</strong> An agent skill is a folder of instructions and '
                  'scripts that teaches an AI coding agent how to do one engineering job properly, instead of answering from '
                  'memory. These come from the Barati Farimani Lab at Carnegie Mellon University and are released under the '
                  'MIT licence, so they are free to use and to adapt. Nineteen of them package the lab\'s own published '
                  'research.</p>'
                  '<p><strong>What you need to run them.</strong> An AI coding agent that supports skills, plus whatever the '
                  'skill itself uses: Python for most, CadQuery or FreeCAD for the CAD ones, OpenFOAM for the CFD one. Install '
                  'them all with <code>npx skills add BaratiLab/mechanical-engineering-skills --all</code>, or pick them one at '
                  'a time by leaving off <code>--all</code>.</p>'
                  '<p><strong>Where to be careful.</strong> These produce calculations, drawings and process settings. None of '
                  'them carries professional liability, and none of them knows which standard your client works to. Use them to '
                  'get to a first answer faster, then check that answer the way you always would.</p></div>'
                  '<div class="lp-box"><p><strong>Courses that teach the engineering behind these skills.</strong> A skill is '
                  'only as good as the engineer reading its output. To size machine elements and review drawings, work through '
                  '<a href="https://nptel.ac.in/courses/112105124" target="_blank" rel="noopener noreferrer">Design of Machine '
                  'Elements I (NPTEL, IIT Kharagpur)</a> and '
                  '<a href="https://ocw.mit.edu/courses/2-72-elements-of-mechanical-design-spring-2009/" target="_blank" '
                  'rel="noopener noreferrer">Elements of Mechanical Design (MIT 2.72)</a>. For the stress and FEA skills, start '
                  'with <a href="https://ocw.mit.edu/courses/2-001-mechanics-materials-i-fall-2006/" target="_blank" '
                  'rel="noopener noreferrer">Mechanics and Materials I (MIT 2.001)</a>. For the CFD and thermal skills, take '
                  '<a href="https://nptel.ac.in/courses/112105183" target="_blank" rel="noopener noreferrer">Introduction to '
                  'Fluid Mechanics (NPTEL, IIT Kharagpur)</a> and '
                  '<a href="https://nptel.ac.in/courses/112105771" target="_blank" rel="noopener noreferrer">Fundamentals of '
                  'Heat Transfer (NPTEL)</a>. For the machine-learning ideas these skills are built on, '
                  '<a href="https://nptel.ac.in/courses/106106198" target="_blank" rel="noopener noreferrer">Machine Learning '
                  'for Engineering and Science Applications (NPTEL, IIT Madras)</a> is the closest fit for engineers.</p>'
                  '<p>Full routes through all of these: the '
                  '<a href="/mechanical-engineering-learning-path/">mechanical engineering learning path</a> and the '
                  '<a href="/ai-for-engineers-learning-path/">AI for engineers learning path</a>. More free courses in the '
                  '<a href="/free-courses/">course library</a>.</p></div>'),
        "summary": ("Thirty-three free, open-source agent skills that give an AI coding agent real mechanical engineering "
                    "practice: text to CAD, linkage synthesis, OpenFOAM setup, tolerance stack-ups, laser powder bed defect "
                    "prediction and more. Nineteen come from published research at Carnegie Mellon. This page explains what "
                    "each one does in plain English, where it helps in real work, and which free courses teach the engineering "
                    "you need to judge its output."),
    },
    "learning-paths": {
        "title": "Engineering Learning Paths", "path": [], "how": [], "extra": "", "hub": True,
        "summary": ("Step-by-step routes through the best free and paid courses for engineers, with Avoltium's notes on "
                    "who each course suits. More streams are added over time."),
    },
    "ai-for-engineers-learning-path": {
        "title": "AI for Engineers: Free and Paid Learning Path",
        "path": AI_PATH, "how": AI_HOW_TO,
        "blurb": "Python first, then machine learning and deep learning, with courses chosen for working engineers.",
        "extra": ('<div class="lp-box"><p><strong>Prefer reading to video?</strong> Avoltium also has its own free, '
                  'lesson-by-lesson course: <a href="/ai-courses/">AI for Engineers on Avoltium</a>. Use it alongside the '
                  'courses below. For more, see the <a href="/free-ai-machine-learning-courses/">free AI and machine '
                  'learning course library</a>, checked every week.</p></div>'),
        "summary": ("A practical route for working engineers and students: Python first, then machine learning, then deep "
                    "learning. Every course below is free to learn, and paid options are only for certificates. The notes "
                    "are written for engineers who are not full-time programmers."),
    },
}


def card(c, link_label="Open the course"):
    title, provider, url, cost, who, note = c
    return (
        f'<div class="lp-box"><h3>{html.escape(title)}</h3>'
        f'<p><strong>{html.escape(provider)}</strong> · {html.escape(cost)}</p>'
        f'<p>{html.escape(who)}</p>'
        f'<p><strong>Avoltium note:</strong> {html.escape(note)}</p>'
        f'<p><a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer sponsored">{html.escape(link_label)}</a></p></div>'
    )


DISCLOSURE = (
    '<div class="lp-box"><p><strong>Disclosure.</strong> Some links on this page may be affiliate links. If you buy '
    'a course through one, Avoltium may earn a commission at no extra cost to you. It never changes which courses '
    "are recommended or how they are ordered. Course details can change, so always confirm the current terms on "
    "the provider's page.</p></div>"
)


def build(logo, slug):
    pg = PAGES[slug]
    PATH, TITLE, HOW_TO = pg["path"], pg["title"], pg["how"]
    body = []
    toc = []
    for i, (heading, courses) in enumerate(PATH, 1):
        hid = f"level-{i}"
        toc.append(f'<li><a href="#{hid}">{html.escape(heading)}</a></li>')
        body.append(f'<h2 id="{hid}">{html.escape(heading)}</h2>'
                    + "".join(card(c, pg.get("link_label", "Open the course")) for c in courses))
    if pg.get("hub"):
        cards = "".join(
            f'<div class="lp-box"><h3>{html.escape(v["title"])}</h3><p>{html.escape(v["blurb"])}</p>'
            f'<p><a href="/{k}/">Open this path</a></p></div>'
            for k, v in PAGES.items() if not v.get("hub"))
        cards += ('<div class="lp-box"><h3>AI for Engineers: free lessons on Avoltium</h3><p>Our own lesson-by-lesson '
                  'course, with exercises and quizzes.</p><p><a href="/ai-courses/">Open the free AI courses</a></p></div>')
        cards += ('<div class="lp-box"><h3>Free course library: courses from around the world</h3><p>Free courses from '
                  'MIT, IITs (NPTEL), TU Delft, openHPI, Microsoft Learn and more, in seven streams, with level, length '
                  'and certificate terms on every course. Checked every week.</p><p>' + " · ".join(
                      f'<a href="/{s}/">{n}</a>' for s, n in LIBRARY_LINKS) + '</p><p><a href="/free-courses/">Browse '
                  'the whole free course library</a></p></div>')
        body.append('<h2 id="paths">Choose a path</h2>' + cards)
        toc.append('<li><a href="#paths">Choose a path</a></li>')
    else:
        toc.append('<li><a href="#how">How to get the most from this path</a></li>')
        body.append('<h2 id="how">How to get the most from this path</h2><ul>' +
                    "".join(f"<li>{x}</li>" for x in HOW_TO) + "</ul>")
    logo_html = (f'<img class="lp-logo" src="{html.escape(logo)}" alt="Avoltium logo" width="160" height="54">'
                 if logo else "")
    toc_html = "" if pg.get("hub") else f'<nav class="lp-toc"><p>On this page</p><ol>{"".join(toc)}</ol></nav>'
    cert_box = "" if pg.get("hub") else f'<div class="lp-box"><p>{CERT_NOTE}</p></div>'
    disclosure = "" if pg.get("hub") else DISCLOSURE
    css = CSS.replace("ACCENT", C["accent"]).replace("SOFT", C["soft"])
    return (
        f'<style>{css}</style>\n<div class="lp google-anno-skip" data-google-anno-skip="true">'
        f'<header class="lp-hero">{logo_html}<div><p class="lp-kicker">Avoltium · Learning Paths</p>'
        f'<h1>{html.escape(TITLE)}</h1><p class="lp-meta">Last checked {UPDATED}</p></div></header>'
        f'<div class="lp-summary"><p>{html.escape(pg["summary"])}</p></div>'
        f'{toc_html}'
        f'{cert_box}{pg["extra"]}'
        f'{"".join(body)}'
        f'{disclosure}</div>'
    )


def timed_get(url):
    import time
    import urllib.request
    t = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        r.read()
        return r.status, round(time.time() - t, 1)


def publish(SLUG):
    existing = wp("GET", "pages", params={"slug": SLUG, "status": "publish,draft", "context": "edit", "_fields": "id,status"})
    if not existing:
        print("No page found; run the draft step first.")
        return 1
    r = wp("POST", f"pages/{existing[0]['id']}", {"status": "publish"})
    print(f"published: id={r.get('id')} status={r.get('status')} link={r.get('link')}")
    for label, url in (("home", WP + "/"), ("page", r.get("link") or f"{WP}/{SLUG}/")):
        try:
            print(f"check {label}: HTTP/time {timed_get(url)}")
        except Exception as e:
            print(f"check {label}: FAILED {e}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--publish", action="store_true", help="publish the existing draft, then check the site")
    ap.add_argument("--refresh", action="store_true", help="rebuild a PUBLISHED page in place (status unchanged)")
    ap.add_argument("--page", default="mechanical-engineering-learning-path", choices=sorted(PAGES))
    args = ap.parse_args()
    SLUG, TITLE = args.page, PAGES[args.page]["title"]
    if args.publish:
        return publish(SLUG)
    if args.refresh:
        ex = wp("GET", "pages", params={"slug": SLUG, "status": "publish", "context": "edit", "_fields": "id"})
        if not ex:
            print("Not published; nothing to refresh.")
            return 1
        r = wp("POST", f"pages/{ex[0]['id']}", {"content": build(site_logo(), SLUG)})
        print(f"refreshed: id={r.get('id')} status={r.get('status')}")
        return 0
    try:
        logo = site_logo()
    except Exception as e:  # preview must work even without WordPress credentials
        print(f"logo lookup skipped: {e}")
        logo = ""
    content = build(logo, SLUG)
    os.makedirs("learning_preview", exist_ok=True)
    with open(f"learning_preview/{SLUG}.html", "w", encoding="utf-8") as fh:
        fh.write("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                 f"<title>{html.escape(TITLE)}</title><body style='margin:0;padding:16px;background:#fff'>{content}</body>")
    print(f"preview written ({len(content)} chars)")
    if not args.execute:
        print("Dry run: nothing changed on the site.")
        return 0
    existing = wp("GET", "pages", params={"slug": SLUG, "status": "publish,draft,private,pending",
                                          "context": "edit", "_fields": "id,status"})
    if existing and existing[0]["status"] == "publish":
        print("Page is already published; refusing to touch a live page from this script.")
        return 1
    if existing:
        r = wp("POST", f"pages/{existing[0]['id']}", {"title": TITLE, "content": content, "status": "draft"})
    else:
        r = wp("POST", "pages", {"title": TITLE, "slug": SLUG, "content": content, "status": "draft"})
    print(f"draft saved: id={r.get('id')} status={r.get('status')} link={r.get('link')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
