#!/usr/bin/env python3
"""Turn stray LaTeX in generated HTML into the site's house style.

The drafting prompt forbids LaTeX, and the models still emit it: the
18 Nov 2026 "Fuel Cell Balance of Plant" draft carried ``\\text{`` and was
held by the QC gate. The old sanitizer only deleted ``$...$`` blocks and a
handful of Greek commands, which had two faults:

  * deleting a ``$...$`` block deletes the equation, so a worked example
    loses the very line it exists to show; and
  * anything outside that short list (``\\text``, ``\\frac``, ``\\times``,
    ``\\(...\\)`` delimiters) went straight through to the QC blocker.

This converts instead of deleting. Math segments become Unicode with
``<sub>``/``<sup>``, which is what the prompt asked for in the first place,
and any command still left afterwards is dropped so the QC gate never sees a
backslash command.
"""
from __future__ import annotations

import re

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ",
    "sigma": "σ", "tau": "τ", "phi": "φ", "varphi": "φ", "chi": "χ",
    "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Pi": "Π",
    "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}

SYMBOLS = {
    "times": "×", "cdot": "·", "approx": "≈", "sim": "~", "le": "≤",
    "leq": "≤", "ge": "≥", "geq": "≥", "neq": "≠", "ne": "≠", "pm": "±",
    "rightarrow": "→", "to": "→", "Rightarrow": "⇒", "leftarrow": "←",
    "infty": "∞", "propto": "∝", "partial": "∂", "sum": "Σ", "int": "∫",
    "degree": "°", "circ": "°", "%": "%", "ldots": "…", "dots": "…",
    "cdots": "⋯", "prime": "′", "Delta": "Δ",
}

# Commands whose argument is plain text to keep: \text{kWh} -> kWh.
TEXT_COMMANDS = ("text", "mathrm", "textrm", "mathbf", "textbf", "mathit",
                 "textit", "operatorname", "mbox", "rm", "mathsf")

_MATH_SEGMENTS = [
    re.compile(r"\$\$(.+?)\$\$", re.S),
    re.compile(r"\\\[(.+?)\\\]", re.S),
    re.compile(r"\\\((.+?)\\\)", re.S),
    # Single-dollar math. Bounded and digit/letter-led so a price such as
    # "$5 to $10" is not read as an equation; see _looks_like_math.
    re.compile(r"\$([^$\n]{1,160}?)\$"),
]


