"""Runnable state-diagram traversal for the mescaline citrate model."""

from __future__ import annotations

from manim import FadeIn, Scene

from chemanimate.demos.mescaline import (
    mescaline_citrate_pathway,
    mescaline_citrate_state_diagram,
)
from chemanimate.process.state_diagram import StateDiagramMobject
from chemanimate.styles import PRESENTATION_PALETTE


class MescalineStateDiagram(Scene):
    """Render the cyclic state graph and animate its canonical traversal."""

    def construct(self) -> None:
        self.camera.background_color = PRESENTATION_PALETTE.canvas
        diagram = StateDiagramMobject(mescaline_citrate_state_diagram())
        pathway = mescaline_citrate_pathway()

        self.play(FadeIn(diagram), run_time=0.7)
        for segment in pathway.segments:
            if segment.kind == "state":
                self.play(*diagram.focus_state(segment.key), run_time=0.35)
            else:
                self.play(diagram.animate_transition(segment.key, run_time=0.45))
        self.play(*diagram.unfocus(), run_time=0.35)
        self.wait(0.4)


__all__ = ["MescalineStateDiagram"]
