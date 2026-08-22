"""One demo: Cielo from water — each pathway step as molecules plus equation.

Conceptual chemistry visualization — not an operating procedure. No amounts,
times, temperatures, or extraction steps.

Render::

    manim -pql src/chemanimate/demos/cielo.py CieloFromWater
    manim -pqh src/chemanimate/demos/cielo.py CieloFromWater
"""

from __future__ import annotations

from manim import Scene

from chemanimate.demos.cielo_chemistry import (
    cielo_from_water_network,
    cielo_from_water_pathway,
)
from chemanimate.drawing import PathwayPlayer
from chemanimate.drawing.styles import PALETTE


class CieloFromWater(Scene):
    """Unknown cactus salt to citrate crystals: every species and its equation."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        PathwayPlayer(
            cielo_from_water_network(),
            cielo_from_water_pathway(),
            include_phase=True,
            gallery_span=2.2,
            equation_font_size=32,
        ).play(
            self,
            show_graph=False,
            run_time=1.8,
            stage_time=0.7,
            intro_time=1.2,
            hold_time=0.6,
        )
        self.wait(2.0)


__all__ = ["CieloFromWater"]
