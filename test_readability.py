"""Tests for readability.py: the measurement and the guards on the plain-English edit.

Run: python -m pytest -q test_readability.py
"""
import readability as R

HARD = (
    '<div style="background-color: #f8f9fa;"><strong>Engineering Insight:</strong> '
    "Among the myriad chemical parameters monitored in a high-purity water loop, total organic "
    "carbon management remains one of the most critical yet frequently misunderstood disciplines, "
    "because organic compounds entering the electrolyser feed circuit do not simply pass through "
    "inertly but undergo oxidation at elevated temperatures ranging from 60 °C to 90 °C.</div>"
    "<h2>Why TOC matters</h2>"
    "<p>Under the influence of high electrical potentials, elevated temperatures and active "
    "catalytic surfaces, complex hydrocarbons, surfactants and natural organic matter undergo "
    "partial oxidation, forming intermediates that poison catalysts and degrade membranes over "
    "thousands of operating hours, which is why a limit of 50 ppb is often specified.</p>"
    "<table><tr><td>Limit</td><td>50 ppb</td></tr></table>"
)

EASY = (
    '<div style="background-color: #f8f9fa;"><strong>Engineering Insight:</strong> '
    "TOC means total organic carbon. It is the carbon that comes from organic matter in the water. "
    "You need to keep it low in electrolyser feed water. Organic matter does not just pass through "
    "the stack. It breaks down when the stack runs hot, at 60 °C to 90 °C.</div>"
    "<h2>Why TOC matters</h2>"
    "<p>Inside the stack there is a high voltage, heat and an active catalyst. Together they break "
    "organic matter into smaller pieces. Oils, soaps and natural matter all do this. The pieces stick "
    "to the catalyst and slow it down. Over many hours they also damage the membrane. That is why "
    "many specs set a limit of 50 ppb.</p>"
    "<table><tr><td>Limit</td><td>50 ppb</td></tr></table>"
)


def test_hard_text_scores_worse_than_easy_text():
    hard, easy = R.measure(HARD), R.measure(EASY)
    assert hard.avg_sentence > easy.avg_sentence
    assert hard.fre < easy.fre
    assert "myriad" in hard.filler
    assert not hard.easy_enough()


def test_tables_headings_and_provenance_are_not_prose():
    html = ("<h2>A very long heading with many many words in it that is not a sentence</h2>"
            "<p>Short one. Short two here.</p><table><tr><td>x y z a b c d e f g h</td></tr></table>"
            "<!-- avoltium:provenance --><p>Byline text that should not count at all here.</p>")
    text = R.prose(html)
    assert "heading" not in text and "Byline" not in text and "x y z" not in text
    assert "Short one." in text


def test_rewrite_that_keeps_every_number_and_section_is_accepted():
    ok, why = R.accept_rewrite(HARD, EASY)
    assert ok, why


def test_rewrite_that_changes_a_number_is_rejected():
    bad = EASY.replace("50 ppb.</p>", "40 ppb.</p>")
    assert bad != EASY
    ok, why = R.accept_rewrite(HARD, bad)
    assert not ok and "numbers changed" in why


def test_rewrite_that_drops_a_table_is_rejected():
    bad = EASY.replace("<table><tr><td>Limit</td><td>50 ppb</td></tr></table>", "<p>Limit 50 ppb.</p>")
    ok, why = R.accept_rewrite(HARD, bad)
    assert not ok and "table" in why


def test_rewrite_that_is_not_easier_is_rejected():
    ok, why = R.accept_rewrite(EASY, HARD)
    assert not ok


def test_truncated_or_fenced_rewrites_are_rejected():
    assert not R.accept_rewrite(HARD, "")[0]
    assert not R.accept_rewrite(HARD, "```html" + EASY + "```")[0]


def test_simplify_prompt_carries_the_article_and_the_number_rule():
    p = R.simplify_prompt(HARD)
    assert "50 ppb" in p and "Do not change, add, round or remove ANY number" in p


def test_syllables_are_sane():
    assert R.syllables("pump") == 1
    assert R.syllables("valve") == 1
    assert R.syllables("electrolyser") >= 4
    assert R.syllables("the") == 1
