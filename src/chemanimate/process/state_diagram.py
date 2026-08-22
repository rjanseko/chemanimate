"""Manim cards and routed arrows for cyclic chemical state diagrams."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from manim import (
    DOWN,
    LEFT,
    MathTex,
    RoundedRectangle,
    ShowPassingFlash,
    Text,
    TipableVMobject,
    UP,
    VGroup,
)

from chemanimate.models.equation import chem_tex_template, formula_to_tex
from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)
from chemanimate.styles import AtomStyle, style_from_theme

CARD_FILL = "#161C22"
CARD_BACK = "#0E1319"
CAPTION = "#78909C"
_ARROWS = frozenset({"->", "<-", "<=>", "<->"})


def _wrapped_text(
    text: str,
    *,
    max_width: float,
    font_size: int = 22,
    color: str = CAPTION,
    line_buff: float = 0.06,
) -> VGroup:
    """Word-wrap into a left-aligned stack of Text lines."""
    words = text.split()
    if not words:
        return VGroup(Text("", font_size=font_size, color=color))
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if Text(trial, font_size=font_size, color=color).width <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return VGroup(
        *[Text(line, font_size=font_size, color=color) for line in lines]
    ).arrange(DOWN, buff=line_buff, aligned_edge=LEFT)


@dataclass(frozen=True)
class _GraphPalette:
    accent: dict[str, str]
    default_accent: str
    title: str
    equation: str
    edge: str
    edge_label: str
    active: str
    card_fill: str = CARD_FILL
    badge_fill: str = CARD_BACK

    def accent_for(self, kind: str) -> str:
        return self.accent.get(kind, self.default_accent)


def _palette_from_style(style: AtomStyle) -> _GraphPalette:
    return _GraphPalette(
        accent={
            "dissolution": style.color_for("O"),
            "equilibrium": style.color_for("Ca"),
            "acid_base": style.color_for("N"),
            "precipitation": style.negative_charge_color,
            "partition": style.color_for("S"),
        },
        default_accent=style.color_for("C"),
        title=style.color_for("H"),
        equation=style.color_for("H"),
        edge=style.bond_color,
        edge_label=style.positive_charge_color,
        active=style.positive_charge_color,
    )


def _rounded_path(route, radius: float = 0.45) -> list[tuple[np.ndarray, ...]]:
    """Build cubic segments without spline overshoot around route corners."""
    segments: list[tuple[np.ndarray, ...]] = []

    def straight(start, end):
        delta = end - start
        segments.append((start, start + delta / 3, start + 2 * delta / 3, end))

    cursor = route[0]
    for before, corner, after in zip(route, route[1:], route[2:]):
        incoming, outgoing = corner - before, after - corner
        len_in = float(np.linalg.norm(incoming))
        len_out = float(np.linalg.norm(outgoing))
        if len_in < 1e-9 or len_out < 1e-9:
            continue
        unit_in, unit_out = incoming / len_in, outgoing / len_out
        cut = min(radius, len_in / 2, len_out / 2)
        entry, exit_ = corner - unit_in * cut, corner + unit_out * cut
        straight(cursor, entry)
        segments.append(
            (entry, corner - unit_in * cut * 0.45, corner + unit_out * cut * 0.45, exit_)
        )
        cursor = exit_
    straight(cursor, route[-1])
    return segments


class _FlowConnector(TipableVMobject):
    def __init__(
        self,
        points,
        *,
        tip_length: float = 0.18,
        tip_width: float = 0.16,
        corner_radius: float = 0.45,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        route = [np.array(point, dtype=float) for point in points]
        if len(route) == 4:
            self.start_new_path(route[0])
            self.add_cubic_bezier_curve_to(*route[1:])
        else:
            segments = _rounded_path(route, corner_radius)
            self.start_new_path(segments[0][0])
            for segment in segments:
                self.add_cubic_bezier_curve_to(*segment[1:])
        self.add_tip(tip_length=tip_length, tip_width=tip_width)


def _badge(
    tex: str,
    *,
    template,
    color: str,
    fill: str = CARD_BACK,
    font_size: int = 15,
    pad: tuple[float, float] = (0.2, 0.13),
) -> VGroup:
    label = MathTex(tex, font_size=font_size, color=color, tex_template=template)
    chip = RoundedRectangle(
        width=label.width + pad[0],
        height=label.height + pad[1],
        corner_radius=0.07,
        color=color,
        fill_color=fill,
        fill_opacity=0.9,
        stroke_width=1.2,
        stroke_opacity=0.65,
    )
    label.move_to(chip)
    return VGroup(chip, label)


def _formula(
    src: str,
    *,
    count: float = 1.0,
    phase: str | None = None,
    marker: str | None = None,
) -> str:
    coefficient = "" if abs(count - 1.0) < 1e-9 else f"{count:g}"
    body = " ".join(part for part in (coefficient, src) if part)
    if phase:
        body += f" ({phase})"
    if marker:
        body += f" {marker}"
    return body


def _composition(terms, *, include_phase: bool) -> str:
    return " + ".join(
        _formula(
            term.reagent.tex,
            count=term.count,
            phase=(term.phase or term.reagent.phase) if include_phase else None,
            marker=term.marker,
        )
        for term in terms
    )


def _arrow(kind: str, conditions: str | None = None) -> str:
    if kind not in _ARROWS:
        raise ValueError(f"Unknown arrow {kind!r}; use one of {sorted(_ARROWS)}")
    return f"{kind}[{conditions}]" if conditions else kind


def _ph(value: float | tuple[float, float]) -> str:
    if isinstance(value, tuple):
        lo, hi = value
        return rf"\mathrm{{pH}}\;{lo:g}\text{{--}}{hi:g}"
    return rf"\mathrm{{pH}}\approx{value:g}"


def _circular_layout(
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


class _ChemicalStateCard(VGroup):
    """Compact composition and observable card for one chemical state."""

    def __init__(
        self,
        state: ChemicalState,
        *,
        template,
        palette: _GraphPalette,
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
        title = _wrapped_text(
            state.title,
            max_width=inner,
            font_size=title_font_size,
            color=palette.title,
        )
        body = _composition(state.composition, include_phase=True)
        self.composition = MathTex(
            formula_to_tex(body),
            font_size=formula_font_size,
            color=palette.equation,
            tex_template=template,
        )
        if self.composition.width > inner:
            self.composition.scale(inner / self.composition.width)

        self.badges = VGroup()
        specs: list[str] = []
        if state.ph is not None:
            specs.append(_ph(state.ph))
        if state.phase:
            phase_tex = state.phase.replace(" ", r"\,")
            specs.append(rf"\mathrm{{{phase_tex}}}")
        for source in specs:
            self.badges.add(
                _badge(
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
        palette: _GraphPalette | None = None,
        node_width: float = 3.15,
        radius: tuple[float, float] = (5.0, 2.2),
        edge_labels: bool = True,
        fit: tuple[float, float] | None = (13.6, 6.2),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.diagram = diagram
        self.style = style or style_from_theme()
        self.palette = palette or _palette_from_style(self.style)
        self.template = chem_tex_template()
        self.positions = _circular_layout(diagram.keys, radius=radius)
        self.nodes = {
            state.key: _ChemicalStateCard(
                state,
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
            connector = _FlowConnector(points, tip_length=0.17, tip_width=0.15)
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
        connector = _FlowConnector(points, tip_length=0.17, tip_width=0.15)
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
        reactants = _composition(transition.reactants, include_phase=False)
        products = _composition(transition.products, include_phase=False)
        arrow = _arrow(transition.arrow, transition.conditions)
        return formula_to_tex(f"{reactants} {arrow} {products}")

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
