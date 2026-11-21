#!/usr/bin/env python3
"""Free AI courses on avoltium.in: lesson-by-lesson series, with a course page.

Arun asked (21 Nov 2026) for courses in the AI section that make better
engineers and AI students, and that anyone interested in AI engineering or
prompt engineering can follow. Three self-paced courses:

  * AI for Engineers        — what AI is and how to use it on real engineering work
  * Prompt Engineering      — getting reliable, checkable answers from AI assistants
  * AI Engineering Basics   — building simple AI applications with Python

Each lesson is a normal post written by the daily generator on "course" days
(generate_article.choose_topic), in the "AI Courses" category, with lesson
goals, plain-English teaching, a hands-on exercise and a short quiz. Every
lesson links to the course page and to its previous lesson; when a lesson is
published, the previous one gains a "Next lesson" link. The course page
(/ai-courses/) lists every lesson, linked once it is live.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

CATEGORIES = ["ai-courses", 90]
HUB_SLUG = "ai-courses"
HUB_TITLE = "Free AI Courses for Engineers"
NAV_START, NAV_END = "<!-- avoltium:course-nav -->", "<!-- /avoltium:course-nav -->"


@dataclass
class Lesson:
    title: str            # lesson name, without the course prefix
    query: str            # search query it answers
    goals: list           # three things the reader can do after the lesson
    code: bool = False    # include a short Python example


@dataclass
class Course:
    slug: str
    name: str
    audience: str
    blurb: str
    lessons: list = field(default_factory=list)


COURSES = [
    Course(
        "ai-for-engineers", "AI for Engineers",
        "Practising engineers and engineering students. No coding needed until lesson 4.",
        "What AI and machine learning really are, where they help on engineering work, and how "
        "to check their answers against physics and standards.",
        [
            Lesson("What AI, Machine Learning and LLMs Really Are", "what is ai and machine learning",
                   ["Tell AI, machine learning and LLMs apart", "Name three engineering tasks each suits",
                    "Spot claims about AI that are hype"]),
            Lesson("How Machine Learning Learns from Data", "how does machine learning work",
                   ["Explain training, validation and testing", "Recognise overfitting",
                    "Pick the right kind of model for a problem"]),
            Lesson("Engineering Data for AI: Sensors, Logs and Labels", "data for machine learning engineering",
                   ["List the data a plant already has", "Clean and label it well enough to learn from",
                    "Avoid the common data traps"]),
            Lesson("Your First Engineering Model in Python", "python machine learning example engineering",
                   ["Load a small dataset", "Fit and test a regression model",
                    "Read the error in engineering units"], code=True),
            Lesson("Classification and Anomaly Detection for Equipment Health",
                   "anomaly detection machine learning equipment",
                   ["Tell classification from anomaly detection", "Set a sensible alarm threshold",
                    "Measure false alarms and misses"], code=True),
            Lesson("Using AI Assistants Safely for Engineering Work", "using chatgpt for engineering",
                   ["Know what not to paste into an AI tool", "Get calculations you can check",
                    "Record AI use in a deliverable"]),
            Lesson("Checking AI Results Against Physics and Standards", "validate machine learning model engineering",
                   ["Run sanity checks on units and limits", "Compare with a hand calculation",
                    "Decide when not to trust a model"]),
            Lesson("Taking an AI Project from Pilot to Plant", "ai project implementation manufacturing",
                   ["Write a one-page AI project charter", "Plan data, people and sign-off",
                    "Measure whether it paid off"]),
        ],
    ),
    Course(
        "prompt-engineering", "Prompt Engineering",
        "Anyone who uses ChatGPT, Gemini, Claude or similar tools at work. No coding needed.",
        "How to write prompts that get accurate, well-formatted and checkable answers, and how "
        "to test and improve them.",
        [
            Lesson("How a Prompt Works: Tokens, Context and Instructions", "how do prompts work",
                   ["Explain tokens and the context window", "See why wording changes answers",
                    "Keep long conversations on track"]),
            Lesson("The Anatomy of a Good Prompt", "how to write a good prompt",
                   ["Use role, goal, context, format and limits", "Rewrite a vague prompt into a clear one",
                    "Ask for units and assumptions"]),
            Lesson("Few-Shot Prompting: Teaching by Example", "few shot prompting",
                   ["Write good examples", "Choose how many examples to give",
                    "Avoid examples that bias the answer"]),
            Lesson("Step-by-Step Reasoning and Structured Output", "structured output prompting",
                   ["Ask for reasoning you can check", "Get tables and JSON reliably",
                    "Split a big task into steps"]),
            Lesson("Prompts for Documents: Summarise, Extract and Compare", "prompts for summarizing documents",
                   ["Summarise long reports without losing numbers", "Extract data into tables",
                    "Compare two specifications"]),
            Lesson("Testing and Improving Prompts Systematically", "prompt testing evaluation",
                   ["Build a small test set", "Score answers consistently",
                    "Improve a prompt one change at a time"]),
        ],
    ),
    Course(
        "ai-engineering-basics", "AI Engineering Basics",
        "Students and engineers who want to build AI applications. Basic Python helps.",
        "How AI applications are built: calling a model from code, search over your own "
        "documents, tools and agents, testing, cost and deployment.",
        [
            Lesson("What an AI Engineer Does", "what does an ai engineer do",
                   ["Describe the AI engineer's job", "Know the skills it needs",
                    "Plan a learning path"]),
            Lesson("Calling a Language Model API from Python", "call llm api python",
                   ["Make a first API call", "Control length and randomness",
                    "Keep API keys safe"], code=True),
            Lesson("Embeddings and Vector Search Explained", "embeddings vector search explained",
                   ["Explain what an embedding is", "Search text by meaning",
                    "Choose a similarity measure"], code=True),
            Lesson("Building a RAG Assistant over Your Documents", "build rag application python",
                   ["Chunk and index documents", "Answer with citations",
                    "Stop answers that are not in the documents"], code=True),
            Lesson("Tool Use and AI Agents", "llm tool use agents",
                   ["Let a model call a function", "Design safe tools",
                    "Know when an agent is overkill"], code=True),
            Lesson("Evaluating LLM Applications", "llm evaluation methods",
                   ["Build an evaluation set", "Score answers automatically and by hand",
                    "Track quality over time"], code=True),
            Lesson("Cost, Speed and Privacy Trade-offs", "llm cost optimization",
                   ["Estimate token costs", "Pick a model for the job",
                    "Keep sensitive data safe"]),
            Lesson("Deploying and Monitoring an AI Application", "deploy llm application",
                   ["Ship a small AI app", "Log and monitor it",
                    "Handle failures gracefully"], code=True),
        ],
    ),
]


def post_title(course: Course, n: int) -> str:
    return f"{course.name}, Lesson {n}: {course.lessons[n - 1].title}"


def lessons_in_order() -> list[str]:
    """Lessons interleaved across courses, so all three courses move forward together."""
    out, i = [], 0
    while any(i < len(c.lessons) for c in COURSES):
        for c in COURSES:
            if i < len(c.lessons):
                out.append(post_title(c, i + 1))
        i += 1
    return out


COURSE_ORDER = lessons_in_order()


def lesson_info(title: str):
    """(course, lesson number) for a lesson post title, else None."""
    for c in COURSES:
        for n in range(1, len(c.lessons) + 1):
            if post_title(c, n) == title:
                return c, n
    return None


def topics() -> dict:
    """Backlog entries for generate_article.TOPICS."""
    out = {}
    for c in COURSES:
        for n, ls in enumerate(c.lessons, 1):
            out[post_title(c, n)] = {
                "query": ls.query,
                "image_query": [],
                "image_prompt": "clean modern 3D illustration of a learning workspace with an AI "
                                "network and engineering drawings, no text, no logos",
                "categories": CATEGORIES,
                "course": c.slug,
                "cover": {"kind": "course", "keyword": ls.title if len(ls.title) <= 40 else c.name},
            }
    return out


def merge_into(topics_dict: dict) -> dict:
    for k, v in topics().items():
        topics_dict.setdefault(k, v)
    return topics_dict


def lesson_prompt(title: str) -> str:
    """The extra brief for a lesson, added to the main drafting prompt."""
    c, n = lesson_info(title)
    ls = c.lessons[n - 1]
    prev = c.lessons[n - 2].title if n > 1 else None
    nxt = c.lessons[n].title if n < len(c.lessons) else None
    code = ("Include one short, complete Python example (under 30 lines) in "
            "<pre><code>...</code></pre>, explained line by line in plain English. Use only the "
            "standard library, numpy, pandas or scikit-learn, or the official SDK the lesson is about. "
            "Never write a real API key; read it from an environment variable. Do not use the "
            "backslash character anywhere, including in code.") if ls.code else \
        "No code in this lesson."
    return f"""
