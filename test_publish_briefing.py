"""Tests for the weekly pumps/valves/water briefing. No network.

Run: python -m pytest -q test_publish_briefing.py
"""
import datetime as dt
import json

import news_sources
import publish_briefing as b

NOW = dt.datetime.now(dt.timezone.utc)
SOURCE = (
    "Acme Pumps has won a contract to supply 24 vertical turbine pumps for a 150 MLD "
    "water treatment plant in Chennai. The pumps will be built at the company's Coimbatore "
    "works and delivered over 18 months, the firm said on Monday. " * 4
)


def _item(title, hours=10, link="https://news.google.com/rss/articles/X", pub="Trade Weekly"):
    return news_sources.NewsItem(title=title, link=link, publisher=pub,
                                 published=NOW - dt.timedelta(hours=hours), summary="", region="global")


def test_relevance_filters_lookalikes():
    assert b.relevant("Acme wins order for 24 vertical turbine pumps", "pumps")
    assert not b.relevant("Heat pump sales rise in Europe", "pumps")
    assert not b.relevant("Pump company shares hit 52-week high", "pumps")
    assert not b.relevant("New aortic heart valve approved", "valves")
    assert b.relevant("City commissions 150 MLD water treatment plant", "water")


def test_gather_drops_stale_and_duplicate_items():
    feeds = {"pumps": [_item("Acme wins order for 24 vertical turbine pumps"),
                       _item("Acme wins order for 24 vertical turbine pumps in Chennai"),
                       _item("Old pump story from last month", hours=24 * 20)]}

    def fetch(name, url):
        return feeds["pumps"] if "pumps" in name else []

    got = b.gather(fetch=fetch)
    assert len(got) == 1 and "Acme" in got[0].item.title


def test_pick_needs_publisher_text_and_balances_sectors():
    cands = [b.Candidate(_item("Pumping station contract awarded", link="gn://1"), "pumps"),
             b.Candidate(_item("Second pump order", link="gn://2"), "pumps"),
             b.Candidate(_item("Valve maker opens factory", link="gn://3"), "valves")]
    texts = {"https://pub.test/1": SOURCE, "https://pub.test/2": "", "https://pub.test/3": SOURCE}
    chosen = b.pick(cands, resolve=lambda u: u.replace("gn://", "https://pub.test/"),
                    fetch_text=texts.get, want=3)
    assert [c.item.title for c in chosen] == ["Pumping station contract awarded", "Valve maker opens factory"]
    assert all(c.text and c.url.startswith("https://pub.test/") for c in chosen)


def test_pick_skips_items_whose_link_cannot_be_resolved():
    cands = [b.Candidate(_item("Pump order", link="gn://1"), "pumps")]
    assert b.pick(cands, resolve=lambda u: None, fetch_text=lambda u: SOURCE) == []


def test_check_item_accepts_a_clean_paraphrase():
    entry = {"heading": "Chennai plant orders 24 turbine pumps",
             "summary": "A Chennai water plant rated at 150 MLD will receive 24 vertical turbine "
                        "pumps from Acme, made in Coimbatore and shipped across 18 months.",
             "engineer_note": "Large vertical turbine orders put sump design and submergence "
                              "under scrutiny early in the project."}
    assert b.check_item(entry, SOURCE) == []


def test_check_item_rejects_invented_numbers_and_copying():
    bad_num = {"heading": "h", "summary": "Acme will supply 30 pumps.", "engineer_note": "n"}
    assert any("numbers not in source" in p for p in b.check_item(bad_num, SOURCE))
    copied = {"heading": "h", "engineer_note": "n",
              "summary": "The pumps will be built at the company's Coimbatore works and delivered over 18 months."}
    assert any("copies" in p for p in b.check_item(copied, SOURCE))
    note_num = {"heading": "h", "summary": "Acme won a pump order.", "engineer_note": "Expect 5% savings."}
    assert any("note adds numbers" in p for p in b.check_item(note_num, SOURCE))


def test_html_links_come_from_the_feed_not_the_model():
    c = b.Candidate(_item("x", pub="Trade <Weekly>"), "pumps", url="https://publisher.test/a?b=1&c=2", text=SOURCE)
    entry = {"heading": "Head", "summary": "Sum.", "engineer_note": "Note."}
    out = b.build_html("Intro.", [(entry, c)] * 3)
    assert 'href="https://publisher.test/a?b=1&amp;c=2"' in out
    assert "Trade &lt;Weekly&gt;" in out
    assert out.count("Why it matters for engineers") == 3


def test_parse_json_tolerates_fences():
    assert b.parse_json('```json\n{"intro": "i", "items": []}\n```') == {"intro": "i", "items": []}
    assert b.parse_json("no json here") is None


