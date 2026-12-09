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
