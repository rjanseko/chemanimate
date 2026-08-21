"""Dial-in: reclaim EA with Na₂CO₃."""

from __future__ import annotations

from manim import DOWN, RIGHT, Scene

from chemanimate.blocks.reclaim import reclaim_ethyl_acetate
from chemanimate.solution import PHMeter


class ReclaimDemo(Scene):
    """2 H₃Cit + 3 Na₂CO₃ → citrate + CO₂ + H₂O."""

    def construct(self) -> None:
        meter = PHMeter(pH=3.5, threshold=None, pH_min=2.0, pH_max=10.0)
        meter.scale(0.7).to_edge(RIGHT, buff=0.45).shift(DOWN * 0.1)
        reclaim_ethyl_acetate(self, meter=meter, clear_equation=True)
        self.wait(0.5)
