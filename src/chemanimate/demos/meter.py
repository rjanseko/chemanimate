"""PH meter dial-in."""

from __future__ import annotations

from manim import DOWN, FadeIn, RIGHT, Scene

from chemanimate.stage.solution import PHMeter


class PHMeterDemo(Scene):
    """Rise/climb, universal-indicator strip color, marker stays in 5–13 bounds."""

    def construct(self) -> None:
        meter = PHMeter(pH=5.5, threshold=9.5, pH_min=5.0, pH_max=13.0)
        meter.scale(0.95).to_edge(RIGHT, buff=0.6).shift(DOWN * 0.15)
        self.play(FadeIn(meter), run_time=0.7)
        self.play(meter.climb(7.0, 8.5, 9.5, 11.0, 12.5, total_time=3.5), run_time=3.5)
        self.wait(0.6)
        self.play(meter.rise_to(5.0), run_time=1.2)
        self.wait(0.5)
