"""Standards, news and prompt rules (article_sources.py)."""
import datetime as dt
from dataclasses import dataclass

import article_sources as a
import editorial_provenance as e

BODY = ("<p>Test to API 598 and ISO 15848-1 Class AH. Size relief valves to API 520 Part I. "
        "API 61 is not a standard here. Pumps per ANSI/HI 9.6.1 and IEC 62282-2-100. "
        "Also ISO 99999 which does not exist.</p>")


def test_standards_found_in_order_and_exact():
    codes = [s.code for s in a.standards_in(BODY)]
    assert codes == ["API 598", "ISO 15848-1", "API 520", "ANSI/HI 9.6.1", "IEC 62282"]
    assert "API 610" not in codes                       # "API 61" must not match API 610
    assert [s.code for s in a.standards_in("<p>ISO 15848-2 only</p>")] == []


def test_unknown_standards_flagged():
    assert a.unknown_standards(BODY) == ["API 61", "ISO 99999"]


def test_block_lists_standards_and_news():
    @dataclass
    class N:
        title: str; url: str; publisher: str; published: dt.datetime
        def date(self): return "3 Nov 2026"
    news = [N("Valve maker wins order", "https://valvemagazine.com/x", "Valve Magazine", dt.datetime.now())]
    block = e.build_block("Valve Testing to API 598", "Arun", "Chief Engineer", "21 November 2026",
                          body=BODY, news=news)
    assert "Standards used in this article" in block and "Valve Inspection and Testing" in block
    assert "In the news" in block and "valvemagazine.com/x" in block
    assert block.count("API 598") >= 1 and e.BLOCK.search(block)
    # the block's own list is not re-counted when the body already carries one
    assert [s.code for s in a.standards_in(BODY + block)] == [s.code for s in a.standards_in(BODY)]


def test_sector_and_prompt():
    assert a.sector_for("Control Valve Seat Leakage Classes") == "valves"
    assert a.sector_for("NPSH Explained") == "pumps"
    assert a.sector_for("Prompt Engineering, Lesson 2: Roles", "course") == "ai"
    assert a.sector_for("PEM Electrolyser Stack Design", "hydrogen") == "hydrogen"
    rules = a.prompt_rules("valves")
    assert "Benchmarks: how the options compare" in rules and "API 598" in rules
    assert "Benchmarks" not in a.prompt_rules("ai", lesson=True)


def test_news_filters_and_resolves():
    @dataclass
    class It:
        title: str; link: str; publisher: str; published: dt.datetime
        def age_hours(self): return 24
    now = dt.datetime.now(dt.timezone.utc)
    items = [It("Heat pumps sales rise", "https://news.google.com/a", "X", now),
             It("New slurry pump line launched", "https://news.google.com/b", "Pumps & Systems", now),
             It("Pump order unresolved", "https://news.google.com/c", "World Pumps", now)]
    out = a.news_for("Slurry Pump Selection", ["slurry pump"], "pumps",
                     fetch=lambda name, url: items,
                     resolve=lambda u: "https://pumpsandsystems.com/b" if u.endswith("/b") else None)
    assert [n.url for n in out] == ["https://pumpsandsystems.com/b"]


def test_edition_years_match():
    body = "<p>ASME B16.34-2020, ANSI/HI 14.6-2016 and ISO 22734:2019.</p>"
    assert [x.code for x in a.standards_in(body)] == ["ASME B16.34", "ANSI/HI 14.6", "ISO 22734"]
    assert a.unknown_standards(body) == []
