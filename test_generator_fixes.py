"""Exponents, excerpts and the consulting link added in Nov 2026."""
import os

for k in ("WP_URL", "WP_USERNAME", "WP_APP_PASSWORD", "GEMINI_API_KEY"):
    os.environ.setdefault(k, "https://www.avoltium.in" if k == "WP_URL" else "x")

import generate_article as ga  # noqa: E402


def test_exponents_after_multiplication_and_in_unit_chains():
    assert ga.fix_plain_exponents("≤ 1 × 10-5 mg·s-1·m-1") == "≤ 1 × 10<sup>−5</sup> mg·s<sup>−1</sup>·m<sup>−1</sup>"
    assert ga.fix_plain_exponents("2 x 10-3 W·m-2") == "2 x 10<sup>−3</sup> W·m<sup>−2</sup>"


def test_ranges_and_standard_numbers_untouched():
    for s in ("10-15 bar", "Box 10-12 items", "max 10-20 m/s", "ISO 15848-1", "PN-16", "Class 300 s-1"):
        assert ga.fix_plain_exponents(s) == s


def test_excerpt_ends_on_a_sentence_or_a_word():
    box = ('<strong>Engineering Insight:</strong> ISO 15848-1 is the international test for valve stem '
           'and body leakage. It rates tightness, endurance and temperature classes so buyers compare '
           'valves on one scale.</div>')
    assert ga.make_excerpt(box).endswith("leakage.")
    long_word = ga.make_excerpt("<strong>Engineering Insight:</strong> " + "valve " * 60 + "</div>")
    assert long_word.endswith("valve…") and len(long_word) <= 156


def test_consulting_link():
    out = ga.link_consulting_cta("<p>Stuck on a leak? contact Avoltium today.</p>")
    assert '<a href="https://www.avoltium.in/consulting/">contact Avoltium</a>' in out
    assert "/consulting/" in ga.link_consulting_cta("<p>No invitation.</p>")
    already = '<p><a href="/consulting/">x</a> contact Avoltium</p>'
    assert ga.link_consulting_cta(already) == already