def test_week_label_is_the_coming_sunday():
    assert b.week_label(dt.date(2026, 11, 18)) == "22 November 2026"
    assert b.week_label(dt.date(2026, 11, 22)) == "22 November 2026"


def test_card_renders():
    c = b.Candidate(_item("x"), "water", url="u", text=SOURCE)
    png = b.card([({"heading": "A plant in Chennai orders pumps"}, c)] * 4, "22 November 2026")
    assert png[:4] == b"\x89PNG"


def test_feeds_cover_three_sectors_in_two_editions():
    f = [x for x in b.feeds() if x[1].startswith("Google News — ") and "(" in x[1]]
    assert len(f) == 6 and {s for s, _, _ in f} == {"pumps", "valves", "water"}
    assert all("when%3A7d" in u for _, _, u in f)


def test_trade_press_and_product_feeds_added():
    f = b.feeds()
    names = [n for _, n, _ in f]
    assert "Valve World" in names and "Water & Wastewater Asia" in names
    trade = [u for _, n, u in f if n.endswith("trade press")]
    assert len(trade) == 3 and any("worldpumps.com" in u for u in trade)
    assert sum(n.endswith("new products") for n in names) == 3
    assert {s for s, _, _ in f} == {"pumps", "valves", "water"}


def test_numbers_in_words_are_refused():
    # 18 Nov 2026 live dry run: "three million liters", "sixty-nine million dollar".
    entry = {"heading": "Chennai plant orders turbine pumps",
             "summary": "Acme will supply twenty-four vertical turbine pumps for a Chennai water plant.",
             "engineer_note": "Sump design matters."}
    assert "number written in words" in b.check_item(entry, SOURCE)


def test_heading_numbers_are_checked_too():
    entry = {"heading": "Chennai plant orders 30 pumps",
             "summary": "Acme will supply 24 vertical turbine pumps to a Chennai plant.",
             "engineer_note": "Sump design matters."}
    assert any("numbers not in source" in p for p in b.check_item(entry, SOURCE))


def test_tender_is_not_a_number_word():
    assert not b._NUMBER_WORDS.search("A tender for 24 pumps; tension in the network")



SPEC_SRC = ("The company will supply 200 megawatts of proton exchange membrane electrolysis capacity "
            "for the project in Denmark. Construction is expected to start next year and the plant "
            "will serve a nearby refinery that wants to cut its emissions sharply.")


def test_one_short_spec_phrase_is_allowed():
    s = "It is to deliver 200 megawatts of proton exchange membrane electrolysis capacity to a Danish site."
    assert not b._copy_problem(s, SPEC_SRC)


def test_long_copied_run_is_refused():
    s = "Building is due soon. Construction is expected to start next year and the plant will serve a refinery."
    assert b._copy_problem(s, SPEC_SRC)


def test_two_copied_runs_are_refused():
    s = ("It will supply 200 megawatts of proton exchange membrane electrolysis capacity, and the "
         "plant will serve a nearby refinery that wants lower emissions.")
    assert b._copy_problem(s, SPEC_SRC)


def test_late_run_counts_as_its_scheduled_day():
    # Sunday's catch-up started at 00:11 IST on Monday 23 Nov 2026 and must
    # still be "Week to 22 November", so it sees Sunday's post and stops.
    assert b.week_label(b.run_day(dt.date(2026, 11, 23), 6)) == "22 November 2026"
    assert b.week_label(b.run_day(dt.date(2026, 11, 22), 6)) == "22 November 2026"
    # A Wednesday beat run on Wednesday or a day late keeps Wednesday's label.
    assert b.week_label(b.run_day(dt.date(2026, 11, 25), 2)) == "29 November 2026"
    assert b.week_label(b.run_day(dt.date(2026, 11, 26), 2)) == "29 November 2026"


def test_short_summary_never_cuts_a_word():
    from publish_briefing import short_summary
    intro = ("This week's briefing covers infrastructure and the operational challenges facing municipal "
             "water facilities. We explain what the new effluent rules mean for pump stations and valves.")
    out = short_summary(intro)
    assert out.endswith("water facilities.")
    assert len(out) <= 155
    long_word_run = "alpha " * 60
    out2 = short_summary(long_word_run)
    assert out2.endswith("…") and not out2[:-1].endswith("alph")
    assert short_summary("Short and whole.") == "Short and whole."


def test_trade_press_outranks_local_news():
    a = b.Candidate(_item("Acme launches new pump range"), "pumps")
    a.item.publisher = "World Pumps"
    c = b.Candidate(_item("Acme launches new pump range"), "pumps")
    c.item.publisher = "Offaly Live"
    assert a.score() > c.score()
