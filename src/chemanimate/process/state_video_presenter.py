"""Manim runtime for headless :mod:`chemanimate.process.state_video` plans."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    MathTex,
    ReplacementTransform,
    RIGHT,
    Text,
    UP,
    VGroup,
)

from chemanimate.process.chemtex import ChemTex, chem_tex_template
from chemanimate.process.state_diagram import ChemicalStateCard, StateDiagramMobject
from chemanimate.process.state_video import StateVideoPlan, StateVideoSegment
from chemanimate.stage import wrapped_text
from chemanimate.molecule.atom_style import style_from_theme

StatePresenter = Callable[[object, "StateVideoPresenter", StateVideoSegment], object]
TransitionPresenter = Callable[[object, "StateVideoPresenter", StateVideoSegment], object]


class StateVideoPresenter:
    """Present an overview and execute its compiled traversal with a minimap."""

    def __init__(
        self,
        plan: StateVideoPlan,
        *,
        state_presenters: Mapping[str, StatePresenter] | None = None,
        transition_presenters: Mapping[str, TransitionPresenter] | None = None,
    ) -> None:
        self.plan = plan
        self.diagram = plan.diagram
        self.style = style_from_theme("wombat256")
        self.tex = ChemTex()
        self.template = chem_tex_template()
        self.graph = StateDiagramMobject(
            self.diagram,
            style=self.style,
            fit=(13.4, 5.65),
        ).shift(DOWN * 0.38)
        self.state_presenters = dict(state_presenters or {})
        self.transition_presenters = dict(transition_presenters or {})
        self.detail = None
        self.heading = VGroup(
            Text(self.diagram.title, font_size=29, color="#ECEFF1"),
            Text(self.diagram.subtitle, font_size=17, color="#90A4AE"),
        ).arrange(DOWN, buff=0.06).to_edge(UP, buff=0.28)
        self.map_label = Text(
            "STATE-DIAGRAM NAVIGATION", font_size=13, color="#EAE788"
        )

    def show_overview(self, scene) -> None:
        scene.play(FadeIn(self.heading), run_time=0.35)
        self.graph.reveal(scene, run_time=0.8)
        self.graph.animate_path(scene, *self.plan.state_ids, run_time=0.3, hold=0.03)
        if self.plan.branch_policy == "announce" and self.plan.omitted_transition_ids:
            note = wrapped_text(
                "The map keeps reversible returns and side equilibria; "
                "the detailed act follows one coherent traversal.",
                max_width=8.5,
                font_size=19,
                color="#EAE788",
            ).to_edge(DOWN, buff=0.24)
            scene.play(FadeIn(note), run_time=0.3)
            scene.wait(0.45)
            scene.play(FadeOut(note), run_time=0.25)
        scene.play(*self.graph.unfocus(), run_time=0.25)
        scene.wait(0.25)

    def enter_detail_mode(self, scene) -> None:
        target = self.graph.copy()
        target.scale_to_fit_width(4.15)
        target.to_corner(UP + RIGHT, buff=0.18).shift(DOWN * 0.28)
        self.map_label.next_to(target, UP, buff=0.04)
        scene.play(
            FadeOut(self.heading),
            ReplacementTransform(self.graph, target),
            run_time=0.7,
        )
        self.graph = target
        scene.play(FadeIn(self.map_label), run_time=0.25)

    def present(self, scene) -> None:
        for segment in self.plan.segments:
            self._clear_detail(scene)
            if segment.kind == "state":
                assert segment.state is not None
                scene.play(*self.graph.focus_state(segment.state.key), run_time=0.24)
                callback = (
                    segment.presenter
                    or self.state_presenters.get(segment.state.key)
                    or self.present_state
                )
            else:
                assert segment.transition is not None
                scene.play(
                    self.graph.animate_transition(segment.transition.key, run_time=0.42),
                    run_time=0.42,
                )
                callback = (
                    segment.presenter
                    or self.transition_presenters.get(segment.transition.key)
                    or self.present_transition
                )
            self.detail = callback(scene, self, segment)
            scene.wait(0.22)

    def finish(self, scene) -> None:
        self._clear_detail(scene)
        scene.play(*self.graph.unfocus(), run_time=0.3)
        final = Text(
            "One state model → overview map → executable traversal",
            font_size=24,
            color="#EAE788",
        ).to_edge(DOWN, buff=0.42)
        scene.play(FadeIn(final), run_time=0.35)
        scene.wait(0.65)
        scene.play(FadeOut(final), FadeOut(self.map_label), FadeOut(self.graph), run_time=0.4)

    def _clear_detail(self, scene) -> None:
        if self.detail is not None:
            scene.play(FadeOut(self.detail), run_time=0.25)
            self.detail = None

    def present_state(self, scene, presenter, segment: StateVideoSegment):
        assert segment.state is not None
        state = segment.state
        title = Text(state.title, font_size=30, color="#ECEFF1")
        title.move_to([-2.0, 2.55, 0])
        card = ChemicalStateCard(
            state,
            tex=self.tex,
            template=self.template,
            palette=self.graph.palette,
            width=5.6,
            title_font_size=25,
            formula_font_size=31,
            badge_font_size=17,
        ).move_to([-2.0, 0.45, 0])
        note = wrapped_text(
            state.note or "This population is the arrival state for the next operation.",
            max_width=6.7,
            font_size=19,
            color="#90A4AE",
        ).next_to(card, DOWN, buff=0.35)
        group = VGroup(title, card, note)
        scene.play(FadeIn(title), FadeIn(card, scale=0.96), run_time=0.45)
        scene.play(FadeIn(note), run_time=0.25)
        return group

    def present_transition(self, scene, presenter, segment: StateVideoSegment):
        assert segment.transition is not None
        transition = segment.transition
        direction = "reverse traversal" if segment.reversed else transition.kind.replace("_", " ")
        title = Text(transition.title, font_size=29, color="#ECEFF1")
        title.move_to([-2.0, 2.45, 0])
        subtitle = Text(direction.upper(), font_size=14, color="#EAE788")
        subtitle.next_to(title, DOWN, buff=0.08)
        equation = MathTex(
            self.tex.equation(transition.as_step()),
            tex_template=self.template,
            font_size=34,
            color=self.graph.palette.equation,
        )
        if equation.width > 7.2:
            equation.scale_to_fit_width(7.2)
        equation.move_to([-2.0, 0.45, 0])
        endpoints = Text(
            f"{segment.source.title}  →  {segment.target.title}",
            font_size=18,
            color="#90A4AE",
        ).next_to(equation, DOWN, buff=0.42)
        group = VGroup(title, subtitle, equation, endpoints)
        scene.play(FadeIn(title), FadeIn(subtitle), run_time=0.3)
        scene.play(FadeIn(equation, shift=UP * 0.08), run_time=0.5)
        scene.play(FadeIn(endpoints), run_time=0.25)
        return group


__all__ = [
    "StatePresenter",
    "StateVideoPresenter",
    "TransitionPresenter",
]
