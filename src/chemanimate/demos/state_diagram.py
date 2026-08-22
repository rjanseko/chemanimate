"""Runnable state-diagram traversal for the mescaline citrate model."""

from __future__ import annotations

from manim import FadeIn, Scene

from chemanimate.canvas import CANVAS
from chemanimate.demos.mescaline import (
    mescaline_citrate_plan,
    mescaline_citrate_state_diagram,
)
from chemanimate.process.state_diagram import StateDiagramMobject


class MescalineStateDiagram(Scene):
    """Render the cyclic state graph and animate its canonical traversal."""

    def construct(self) -> None:
        self.camera.background_color = CANVAS
        diagram = StateDiagramMobject(mescaline_citrate_state_diagram())
        plan = mescaline_citrate_plan()

        self.play(FadeIn(diagram), run_time=0.7)
        for segment in plan.segments:
            if segment.kind == "state":
                self.play(*diagram.focus_state(segment.key), run_time=0.35)
            else:
                self.play(diagram.animate_transition(segment.key, run_time=0.45))
        self.play(*diagram.unfocus(), run_time=0.35)
        self.wait(0.4)


__all__ = ["MescalineStateDiagram"]
