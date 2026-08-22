"""Chemical notation: formula labels and highlightable LaTeX equations.

Text / equation glyphs always appear as finished forms (FadeIn / opacity).
Never use Manim ``Write`` here — it strokes characters slowly and fights
chemistry-first pacing.
"""

from __future__ import annotations

import re

from manim import DOWN, FadeIn, Indicate, LaggedStart, MathTex, RIGHT, VGroup, WHITE, YELLOW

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
    """Create a Manim MathTex label; uses mhchem when available."""

    from manim import TexTemplate

    use_mhchem = mhchem_available()
    template = TexTemplate()
    if use_mhchem:
        template.add_to_preamble(r"\usepackage[version=4]{mhchem}")
    return MathTex(formula_to_tex(formula, mhchem=use_mhchem), tex_template=template, **kwargs)


class ChemicalEquation(VGroup):
    """A LaTeX equation split into named, highlightable parts."""

    def __init__(
        self,
        *parts: tuple[str, str],
        font_size: int = 44,
        color=WHITE,
        buff: float = 0.25,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._order: list[str] = []
        self._tex: dict[str, str] = {}
        self.parts: dict[str, MathTex] = {}
        self._base_color = color
        mobs = []
        for key, tex in parts:
            mob = MathTex(tex, font_size=font_size, color=color)
            self.parts[key] = mob
            self._tex[key] = tex
            self._order.append(key)
            mobs.append(mob)
        self._row = VGroup(*mobs).arrange(RIGHT, buff=buff)
        self.add(self._row)

    def __getitem__(self, key: str) -> MathTex:
        return self.parts[key]

    def piece(self, *keys: str) -> VGroup:
        return VGroup(*(self.parts[k] for k in keys))

    def reset_colors(self) -> None:
        for mob in self.parts.values():
            mob.set_color(self._base_color)

    def flash_anims(self, *keys: str, color=YELLOW):
        return [self.parts[k].animate.set_color(color) for k in keys]

    def unflash_anims(self, *keys: str):
        return [self.parts[k].animate.set_color(self._base_color) for k in keys]

    def reveal_anims(self):
        """Instant full-glyph appearance for each fragment (no stroke Write)."""
        return [FadeIn(self.parts[k], run_time=0.05) for k in self._order]

    def reveal(self, *, lag: float = 0.0, run_time: float | None = None):
        """Show the equation as finished text.

        Default: whole row snaps in. If ``lag > 0``, fragments pop in sequence
        (pause between parts) — each fragment is still fully formed, never
        letter-stroked.

        Prefer a dedicated short ``play(eq.reveal())`` (or :meth:`snap_on`) so a
        longer sibling ``run_time`` does not stretch the fade.
        """
        n = max(len(self._order), 1)
        if lag <= 0 or n == 1:
            return FadeIn(self, run_time=0.12 if run_time is None else run_time)
        rt = run_time if run_time is not None else max(0.2, lag * (n - 1) + 0.1)
        return LaggedStart(*self.reveal_anims(), lag_ratio=min(lag, 0.9), run_time=rt)

    def snap_on(self, scene) -> None:
        """Add the fully-formed equation with no animation."""
        scene.add(self)

    def pulse(self, *keys: str, color=YELLOW, scale: float = 1.15):
        """Indicate named fragments (good paired with molecule Indicate)."""
        return [Indicate(self.parts[k], color=color, scale_factor=scale) for k in keys]

    def to_edge_equation(self, *, buff: float | None = None) -> ChemicalEquation:
        """Park the equation near the bottom with standard stage padding."""
        from chemanimate.stage.layout import EQ_BOTTOM

        self.to_edge(DOWN, buff=EQ_BOTTOM if buff is None else buff)
        return self


__all__ = ["ChemicalEquation", "chemistry_label", "formula_to_tex"]
