"""Dial-in: mescaline citrate basing as a cyclic chemical state space."""

from __future__ import annotations

from manim import DOWN, FadeIn, Scene, Text, UP, VGroup

from chemanimate.demos.mescaline import mescaline_citrate_state_diagram
from chemanimate.process.state_diagram import StateDiagramMobject
from chemanimate.stage import NOTE_TOP
from chemanimate.molecule.themes import style_from_theme


class MescalineCitrateStateDiagram(Scene):
    """Protonation, buffering and phase states with equilibria and a cycle."""

    def construct(self) -> None:
        model = mescaline_citrate_state_diagram()
        graph = StateDiagramMobject(
            model,
            style=style_from_theme("wombat256"),
            fit=(13.5, 5.75),
        )
        graph.shift(DOWN * 0.42)
        heading = VGroup(
            Text(model.title, font_size=29, color="#ECEFF1"),
            Text(model.subtitle, font_size=17, color="#90A4AE"),
        ).arrange(DOWN, buff=0.06)
        heading.to_edge(UP, buff=NOTE_TOP)

        self.play(FadeIn(heading), run_time=0.4)
        graph.reveal(self, run_time=0.9)
        path = model.shortest_path("acidic", "oil")
        graph.animate_path(self, *path, run_time=0.42, hold=0.08)
        self.play(graph.highlight_equilibrium("freebase_aq", "oil"), run_time=0.7)
        self.play(graph.highlight_cycle(), run_time=0.8)
        self.play(*graph.unfocus(), run_time=0.4)
        self.wait(0.8)