=== THIS IS A COURSE LESSON ===
Course: "{c.name}" (lesson {n} of {len(c.lessons)}). Audience: {c.audience}
{"The previous lesson was: " + prev + "." if prev else "This is the first lesson of the course."}
{"The next lesson will be: " + nxt + "." if nxt else "This is the last lesson of the course."}
Write it as a lesson a learner follows, not a reference article:
- Right after the Key points list, add <h2>What you will learn</h2> with a <ul> of exactly
  these goals: {"; ".join(ls.goals)}.
- Teach one idea at a time, building from the simplest case. Use an engineering example
  (pumps, valves, plant data, design reviews) wherever it helps.
- {code}
- Add <h2>Try it yourself</h2>: a short hands-on exercise (3-5 numbered steps in an <ol>) a
  learner can do in 15-30 minutes, with what a good result looks like.
- Add <h2>Quick quiz</h2>: 3 questions, each an <h3>, each followed by a <p> starting
  "<strong>Answer:</strong>".
- Do not add "Checklist for engineers" for lessons; keep the Frequently asked questions section.
- Do not write links or "next lesson" text yourself; the site adds course navigation.
"""


def nav_block(title: str, hub_url: str, prev_link: tuple | None, next_link: tuple | None) -> str:
    """Course navigation shown at the end of a lesson."""
    c, n = lesson_info(title)
    e = html.escape
    parts = [NAV_START,
             '<div style="border: 1px solid #d1d5db; border-left: 4px solid #1f6f4a; padding: 14px 16px; '
             'margin: 28px 0; background-color: #f8fafc;">',
             f'<p style="margin: 0 0 6px;"><strong>{e(c.name)}</strong> · Lesson {n} of {len(c.lessons)} · '
             f'<a href="{e(hub_url, quote=True)}">All free AI courses</a></p>']
    links = []
    if prev_link:
        links.append(f'← Previous: <a href="{e(prev_link[1], quote=True)}">{e(prev_link[0])}</a>')
    if next_link:
        links.append(f'Next: <a href="{e(next_link[1], quote=True)}">{e(next_link[0])}</a> →')
    if links:
        parts.append(f'<p style="margin: 0;">{" &nbsp;|&nbsp; ".join(links)}</p>')
    parts += ["</div>", NAV_END]
    return "".join(parts)


def replace_nav(content: str, new_nav: str) -> str:
    """Swap an existing nav block for a new one (or append it)."""
    pat = re.compile(re.escape(NAV_START) + r".*?" + re.escape(NAV_END), re.S)
    if pat.search(content):
        return pat.sub(lambda _: new_nav, content, count=1)
    return content + "\n" + new_nav


def hub_html(published: dict[str, str]) -> str:
    """The course page: every course and lesson, linked when live. `published`: title -> URL."""
    e = html.escape
    out = [
        '<div style="background-color: #f8f9fa; border-left: 4px solid #1f6f4a; padding: 15px; '
        'margin-bottom: 20px;"><strong>Free, self-paced AI courses</strong> from Avoltium for engineers, '
        "students and anyone who wants to use AI well at work: AI for engineering, prompt engineering "
        "and building AI applications. Each lesson takes 20-40 minutes and ends with an exercise and "
        "a short quiz.</div>",
        "<p>Start with <em>AI for Engineers</em> if you are new to AI. Take <em>Prompt Engineering</em> "
        "alongside it if you already use ChatGPT, Gemini or Claude. Move to <em>AI Engineering Basics</em> "
        "when you want to build your own tools. New lessons are added every week.</p>",
    ]
    for c in COURSES:
        live = sum(1 for n in range(1, len(c.lessons) + 1) if post_title(c, n) in published)
        out.append(f"<h2>{e(c.name)}</h2>")
        out.append(f"<p>{e(c.blurb)}</p><p><strong>Who it is for:</strong> {e(c.audience)} "
                   f"<strong>Lessons:</strong> {len(c.lessons)} ({live} published).</p>")
        out.append("<ol>")
        for n in range(1, len(c.lessons) + 1):
            t = post_title(c, n)
            name = c.lessons[n - 1].title
            if t in published:
                out.append(f'<li><a href="{e(published[t], quote=True)}">{e(name)}</a></li>')
            else:
                out.append(f'<li>{e(name)} <em style="color: #6b7280;">(coming soon)</em></li>')
        out.append("</ol>")
    out.append("<h2>About these courses</h2><p>The courses are written by Avoltium, an independent "
               "engineering and AI consultancy, and reviewed by a practising engineer. They are free. "
               "For training tailored to your team, contact Avoltium.</p>")
    return "\n".join(out)
