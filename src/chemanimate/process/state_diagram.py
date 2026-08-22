"""Manim cards and routed arrows for cyclic chemical state diagrams."""

from __future__ import annotations

import math

import numpy as np
from manim import (
    AnimationGroup,
    Create,
    DOWN,
    FadeIn,
    Indicate,
    MathTex,
    Restore,
    RoundedRectangle,
    ShowPassingFlash,
    Text,
    UP,
    VGroup,
)

from chemanimate.process.chemtex import ChemTex, chem_tex_template
from chemanimate.process.flowchart import FlowConnector, GraphPalette, badge, palette_from_style
from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)
from chemanimate.stage import wrapped_text
from chemanimate.molecule.atom_style import AtomStyle
from chemanimate.molecule.themes import style_from_theme


def circular_layout(
    keys: tuple[str, ...],
    *,
    radius: tuple[float, float] = (5.0, 2.25),
    start_angle: float = math.pi,
) -> dict[str, np.ndarray]:
    """Deterministic elliptical layout, stable in declaration order."""
    count = max(len(keys), 1)
    rx, ry = radius
    return {
        key: np.array(
            [
                rx * math.cos(start_angle - 2 * math.pi * index / count),
                ry * math.sin(start_angle - 2 * math.pi * index / count),
                0.0,
            ]
        )
        for index, key in enumerate(keys)
    }


