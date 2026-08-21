"""Compact chemistry labels with mhchem when available and plain-TeX fallback."""

from __future__ import annotations

import re

from chemanimate.process.chemtex import mhchem_available

_TOKEN = re.compile(r"(\^\d*[+-]|[+-]|\d+(?:\.\d+)?|[A-Za-z]+|[()·*]|\s+)")


def formula_to_tex(formula: str, *, mhchem: bool | None = None) -> str:
    """Convert a compact formula such as ``NH4+`` to MathTex source."""

    if mhchem if mhchem is not None else mhchem_available():
        return rf"\ce{{{formula}}}"
    output: list[str] = []
    previous = ""
    for token in _TOKEN.findall(formula):
        if token.isspace():
            output.append(r"\,")
        elif token in ("*", "·"):
            output.append(r"\cdot")
        elif token.startswith("^"):
            output.append(rf"^{{{token[1:]}}}")
        elif token in ("+", "-"):
            output.append(rf"^{{{token}}}")
        elif token[0].isdigit():
            output.append(rf"_{{{token}}}" if previous in ("word", "close") else token)
        elif token.isalpha():
            output.append(rf"\mathrm{{{token}}}")
        else:
            output.append(token)
        previous = "word" if token.isalpha() else "close" if token == ")" else "other"
    return "".join(output)


def chemistry_label(formula: str, **kwargs):
    """Create a Manim MathTex label; imports Manim only when called."""

    from manim import MathTex, TexTemplate

    use_mhchem = mhchem_available()
    template = TexTemplate()
    if use_mhchem:
        template.add_to_preamble(r"\usepackage[version=4]{mhchem}")
    return MathTex(formula_to_tex(formula, mhchem=use_mhchem), tex_template=template, **kwargs)
