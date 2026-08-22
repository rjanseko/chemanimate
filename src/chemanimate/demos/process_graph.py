"""Dial-in: the mescaline citrate → freebase process as a flowchart."""

from __future__ import annotations

from manim import DOWN, FadeIn, MovingCameraScene, RIGHT, Scene, Text, UP, VGroup

from chemanimate.stage.anim import emphasize, play_focus, play_restore_focus
from chemanimate.process.flowchart import ProcessGraph, ProcessNode, common_eq_font
from chemanimate.demos.mescaline import mescaline_citrate_basing
from chemanimate.stage import NOTE_TOP
from chemanimate.molecule.themes import style_from_theme


class MescalineCitrateBasingFlowchart(MovingCameraScene):
    """Salt dissolution → lime → citrate buffer stages → precipitation → freebase."""

    def construct(self) -> None:
        process = mescaline_citrate_basing()
        style = style_from_theme("wombat256", font_size=14, bond_stroke_width=2.0)
        graph = ProcessGraph(
            process,
            style=style,
            node_width=11.0,
            gap=(0.8, 0.82),
            fit=(13.7, 6.3),
        )
        graph.move_to([0.0, -0.5, 0.0])

        head = VGroup(
            Text(process.title, font_size=30, color="#ECEFF1"),
            Text(process.subtitle, font_size=19, color="#90A4AE"),
        ).arrange(DOWN, buff=0.08)
        head.to_edge(UP, buff=NOTE_TOP)

        self.camera.frame.save_state()
        self.play(FadeIn(head), run_time=0.5)
        graph.reveal_by_layer(self)
        self.wait(0.3)

        graph.trace(self, *process.path_to("oil_out"))
        self.wait(0.2)

        precipitate = graph.node("calcium_citrate")
        self.play(*graph.focus("calcium_citrate"), run_time=0.6)
        play_focus(self, precipitate, scale=0.5, run_time=1.0)
        self.play(
            graph.flow("lime_dissolution", "calcium_citrate"),
            *emphasize(precipitate.equation, color=graph.palette.active),
            run_time=1.1,
        )
        play_restore_focus(self, run_time=1.0)

        self.play(*graph.unfocus(), run_time=0.6)
        self.wait(1.0)


class ProcessStepCardDemo(Scene):
    """Two step cards with RDKit structures: dissolution and deprotonation."""

    def construct(self) -> None:
        process = mescaline_citrate_basing()
        style = style_from_theme("wombat256", font_size=13, bond_stroke_width=2.0)
        keys = ("salt_dissolution", "freebase")
        steps = [process.step(key) for key in keys]
        cards = VGroup(
            *[
                ProcessNode(
                    step,
                    style=style,
                    width=6.4,
                    index=index,
                    eq_font_size=common_eq_font(steps, 6.4 - 0.55),
                    show_structure=True,
                    structure_span=2.0,
                )
                for index, step in enumerate(steps, start=1)
            ]
        ).arrange(RIGHT, buff=0.55)
        if cards.width > 13.4:
            cards.scale(13.4 / cards.width)
        cards.move_to([0.0, 0.0, 0.0])

        self.play(FadeIn(cards[0], shift=UP * 0.15), run_time=0.7)
        self.play(*emphasize(cards[0].equation, color=cards[0].accent), run_time=0.9)
        self.play(FadeIn(cards[1], shift=UP * 0.15), run_time=0.7)
        self.play(*emphasize(cards[1].equation, color=cards[1].accent), run_time=0.9)
        self.wait(0.8)
