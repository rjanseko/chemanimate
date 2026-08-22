"""State-diagram LaTeX formatting for the required mhchem package.

Formula sources use an mhchem subset — element/label runs, digit subscripts,
``^2+`` or trailing ``+``/``-`` charges, parentheses, and ``*`` hydrate dots::

    (MesH)H2Cit * 1.5 H2O      Ca3(Cit)2      Cit^3-      OH-

No Manim import occurs in this module.
"""

from __future__ import annotations

_ARROWS = frozenset({"->", "<-", "<=>", "<->"})

class ChemTex:
    """Format state compositions, transition arrows, and observable badges."""

    def wrap(self, body: str) -> str:
        """Wrap a rendered body so it is safe to hand to ``MathTex``."""
        return rf"\ce{{{body}}}"

    def coefficient(self, count: float) -> str:
        if abs(count - 1.0) < 1e-9:
            return ""
        return f"{count:g}"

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
        parts = [part for part in (coeff, src) if part]
        body = " ".join(parts)
        if phase:
            body += f" ({phase})"
        if marker:
            body += f" {marker}"
        return body

    def arrow(self, kind: str = "->", over: str | None = None) -> str:
        if kind not in _ARROWS:
            raise ValueError(f"Unknown arrow {kind!r}; use one of {sorted(_ARROWS)}")
        return f"{kind}[{over}]" if over else kind

    def ph(self, value: float | tuple[float, float]) -> str:
        if isinstance(value, tuple):
            lo, hi = value
            return rf"\mathrm{{pH}}\;{lo:g}\text{{--}}{hi:g}"
        return rf"\mathrm{{pH}}\approx{value:g}"

    def temperature(self, celsius: float) -> str:
        return rf"{celsius:g}\,^\circ\mathrm{{C}}"
