"""Chemical-equation LaTeX rendering: mhchem when present, plain-LaTeX otherwise.

Formula sources use an mhchem subset — element/label runs, digit subscripts,
``^2+`` or trailing ``+``/``-`` charges, parentheses, and ``*`` hydrate dots::

    (MesH)H2Cit * 1.5 H2O      Ca3(Cit)2      Cit^3-      OH-

With ``\\usepackage{mhchem}`` available those sources go straight into
``\\ce{...}``. Without it they are compiled to visually equivalent plain LaTeX
(``\\mathrm{}`` runs, ``_{}``/``^{}``, ``\\cdot``, ``\\rightleftharpoons``,
``\\downarrow``/``\\uparrow``). Detection is cached; force either path with
``ChemTex(mhchem=True/False)``.

No Manim import at module level — the ``TexTemplate`` factory imports lazily.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from functools import lru_cache

from chemanimate.process.model import (
    BufferNote,
    ConstantNote,
    Reagent,
    Step,
    Term,
)

_TOKENS = re.compile(
    r"(?P<charge>\^\d*[+-])"
    r"|(?P<sign>[+-])"
    r"|(?P<num>\d+(?:\.\d+)?)"
    r"|(?P<word>[A-Za-z]+)"
    r"|(?P<paren>[()])"
    r"|(?P<dot>[*\u00b7])"
    r"|(?P<space>\s+)"
)

_ARROWS = {
    "->": r"\longrightarrow",
    "<-": r"\longleftarrow",
    "<=>": r"\rightleftharpoons",
    "<->": r"\longleftrightarrow",
}

_MARKERS = {"v": r"\downarrow", "^": r"\uparrow"}

_CONSTANTS = {
    "Ksp": r"K_{\mathrm{sp}}",
    "Kw": r"K_{\mathrm{w}}",
    "Ka": r"K_{\mathrm{a}}",
    "Kb": r"K_{\mathrm{b}}",
    "Kd": r"K_{\mathrm{d}}",
    "logP": r"\log P",
    "logS": r"\log S",
}


@lru_cache(maxsize=1)
def mhchem_available() -> bool:
    """True when ``kpsewhich`` finds ``mhchem.sty`` in the local TeX tree."""
    exe = shutil.which("kpsewhich")
    if exe is None:
        return False
    try:
        done = subprocess.run(
            [exe, "mhchem.sty"], capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0 and bool(done.stdout.strip())


def chem_tex_template():
    """Manim ``TexTemplate`` with mhchem loaded when the package is installed."""
    from manim import TexTemplate

    template = TexTemplate()
    if mhchem_available():
        template.add_to_preamble(r"\usepackage{mhchem}")
    return template


def plain_formula(src: str) -> str:
    """Compile an mhchem-subset formula source to plain LaTeX math."""
    out: list[str] = []
    prev = ""
    for match in _TOKENS.finditer(src):
        kind = match.lastgroup
        text = match.group()
        if kind == "space":
            if out:
                out.append(r"\,")
            prev = "space"
        elif kind == "num":
            out.append(f"_{{{text}}}" if prev in ("word", "close") else text)
            prev = "num"
        elif kind == "word":
            out.append(rf"\mathrm{{{text}}}")
            prev = "word"
        elif kind == "charge":
            out.append(f"^{{{text[1:]}}}")
            prev = "charge"
        elif kind == "sign":
            out.append(f"^{{{text}}}")
            prev = "charge"
        elif kind == "paren":
            out.append(text)
            prev = "close" if text == ")" else "open"
        elif kind == "dot":
            out.append(r"\cdot")
            prev = "dot"
    return "".join(out)


def number_tex(value: float, *, digits: int = 2) -> str:
    """Format a coefficient / constant, switching to ``\\times 10^{n}``."""
    if value == 0:
        return "0"
    if float(value).is_integer() and 1e-3 <= abs(value) < 1e4:
        return str(int(value))
    exponent = 0
    mantissa = float(value)
    while abs(mantissa) >= 10.0:
        mantissa /= 10.0
        exponent += 1
    while abs(mantissa) < 1.0:
        mantissa *= 10.0
        exponent -= 1
    if -2 <= exponent <= 3:
        return f"{value:g}"
    head = f"{mantissa:.{digits}g}"
    return rf"{head}\times 10^{{{exponent}}}"


class ChemTex:
    """Renders reagents, terms, steps and metadata as LaTeX math source."""

    def __init__(self, *, mhchem: bool | None = None) -> None:
        self.mhchem = mhchem_available() if mhchem is None else bool(mhchem)

    # ------------------------------------------------------------------
    # Formulas
    # ------------------------------------------------------------------

    def wrap(self, body: str) -> str:
        """Wrap a rendered body so it is safe to hand to ``MathTex``."""
        return rf"\ce{{{body}}}" if self.mhchem else body

    def coefficient(self, count: float) -> str:
        if abs(count - 1.0) < 1e-9:
            return ""
        return number_tex(count)

    def formula(
        self,
        src: str,
        *,
        count: float = 1.0,
        phase: str | None = None,
        marker: str | None = None,
    ) -> str:
        """Render one species (unwrapped) with stoichiometry, phase, marker."""
        coeff = self.coefficient(count)
        if self.mhchem:
            parts = [p for p in (coeff, src) if p]
            body = " ".join(parts)
            if phase:
                body += f" ({phase})"
            if marker:
                body += f" {marker}"
            return body
        body = plain_formula(src)
        if coeff:
            body = rf"{coeff}\,{body}"
        if phase:
            body += rf"(\mathrm{{{phase}}})"
        if marker:
            body += _MARKERS.get(marker, "")
        return body

    def term(self, term: Term) -> str:
        return self.formula(
            term.reagent.tex,
            count=term.count,
            phase=term.phase or term.reagent.phase,
            marker=term.marker,
        )

    def species(self, item: Reagent | Term, *, phase: bool = True) -> str:
        """A single species, wrapped and ready for ``MathTex``."""
        term = item if isinstance(item, Term) else Term(item)
        body = self.formula(
            term.reagent.tex,
            count=term.count,
            phase=(term.phase or term.reagent.phase) if phase else None,
            marker=term.marker,
        )
        return self.wrap(body)

    # ------------------------------------------------------------------
    # Equations
    # ------------------------------------------------------------------

    def arrow(self, kind: str = "->", over: str | None = None) -> str:
        if kind not in _ARROWS:
            raise ValueError(f"Unknown arrow {kind!r}; use one of {sorted(_ARROWS)}")
        if self.mhchem:
            return f"{kind}[{over}]" if over else kind
        if over is None:
            return _ARROWS[kind]
        label = plain_formula(over)
        if kind == "->":
            return rf"\xrightarrow{{{label}}}"
        if kind == "<-":
            return rf"\xleftarrow{{{label}}}"
        return rf"\overset{{{label}}}{{{_ARROWS[kind]}}}"

    def equation(self, step: Step) -> str:
        """The step's balanced equation, wrapped for ``MathTex``."""
        lhs = " + ".join(self.term(t) for t in step.reactants)
        rhs = " + ".join(self.term(t) for t in step.products)
        arrow = self.arrow(step.arrow, step.over)
        return self.wrap(f"{lhs} {arrow} {rhs}")

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def ph(self, value: float | tuple[float, float]) -> str:
        if isinstance(value, tuple):
            lo, hi = value
            return rf"\mathrm{{pH}}\;{lo:g}\text{{--}}{hi:g}"
        return rf"\mathrm{{pH}}\approx{value:g}"

    def pka(self, value: float, *, label: str = "a") -> str:
        return rf"\mathrm{{p}}K_{{\mathrm{{{label[0]}}}{label[1:]}}}={value:g}"

    def temperature(self, celsius: float) -> str:
        return rf"{celsius:g}\,^\circ\mathrm{{C}}"

    def note(self, note: BufferNote | ConstantNote) -> str:
        if isinstance(note, BufferNote):
            acid = self.wrap(self.formula(note.acid))
            base = self.wrap(self.formula(note.base))
            pka = rf"\mathrm{{p}}K_{{\mathrm{{{note.label[0]}}}{note.label[1:]}}}"
            # Inline quotient rather than \frac: keeps annotations one line tall.
            return rf"\mathrm{{pH}}={pka}+\log\!\left([{base}]/[{acid}]\right)"
        symbol = _CONSTANTS.get(note.symbol, note.symbol)
        value = number_tex(note.value)
        if not note.terms:
            return rf"{symbol}\approx{value}"
        product = "".join(
            rf"[{self.wrap(self.formula(src))}]" + (f"^{{{power}}}" if power != 1 else "")
            for src, power in note.terms
        )
        return rf"{symbol}={product}\approx{value}"
