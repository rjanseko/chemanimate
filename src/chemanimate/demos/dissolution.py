"""Ca(OH)₂ dissolution dial-in."""

from __future__ import annotations

from manim import MovingCameraScene

from chemanimate.blocks.dissolution import calcium_hydroxide_dissolution


class LimeDissolutionDemo(MovingCameraScene):
    """Ionic dissolution of picking lime in water."""

    def construct(self) -> None:
        calcium_hydroxide_dissolution(self, clear_equation=True)
        self.wait(0.8)


# Back-compat name used in older docs / muscle memory
CalciumHydroxideInWater = LimeDissolutionDemo
