"""Tests for latex_cleanup: LaTeX in a draft becomes readable Unicode, not a QC hold.

Run: python -m pytest -q test_latex_cleanup.py
"""
import re

import latex_cleanup as L
import qc_check


def _qc_latex_hits(html: str) -> list[str]:
    return [p for p in qc_check.LATEX_PATTERNS if re.search(p, html)]


def test_text_command_that_held_the_fuel_cell_draft():
    out = L.clean_latex(r"<p>Parasitic load is about 12\,\text{kW} at rated power.</p>")
    assert "12 kW" in out
    assert not _qc_latex_hits(out)


def test_inline_paren_math_keeps_the_equation():
    out = L.clean_latex(r"<p>Power is \(P = \frac{\rho g Q H}{\eta}\).</p>")
    assert out == "<p>Power is P = (ρ g Q H)/η.</p>"


def test_display_math_npsh():
    out = L.clean_latex(r"<p>$$NPSH_a = \frac{P_{atm} - P_v}{\rho g} + h_s$$</p>")
    assert "NPSH<sub>a</sub>" in out and "P<sub>atm</sub>" in out and "ρ g" in out
    assert not _qc_latex_hits(out)


def test_bare_commands_and_powers_outside_math():
    out = L.clean_latex(r"<p>3 \times 10^{-3} m^3/s at 80^\circ C, \eta_{\text{pump}} = 0.75</p>")
    assert "3 × 10<sup>-3</sup> m<sup>3</sup>/s" in out
    assert "80°C" in out
    assert "η<sub>pump</sub>" in out
    assert not _qc_latex_hits(out)


def test_prices_are_not_math():
    html = "<p>Costs range from $5 to $10 per kg.</p>"
    assert L.clean_latex(html) == html
    assert not _qc_latex_hits(html)


def test_attributes_and_urls_untouched():
    html = '<p><a href="https://example.com/a_{b}^2">link</a> plain</p>'
    assert L.clean_latex(html) == html


def test_qc_still_catches_real_math():
    assert _qc_latex_hits(r"<p>$E = mc^2$</p>")
    assert _qc_latex_hits(r"<p>\frac{a}{b}</p>")
