"""Tests for the pumps/valves/water cluster, topic alternation and infographics.

Run: python -m pytest -q test_pvw_topics.py
"""
import os

# generate_article exits at import without these; nothing is called for real.
for k, v in {"WP_URL": "https://example.test", "WP_USERNAME": "u",
             "WP_APP_PASSWORD": "p", "GEMINI_API_KEY": "k"}.items():
    os.environ.setdefault(k, v)

import diagrams  # noqa: E402
import generate_article as g  # noqa: E402
import pvw_topics as P  # noqa: E402

PUBLISHED = [  # newest first, as WordPress returns them (18 Nov 2026 state)
    ("Fuel Cell Balance of Plant: Subsystems Explained", "2026-11-18T17:55:07"),
    ("PEM Electrolyser Balance of Plant: Component Guide", "2026-11-16T18:48:00"),
    ("Natural Hydrogen Explained: Origin, Exploration, Purity", "2026-11-14T20:33:50"),
    ("AEM Water Electrolysis Explained for Engineers", "2026-11-13T18:57:21"),
    ("How to Size an Electrolyzer for an Industrial Plant", "2026-11-12T17:55:00"),
    ("Some Older Post Not In The Backlog", "2026-10-01T10:00:00"),
]


def _posts(rows=PUBLISHED):
    return [{"title": t, "norm": g._normalize_title(t), "date": d} for t, d in rows]


def test_every_ordered_topic_exists_and_has_an_infographic():
    for title in P.PVW_ORDER:
        assert title in g.TOPICS, title
        if title not in ("DFMEA for Mechanical Engineers: A Practical Guide",
                         "Value Engineering (VA/VE) for Industrial Equipment"):
            assert g.TOPICS[title].get("infographic") is not None, title


def test_new_topics_are_all_scheduled_and_categorised():
    for title, spec in P.NEW_TOPICS.items():
        assert title in P.PVW_ORDER, title
        assert spec["categories"] and spec["categories"][-1] == 59
        assert spec["query"] and spec["image_prompt"]
    assert len(P.NEW_TOPICS) >= 30


def test_every_infographic_renders_full_size():
    figs = [s["infographic"] for s in P.NEW_TOPICS.values()] + list(P.EXISTING_INFOGRAPHICS.values())
    for fig in figs:
        im = diagrams.render_any(fig)
        assert im.size == (diagrams.WIDTH * diagrams.SCALE, diagrams.HEIGHT * diagrams.SCALE), fig.title
        assert len(fig.title) <= 60, fig.title


def test_after_a_hydrogen_post_the_next_is_pumps_valves_water():
    topic, reason = g.choose_topic(_posts(), today="2026-11-19")
    assert topic == "NPSH Explained: How to Avoid Pump Cavitation", reason


def test_after_an_engineering_post_the_next_is_not_engineering():
    # 21 Nov 2026: engineering (pumps/valves, design-to-supply) alternates
    # with the other clusters (hydrogen, AI course lesson, AI guide).
    rows = [("NPSH Explained: How to Avoid Pump Cavitation", "2026-11-19T10:20:00")] + PUBLISHED
    topic, _ = g.choose_topic(_posts(rows), today="2026-11-20")
    assert g.cluster_of(topic) in g.OTHER


def test_once_a_day_guard_and_force():
    topic, reason = g.choose_topic(_posts(), today="2026-11-18")
    assert topic is None and "already posted today" in reason
    topic, _ = g.choose_topic(_posts(), today="2026-11-18", force=True)
    assert topic == "NPSH Explained: How to Avoid Pump Cavitation"


def test_html_entities_in_titles_still_match():
    rows = [("Pump and Valve Procurement: From Enquiry to FAT", "2026-11-19T10:00:00")]
    posts = [{"title": t, "norm": g._normalize_title(t), "date": d} for t, d in rows]
    topic, _ = g.choose_topic(posts, today="2026-11-20")
    assert topic != "Pump and Valve Procurement: From Enquiry to FAT"


def test_one_cluster_empty_falls_back_to_the_other():
    hydrogen_all = [t for t in g.TOPICS if P.cluster_of(t) == "hydrogen"]
    rows = [(t, "2026-11-01T10:00:00") for t in hydrogen_all]
    rows.insert(0, ("NPSH Explained: How to Avoid Pump Cavitation", "2026-11-02T10:00:00"))
    topic, reason = g.choose_topic(_posts(rows), today="2026-11-20")
    assert P.cluster_of(topic) == "pvw", reason


def test_infographic_goes_before_the_second_h2():
    html = "<div>insight</div><p>a</p><h2>One</h2><p>b</p><h2>Two</h2><p>c</p>"
    out = g.insert_infographic(html, "https://x.test/f.png", "Infographic: T", "Cap")
    assert out.index("<figure") > out.index("<h2>One</h2>")
    assert out.index("<figure") < out.index("<h2>Two</h2>")
    assert 'alt="Infographic: T"' in out


def test_prompt_carries_the_figure_only_for_pvw_topics():
    p = g.build_gemini_prompt("Centrifugal Pump Selection: A Step-by-Step Guide")
    assert "Selecting a centrifugal pump in six steps" in p and "G. The site places" in p
    h = g.build_gemini_prompt("Hydrogen Refuelling Station Design Basics")
    assert "G. The site places" not in h
