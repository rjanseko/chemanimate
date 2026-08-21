"""Dial-in: MesH⁺ + OH⁻ → Mes."""

from __future__ import annotations

from manim import DOWN, FadeIn, LEFT, RIGHT, Scene

from chemanimate.blocks.deprotonation import freebase_deprotonation
from chemanimate.solution import MescalineSolubilityChart, PHMeter


class FreebaseDeprotonationDemo(Scene):
    """Freebase liberation with meter + solubility chart."""

    def construct(self) -> None:
        chart = MescalineSolubilityChart(width=4.6, height=2.4)
        chart.to_edge(LEFT, buff=0.45).shift(DOWN * 0.2)
        meter = PHMeter(pH=8.5, threshold=9.5, pH_min=5.0, pH_max=13.0)
        meter.scale(0.7).to_edge(RIGHT, buff=0.4).shift(DOWN * 0.1)
        self.play(FadeIn(chart), FadeIn(meter), run_time=0.7)
        freebase_deprotonation(
            self, meter=meter, chart=chart, origin=[-0.2, 0.5, 0.0], clear_equation=True
        )
        self.wait(0.5)