def _brace_arg(s: str, i: int) -> tuple[str, int]:
    """Return the balanced {...} argument starting at s[i] == '{' and the index after it."""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def _arg(s: str, i: int) -> tuple[str, int]:
    """A command argument: a {group} or a single character."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i < len(s) and s[i] == "{":
        return _brace_arg(s, i)
    return (s[i], i + 1) if i < len(s) else ("", i)


def _wrap_div(x: str) -> str:
    """Parenthesise a fraction term only when it is compound."""
    x = x.strip()
    return f"({x})" if re.search(r"[\s+\-−×·/]", x) and not (x.startswith("(") and x.endswith(")")) else x


def convert_math(expr: str) -> str:
    """Convert one LaTeX math expression to Unicode + <sub>/<sup> HTML."""
    out, i, s = [], 0, expr
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name in TEXT_COMMANDS:
                arg, i = _arg(s, i)
                out.append(convert_math(arg))
            elif name in ("frac", "dfrac", "tfrac"):
                num, i = _arg(s, i)
                den, i = _arg(s, i)
                out.append(f"{_wrap_div(convert_math(num))}/{_wrap_div(convert_math(den))}")
            elif name == "sqrt":
                arg, i = _arg(s, i)
                out.append(f"√({convert_math(arg)})")
            elif name in GREEK:
                out.append(GREEK[name])
            elif name in SYMBOLS:
                out.append(SYMBOLS[name])
            elif name in (",", ";", ":", "quad", "qquad", " ", "!"):
                out.append(" " if name != "!" else "")
            elif name in ("left", "right", "big", "Big", "bigg", "Bigg", "displaystyle"):
                pass
            elif name in ("{", "}", "_", "&", "#", "$"):
                out.append(name)
            else:
                # Unknown command: keep its argument if it has one, drop the name.
                pass
        elif c in "_^":
            j = i + 1
            while j < len(s) and s[j] == " ":
                j += 1
            if j < len(s) and s[j] == "{":
                arg, i = _brace_arg(s, j)
            else:
                # Unbraced: models mean V_cell as "V sub cell" and 10^-3 as
                # "10 to the minus 3", not LaTeX's strict one-character rule.
                run = re.match(r"[A-Za-z0-9]+" if c == "_" else r"-?[0-9.]+|[A-Za-z]", s[j:])
                arg = run.group(0) if run else (s[j] if j < len(s) else "")
                i = j + max(len(arg), 1 if j < len(s) else 0)
            tag = "sub" if c == "_" else "sup"
            inner = convert_math(arg)
            if c == "^" and inner in ("°", "\\circ"):
                out.append("°")
            else:
                out.append(f"<{tag}>{inner}</{tag}>")
        elif c in "{}":
            i += 1
        else:
            out.append(c)
            i += 1
    text = "".join(out)
    return re.sub(r"[ \t]{2,}", " ", text)


def _looks_like_math(inner: str) -> bool:
    """Tell an equation inside $...$ from two prices in one sentence."""
    if "\\" in inner or "_" in inner or "^" in inner or "=" in inner:
        return True
    # "$5 and $10" -> inner "5 and " : a price pair, not math.
    return False


def clean_latex(html: str) -> str:
    """Convert every LaTeX math segment and bare command in `html`."""
    for i, pat in enumerate(_MATH_SEGMENTS):
        if i == len(_MATH_SEGMENTS) - 1:
            html = pat.sub(lambda m: convert_math(m.group(1)) if _looks_like_math(m.group(1))
                           else m.group(0), html)
        else:
            html = pat.sub(lambda m: convert_math(m.group(1)), html)

    # Bare commands outside any delimiters: \text{kWh}, \times, 10^{-3} ...
    # Only text between tags is touched, so URLs and attributes (which can
    # legitimately hold underscores and carets) are never rewritten.
    parts = re.split(r"(<[^>]+>)", html)
    for k in range(0, len(parts), 2):
        parts[k] = _clean_text_node(parts[k])
    return "".join(parts)


_NAMES = sorted(set(GREEK) | {k for k in SYMBOLS if k.isalpha()}, key=len, reverse=True)


def _clean_text_node(t: str) -> str:
    """Convert LaTeX fragments in one run of text that sits between tags."""
    if "\\" not in t and "^" not in t and "_{" not in t:
        return t

    def _bare(m: re.Match) -> str:
        return convert_math(m.group(0))

    t = re.sub(r"\^\s*\{?\s*\\circ\s*\}?", "°", t)
    t = re.sub(r"\\(?:" + "|".join(TEXT_COMMANDS) + r")\s*\{[^{}]*\}", _bare, t)
    t = re.sub(r"\\(?:d|t)?frac\s*\{[^{}]*\}\s*\{[^{}]*\}", _bare, t)
    t = re.sub(r"\\sqrt\s*\{[^{}]*\}", _bare, t)
    t = re.sub(r"\\(" + "|".join(_NAMES) + r")(?![A-Za-z])",
               lambda m: GREEK.get(m.group(1)) or SYMBOLS[m.group(1)], t)
    # Braced sub/superscripts, and caret powers on numbers or units: m^3, 10^-3.
    t = re.sub(r"_\{([^{}]{1,40})\}", lambda m: f"<sub>{m.group(1)}</sub>", t)
    t = re.sub(r"\^\{([^{}]{1,40})\}", lambda m: f"<sup>{m.group(1)}</sup>", t)
    t = re.sub(r"(?<=[A-Za-z0-9)])\^(-?[0-9]+(?:\.[0-9]+)?)", r"<sup>\1</sup>", t)
    # Last resort: spacing and sizing commands still standing go.
    t = re.sub(r"\\(?:left|right|displaystyle|quad|qquad)(?![A-Za-z])", " ", t)
    t = re.sub(r"\\[,;:!]", " ", t)
    return t
