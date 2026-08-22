"""Cielo from water with fumaric acid — each pathway step as molecules plus equation.

Conceptual chemistry visualization — not an operating procedure. No amounts,
times, temperatures, or extraction steps.

Render::

    manim -pql src/chemanimate/demos/cielo_fumarate.py CieloFumarateFromWater
    manim -pqh src/chemanimate/demos/cielo_fumarate.py CieloFumarateFromWater
    manim -pql src/chemanimate/demos/cielo_fumarate.py MescalineFumarateCrystallize
    manim -pql src/chemanimate/demos/cielo_fumarate.py CieloFumarateRdkit
"""

from __future__ import annotations

from manim import Scene

from chemanimate.demos.cielo_chemistry import MESCALINIUM
from chemanimate.demos.cielo_fumarate_chemistry import (
    FUMARATE,
    cielo_fumarate_from_water_network,
    cielo_fumarate_from_water_pathway,
)
from chemanimate.drawing import PathwayPlayer
from chemanimate.drawing.dock import HemifumarateDock
from chemanimate.drawing.styles import PALETTE


class CieloFumarateFromWater(Scene):
    """Unknown cactus salt to hemifumarate crystals: every species and its equation."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        PathwayPlayer(
            cielo_fumarate_from_water_network(),
            cielo_fumarate_from_water_pathway(),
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


class CieloFumarateRdkit(Scene):
    """Same walk as CieloFumarateFromWater, drawn with RDKit reaction SVGs."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        PathwayPlayer(
            cielo_fumarate_from_water_network(),
            cielo_fumarate_from_water_pathway(),
            include_phase=True,
            equation_font_size=32,
            depict="rdkit",
        ).play(
            self,
            show_graph=False,
            run_time=1.8,
            stage_time=0.7,
            intro_time=1.2,
            hold_time=0.6,
        )
        self.wait(2.0)


class MescalineFumarateCrystallize(Scene):
    """Two MesH⁺ dock onto Fum²⁻ as it drops, levels, and gathers to center."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        HemifumarateDock.from_terms(MESCALINIUM, FUMARATE).play(self)
        self.wait(2.0)


__all__ = [
    "CieloFumarateFromWater",
    "CieloFumarateRdkit",
    "MescalineFumarateCrystallize",
]
