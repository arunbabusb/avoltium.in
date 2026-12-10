"""A worked example full of dollar amounts must not be read as LaTeX."""
import re
import qc_check

PAT = qc_check.LATEX_PATTERNS[-1]
MONEY = [
    "<p>Unit savings = $331.50 − $256.80 = $74.70 per part.</p>",
    "<li>Total: $148.50 + $135.00 + 48.00 = 331.50 per part.</li>",
    "<p>$5 to $10 per kg</p>",
    "<p>$11,300 / $74.70 = 151.27 parts.</p>",
]
MATH = [
    "<p>Efficiency $\\eta = P/Q$ here</p>",
    "<p>so $x_1 = 2$ ok</p>",
    "<p>$E=mc^2$</p>",
]


def test_money_is_not_latex():
    for m in MONEY:
        assert not re.search(PAT, m), m
        print("ok money:", m[:40])


def test_real_math_is_still_caught():
    for m in MATH:
        assert re.search(PAT, m), m
        print("ok math:", m[:40])


if __name__ == "__main__":
    test_money_is_not_latex()
    test_real_math_is_still_caught()


def test_units_box_missing_is_a_warning_not_a_blocker():
    import qc_check as q
    html = "<div>Engineering Insight</div><h2>x</h2><p>Flow 536 NLPM at 5 bar</p>"
    issues = q.check_content(html)
    assert ("WARN", "missing Units and conversions box") in issues
    assert "missing Units and conversions box" not in q.blockers(issues)
    assert not [m for s, m in q.check_content(html + "<div>Units and conversions</div>") if "Units" in m]


def test_generator_prompt_asks_for_units_box():
    import os
    for k in ("WP_URL", "WP_USERNAME", "WP_APP_PASSWORD", "GEMINI_API_KEY"):
        os.environ.setdefault(k, "x")
    import generate_article as g
    p = g.build_gemini_prompt("Fuel Cell BoP")
    assert "Units and conversions" in p and "FULL FORM" in p and "no blue" in p
