"""Manim mobjects for mhchem equations and labels."""

from __future__ import annotations

from manim import (
    DOWN,
    FadeIn,
    Indicate,
    LaggedStart,
    MathTex,
    RIGHT,
    TexTemplate,
    VGroup,
)

from chemanimate.models.chemistry import Step, formula_to_tex
from chemanimate.styles import PRESENTATION_PALETTE


def chem_tex_template() -> TexTemplate:
    """Build the package's required mhchem-enabled Manim TeX template."""
    template = TexTemplate()
    template.add_to_preamble(r"\usepackage[version=4]{mhchem}")
    return template


def chemistry_label(formula: str, **kwargs):
    """Create a Manim MathTex label with mhchem."""
    kwargs.setdefault("color", PRESENTATION_PALETTE.ink)
    return MathTex(
        formula_to_tex(formula),
        tex_template=chem_tex_template(),
        **kwargs,
    )


class ChemicalEquation(VGroup):
    """A LaTeX equation split into named, highlightable parts."""

    def __init__(
        self,
        *parts: tuple[str, str],
        font_size: int = 44,
        color=PRESENTATION_PALETTE.ink,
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
            mob = MathTex(
                tex,
                font_size=font_size,
                color=color,
                tex_template=chem_tex_template(),
            )
            self.parts[key] = mob
            self._tex[key] = tex
            self._order.append(key)
            mobs.append(mob)
        self._row = VGroup(*mobs).arrange(RIGHT, buff=buff)
        self.add(self._row)
        self.reactant_keys: tuple[str, ...] = ()
        self.product_keys: tuple[str, ...] = ()

    @classmethod
    def from_step(
        cls,
        step: Step,
        *,
        include_phase: bool = False,
        **kwargs,
    ) -> ChemicalEquation:
        """Build a highlightable equation from a domain :class:`~chemanimate.models.chemistry.Step`."""
        equation = cls(*step.equation_parts(include_phase=include_phase), **kwargs)
        equation.reactant_keys = tuple(term.key for term in step.reactants)
        equation.product_keys = tuple(term.key for term in step.products)
        return equation

    def __getitem__(self, key: str) -> MathTex:
        return self.parts[key]

    def piece(self, *keys: str) -> VGroup:
        return VGroup(*(self.parts[k] for k in keys))

    def reset_colors(self) -> None:
        for mob in self.parts.values():
            mob.set_color(self._base_color)

    def flash_anims(self, *keys: str, color=PRESENTATION_PALETTE.active):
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
        """
        n = max(len(self._order), 1)
        if lag <= 0 or n == 1:
            return FadeIn(self, run_time=0.12 if run_time is None else run_time)
        rt = run_time if run_time is not None else max(0.2, lag * (n - 1) + 0.1)
        return LaggedStart(
            *self.reveal_anims(), lag_ratio=min(lag, 0.9), run_time=rt
        )

    def snap_on(self, scene) -> None:
        """Add the fully-formed equation with no animation."""
        scene.add(self)

    def pulse(
        self, *keys: str, color=PRESENTATION_PALETTE.active, scale: float = 1.15
    ):
        """Indicate named fragments (good paired with molecule Indicate)."""
        return [
            Indicate(self.parts[k], color=color, scale_factor=scale) for k in keys
        ]

    def to_edge_equation(self, *, buff: float | None = None):
        """Park the equation near the bottom with standard padding."""
        self.to_edge(DOWN, buff=0.88 if buff is None else buff)
        return self


__all__ = ["ChemicalEquation", "chem_tex_template", "chemistry_label"]