class ChemicalStateCard(VGroup):
    """Compact composition and observable card for one chemical state."""

    def __init__(
        self,
        state: ChemicalState,
        *,
        tex: ChemTex,
        template,
        palette: GraphPalette,
        width: float = 3.15,
        title_font_size: int = 20,
        formula_font_size: int = 25,
        badge_font_size: int = 13,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.state = state
        self.palette = palette
        accent = palette.accent_for("equilibrium" if state.phase == "aq" else "partition")
        inner = width - 0.34
        title = wrapped_text(
            state.title,
            max_width=inner,
            font_size=title_font_size,
            color=palette.title,
        )
        body = " + ".join(
            tex.formula(
                term.reagent.tex,
                count=term.count,
                phase=term.phase or term.reagent.phase,
                marker=term.marker,
            )
            for term in state.composition
        )
        self.composition = MathTex(
            tex.wrap(body),
            font_size=formula_font_size,
            color=palette.equation,
            tex_template=template,
        )
        if self.composition.width > inner:
            self.composition.scale(inner / self.composition.width)

        self.badges = VGroup()
        specs: list[str] = []
        if state.ph is not None:
            specs.append(tex.ph(state.ph))
        if state.phase:
            phase_tex = state.phase.replace(" ", r"\,")
            specs.append(rf"\mathrm{{{phase_tex}}}")
        if state.temperature_c is not None:
            specs.append(tex.temperature(state.temperature_c))
        for source in specs:
            self.badges.add(
                badge(
                    source,
                    template=template,
                    color=palette.active,
                    font_size=badge_font_size,
                )
            )
        if len(self.badges):
            self.badges.arrange(buff=0.1)
            if self.badges.width > inner:
                self.badges.scale(inner / self.badges.width)

        rows = VGroup(title, self.composition)
        if len(self.badges):
            rows.add(self.badges)
        rows.arrange(DOWN, buff=0.11)
        self.card = RoundedRectangle(
            width=width,
            height=max(1.25, rows.height + 0.34),
            corner_radius=0.13,
            color=accent,
            fill_color=palette.card_fill,
            fill_opacity=0.97,
            stroke_width=2.2,
        )
        rows.move_to(self.card)
        self.halo = RoundedRectangle(
            width=self.card.width + 0.14,
            height=self.card.height + 0.14,
            corner_radius=0.18,
            color=palette.active,
            stroke_width=4,
            fill_opacity=0,
        ).move_to(self.card)
        self.halo.set_stroke(opacity=0)
        self.add(self.card, rows, self.halo)


class StateDiagramMobject(VGroup):
    """Cycle-capable visual graph for :class:`ChemicalStateDiagram`.

    Reversible transitions receive arrowheads at both ends, reciprocal
    transitions bow to opposite sides, and self-transitions route as loops.
    """

    def __init__(
        self,
        diagram: ChemicalStateDiagram,
        *,
        style: AtomStyle | None = None,
        palette: GraphPalette | None = None,
        tex: ChemTex | None = None,
        node_width: float = 3.15,
        radius: tuple[float, float] = (5.0, 2.2),
        edge_labels: bool = True,
        fit: tuple[float, float] | None = (13.6, 6.2),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.diagram = diagram
        self.style = style or style_from_theme()
        self.palette = palette or palette_from_style(self.style)
        self.tex = tex or ChemTex()
        self.template = chem_tex_template()
        self.positions = circular_layout(diagram.keys, radius=radius)
        self.nodes = {
            state.key: ChemicalStateCard(
                state,
                tex=self.tex,
                template=self.template,
                palette=self.palette,
                width=node_width,
            ).move_to(self.positions[state.key])
            for state in diagram.states
        }
        self.node_group = VGroup(*(self.nodes[key] for key in diagram.keys))
        self.edges: dict[str, VGroup] = {}
        self.edge_group = VGroup()
        self.label_group = VGroup()
        self._connect(edge_labels)
        self.add(self.edge_group, self.label_group, self.node_group)
        if fit is not None:
            self.fit_into(*fit)

    def _connect(self, edge_labels: bool) -> None:
        for transition in self.diagram.transitions:
            connector, label_point = self._connector(transition)
            connector.set_stroke(color=self.palette.edge, width=2.5, opacity=0.85)
            if transition.reversible:
                connector.add_tip(
                    at_start=True,
                    tip_length=0.16,
                    tip_width=0.14,
                )
            group = VGroup(connector)
            group.connector = connector
            group.transition = transition
            if edge_labels:
                equation = MathTex(
                    self._compact_equation(transition),
                    font_size=20,
                    color=self.palette.edge_label,
                    tex_template=self.template,
                )
                if equation.width > 2.8:
                    equation.scale(2.8 / equation.width)
                backdrop = RoundedRectangle(
                    width=equation.width + 0.16,
                    height=equation.height + 0.1,
                    corner_radius=0.06,
                    stroke_width=0,
                    fill_color=self.palette.badge_fill,
                    fill_opacity=0.92,
                )
                label = VGroup(backdrop, equation)
                equation.move_to(backdrop)
                label.move_to(label_point)
                self._avoid_label_collisions(label)
                group.label = label
                self.label_group.add(label)
            self.edges[transition.key] = group
            self.edge_group.add(connector)

    def _avoid_label_collisions(self, label) -> None:
        """Nudge labels radially until their boxes clear cards and prior labels."""
        direction = np.array(label.get_center(), dtype=float)
        direction[2] = 0
        norm = float(np.linalg.norm(direction))
        direction = direction / norm if norm > 1e-8 else UP
        obstacles = [node.card for node in self.nodes.values()] + list(self.label_group)
        for _ in range(32):
            if not any(self._box_overlap(label, item) > 0.004 for item in obstacles):
                return
            label.shift(direction * 0.09)

    @staticmethod
    def _box_overlap(first, second) -> float:
        width = max(
            0.0,
            min(first.get_right()[0], second.get_right()[0])
            - max(first.get_left()[0], second.get_left()[0]),
        )
        height = max(
            0.0,
            min(first.get_top()[1], second.get_top()[1])
            - max(first.get_bottom()[1], second.get_bottom()[1]),
        )
        return float(width * height)

    def _connector(self, transition: StateTransition):
        src = self.nodes[transition.source].card
        dst = self.nodes[transition.target].card
        if transition.source == transition.target:
            top = src.get_top()
            start = top + np.array([-src.width * 0.24, 0.0, 0.0])
            end = top + np.array([src.width * 0.24, 0.0, 0.0])
            lift = max(0.8, src.height * 0.7)
            points = [
                start,
                start + np.array([-0.4, lift, 0.0]),
                end + np.array([0.4, lift, 0.0]),
                end,
            ]
            connector = FlowConnector(points, tip_length=0.17, tip_width=0.15)
            return connector, top + UP * (lift + 0.22)

        a, b = src.get_center(), dst.get_center()
        direction = b - a
        distance = float(np.linalg.norm(direction[:2]))
        unit = direction / max(distance, 1e-9)
        normal = np.array([-unit[1], unit[0], 0.0])
        bend = self._bend(transition)
        start = self._boundary(src, unit)
        end = self._boundary(dst, -unit)
        control = distance * 0.34
        points = [
            start,
            start + unit * control + normal * bend,
            end - unit * control + normal * bend,
            end,
        ]
        connector = FlowConnector(points, tip_length=0.17, tip_width=0.15)
        midpoint = connector.point_from_proportion(0.5)
        offset = normal * (0.34 + (0.22 if bend else 0.0))
        return connector, midpoint + offset

    def _bend(self, transition: StateTransition) -> float:
        reverse = self.diagram.transitions_between(transition.target, transition.source)
        if not reverse:
            return 0.0
        # Direction reversal also reverses the normal, so the same signed bend
        # puts reciprocal arrows on physically opposite sides.
        return 0.7

    def _compact_equation(self, transition: StateTransition) -> str:
        """Equation label without redundant phase tags already shown on cards."""
        def side(terms) -> str:
            return " + ".join(
                self.tex.formula(
                    term.reagent.tex,
                    count=term.count,
                    marker=term.marker,
                )
                for term in terms
            )

        arrow = self.tex.arrow(transition.arrow, transition.conditions)
        return self.tex.wrap(f"{side(transition.reactants)} {arrow} {side(transition.products)}")

    @staticmethod
    def _boundary(card, direction: np.ndarray) -> np.ndarray:
        dx, dy = abs(float(direction[0])), abs(float(direction[1]))
        tx = card.width / (2 * dx) if dx > 1e-9 else float("inf")
        ty = card.height / (2 * dy) if dy > 1e-9 else float("inf")
        return card.get_center() + direction * min(tx, ty)

    def fit_into(self, width: float, height: float) -> StateDiagramMobject:
        if self.width > width > 0:
            self.scale(width / self.width)
        if self.height > height > 0:
            self.scale(height / self.height)
        self.move_to([0, 0, 0])
        return self

    def node(self, key: str) -> ChemicalStateCard:
        return self.nodes[key]

    def edge(self, key: str) -> VGroup:
        return self.edges[key]

    def reveal(
        self,
        scene,
        *,
        run_time: float = 1.1,
        lag_ratio: float = 0.08,
    ) -> None:
        """Reveal cards, then transition arrows and equation labels."""
        scene.add(self)
        objects = list(self.node_group) + list(self.edge_group) + list(self.label_group)
        for item in objects:
            item.save_state()
            item.set_opacity(0)
        scene.play(
            AnimationGroup(
                *(Restore(node) for node in self.node_group),
                lag_ratio=lag_ratio,
            ),
            run_time=run_time,
        )
        scene.play(
            AnimationGroup(
                *(Restore(item) for item in [*self.edge_group, *self.label_group]),
                lag_ratio=lag_ratio,
            ),
            run_time=run_time,
        )

    def focus_state(self, key: str, *, dim: float = 0.25):
        """Animations that isolate one state and reveal its halo."""
        animations = []
        for other, node in self.nodes.items():
            animations.append(node.animate.set_opacity(1 if other == key else dim))
            animations.append(
                node.halo.animate.set_stroke(opacity=1 if other == key else 0)
            )
        return animations

    def unfocus(self):
        return [
            animation
            for node in self.nodes.values()
            for animation in (
                node.animate.set_opacity(1),
                node.halo.animate.set_stroke(opacity=0),
            )
        ]

    def animate_transition(self, key: str, *, run_time: float = 0.8):
        """Send an active-color pulse along one transition."""
        connector = self.edges[key].connector.copy()
        connector.pop_tips()
        connector.set_stroke(color=self.palette.active, width=7, opacity=1)
        return ShowPassingFlash(connector, time_width=0.5, run_time=run_time)

    def animate_path(
        self, scene, *states: str, run_time: float = 0.7, hold: float = 0.15
    ) -> None:
        """Focus and pulse transitions along a state path."""
        for index, key in enumerate(states):
            animations = list(self.focus_state(key))
            if index:
                candidates = self.diagram.transitions_between(states[index - 1], key)
                if not candidates:
                    candidates = tuple(
                        transition
                        for transition in self.diagram.transitions_between(
                            key, states[index - 1]
                        )
                        if transition.reversible
                    )
                if candidates:
                    animations.append(
                        self.animate_transition(candidates[0].key, run_time=run_time)
                    )
            scene.play(*animations, run_time=run_time)
            if hold:
                scene.wait(hold)

    def highlight_equilibrium(self, source: str, target: str):
        """Indicate both states and every edge in an equilibrium pair."""
        transitions = [
            transition
            for transition in self.diagram.transitions
            if {transition.source, transition.target} == {source, target}
        ]
        return AnimationGroup(
            Indicate(self.nodes[source], color=self.palette.active),
            Indicate(self.nodes[target], color=self.palette.active),
            *(Indicate(self.edges[t.key].connector, color=self.palette.active) for t in transitions),
        )

    def highlight_cycle(self, *states: str):
        """Indicate cards in a supplied cycle (or the first detected SCC)."""
        if not states:
            states = self.diagram.cycles[0] if self.diagram.cycles else ()
        return AnimationGroup(
            *(Indicate(self.nodes[key], color=self.palette.active) for key in states),
            lag_ratio=0.08,
        )
