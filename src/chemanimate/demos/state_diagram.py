"""Runnable reaction-network traversal for the mescaline citrate model."""

from __future__ import annotations

from manim import FadeIn, Scene

from chemanimate.demos.mescaline import (
    mescaline_citrate_network,
    mescaline_citrate_pathway,
)
from chemanimate.process.state_diagram import ReactionNetworkMobject
from chemanimate.styles import PRESENTATION_PALETTE


class MescalineReactionNetwork(Scene):
    """Render the reaction network and animate its canonical pathway."""

    def construct(self) -> None:
        self.camera.background_color = PRESENTATION_PALETTE.canvas
        network = ReactionNetworkMobject(mescaline_citrate_network())
        pathway = mescaline_citrate_pathway()

        self.play(FadeIn(network), run_time=0.7)
        for index, state in enumerate(pathway.states):
            self.play(*network.focus_state(state.key), run_time=0.35)
            if index < len(pathway.transitions):
                self.play(
                    network.animate_transition(
                        pathway.transitions[index].key,
                        run_time=0.45,
                    )
                )
        self.play(*network.unfocus(), run_time=0.35)
        self.wait(0.4)


__all__ = ["MescalineReactionNetwork"]
