"""Turn category slugs into WordPress IDs, creating the category on first use.

The new clusters (21 Nov 2026) need categories the site did not have:
Design & Manufacturing, Testing & Quality, Supply Chain & Procurement, AI News
and AI Courses. Topic lists name them by slug; the first post that needs one
creates it under the right parent. Integer IDs pass through untouched.
"""
from __future__ import annotations

import requests

# slug -> (name, parent ID, description)
DEFS = {
    "design-manufacturing": ("Design & Manufacturing", 59,
                             "Mechanical design, manufacturing processes and assembly for pumps, "
                             "valves and industrial equipment."),
    "testing-quality": ("Testing & Quality", 59,
                        "Pressure, leakage, emission, fire, vibration and NDT testing, and quality "
                        "control for industrial equipment."),
    "supply-chain": ("Supply Chain & Procurement", 59,
                     "Sourcing, supplier qualification, inspection, certificates, lead time and "
                     "spares for engineered equipment."),
    "ai-news": ("AI News", 90, "A weekly briefing on AI news that matters to engineers."),
    "ai-courses": ("AI Courses", 90,
                   "Free, self-paced courses: AI for engineers, prompt engineering and AI "
                   "engineering basics."),
}

_cache: dict[str, int] = {}


def resolve(categories, wp_url: str, auth, session=requests) -> list[int]:
    """IDs for a mix of IDs and slugs. A slug that cannot be resolved is skipped, never fatal."""
    out = []
    for c in categories or []:
        if isinstance(c, int):
            out.append(c)
            continue
        cid = _cache.get(c) or _lookup_or_create(str(c), wp_url, auth, session)
        if cid:
            _cache[c] = cid
            out.append(cid)
    return list(dict.fromkeys(out)) or [59]


def _lookup_or_create(slug: str, wp_url: str, auth, session) -> int | None:
    base = f"{wp_url.rstrip('/')}/wp-json/wp/v2/categories"
    try:
        r = session.get(base, params={"slug": slug, "_fields": "id"}, auth=auth, timeout=30)
        if r.status_code == 200 and r.json():
            return int(r.json()[0]["id"])
        name, parent, desc = DEFS.get(slug, (slug.replace("-", " ").title(), 0, ""))
        r = session.post(base, json={"name": name, "slug": slug, "parent": parent,
                                     "description": desc}, auth=auth, timeout=30)
        if r.status_code in (200, 201):
            print(f"Created category '{name}' ({slug}).", flush=True)
            return int(r.json()["id"])
        # A race or an existing term with another slug: WordPress says so with its ID.
        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        term = (data.get("data") or {}).get("term_id")
        return int(term) if term else None
    except Exception as exc:
        print(f"Category {slug!r} not resolved ({exc}).", flush=True)
        return None
