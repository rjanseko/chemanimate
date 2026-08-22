"""Solubility-vs-pH chart dial-in."""

from __future__ import annotations

from manim import DOWN, FadeIn, LEFT, RIGHT, Scene

from chemanimate.stage.solution import MescalineSolubilityChart, PHMeter


class SolubilityChartDemo(Scene):
    """Chart marker tracks pH with the meter."""

    def construct(self) -> None:
        chart = MescalineSolubilityChart(width=5.2, height=2.8)
        chart.to_edge(LEFT, buff=0.55).shift(DOWN * 0.2)

        meter = PHMeter(pH=5.5, threshold=9.5, pH_min=5.0, pH_max=13.0)
        meter.scale(0.78).to_edge(RIGHT, buff=0.45).shift(DOWN * 0.1)

        self.play(FadeIn(chart), FadeIn(meter), run_time=0.8)
        stops = (7.0, 8.5, 9.5, 11.0, 12.0)
        for pH in stops:
            self.play(
                meter.rise_to(pH),
                chart.marker_anim(pH),
                run_time=0.85,
            )
        self.wait(0.6)
