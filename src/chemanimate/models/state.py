"""Reaction networks: states, transitions, pathways, and network drawing.

A network is the full graph. States describe chemically meaningful
populations or phases. Transitions describe reactions or operations
between them. Equilibria, reciprocal edges, and cycles are allowed.
A pathway is one selected route through the network.
:class:`ReactionNetworkMobject` loads Manim on first use; layout helpers
and graph types stay headless.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np

from chemanimate.models.chemistry import (
    BALANCE_TOL,
    Term,
    _term_totals,
    format_terms,
    formula_to_tex,
    hill_formula,
)


@dataclass(frozen=True)
class ChemicalState:
    """A system state: species population plus visible observables."""

    key: str
    title: str
    composition: tuple[Term, ...]
    ph: float | tuple[float, float] | None = None
    phase: str | None = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("ChemicalState key cannot be empty")
        if not self.composition:
            raise ValueError(f"State {self.key!r} needs at least one composition term")

    @property
    def atom_counts(self) -> dict[str, float]:
        return {
            symbol: count
            for symbol, count in _term_totals(self.composition)[0].items()
            if abs(count) > BALANCE_TOL
        }

    @property
    def charge(self) -> float:
        charge = _term_totals(self.composition)[1]
        return 0.0 if abs(charge) < BALANCE_TOL else charge

    @property
    def formula(self) -> str:
        """Aggregate Hill formula for the represented population."""
        return hill_formula(self.atom_counts, self.charge)

    def terms_tex(self, *, include_phase: bool = True) -> str:
        return format_terms(self.composition, include_phase=include_phase)

    def ph_tex(self) -> str | None:
        if self.ph is None:
            return None
        if isinstance(self.ph, tuple):
            lo, hi = self.ph
            return rf"\mathrm{{pH}}\;{lo:g}\text{{--}}{hi:g}"
        return rf"\mathrm{{pH}}\approx{self.ph:g}"


@dataclass(frozen=True)
class StateTransition:
    """Directed reaction or operation connecting two system states."""

    key: str
    source: str
    target: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    reversible: bool = False
    conditions: str | None = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("StateTransition key cannot be empty")
        if not self.reactants or not self.products:
            raise ValueError(f"Transition {self.key!r} needs reactants and products")

    @property
    def arrow(self) -> str:
        return "<=>" if self.reversible else "->"

    @property
    def equation_arrow(self) -> str:
        """mhchem arrow, with optional conditions in brackets."""
        return f"{self.arrow}[{self.conditions}]" if self.conditions else self.arrow

    def equation_tex(self, *, include_phase: bool = False) -> str:
        """Compact mhchem equation; phase tags default off (shown on state cards)."""
        reactants = format_terms(self.reactants, include_phase=include_phase)
        products = format_terms(self.products, include_phase=include_phase)
        return formula_to_tex(f"{reactants} {self.equation_arrow} {products}")

    def atom_balance(self) -> dict[str, float]:
        """Product minus reactant atom counts (all zero when balanced)."""
        reactant_atoms, _ = _term_totals(self.reactants)
        product_atoms, _ = _term_totals(self.products)
        symbols = reactant_atoms.keys() | product_atoms.keys()
        return {
            symbol: delta
            for symbol in symbols
            if abs(
                delta := product_atoms.get(symbol, 0.0)
                - reactant_atoms.get(symbol, 0.0)
            )
            > BALANCE_TOL
        }

    def charge_balance(self) -> float:
        """Product minus reactant net charge (zero when balanced)."""
        charge = _term_totals(self.products)[1] - _term_totals(self.reactants)[1]
        return 0.0 if abs(charge) < BALANCE_TOL else charge

    def warnings(self) -> list[str]:
        issues: list[str] = []
        delta = self.atom_balance()
        if delta:
            detail = ", ".join(f"{s}{n:+g}" for s, n in sorted(delta.items()))
            issues.append(f"{self.key}: atom imbalance ({detail})")
        charge = self.charge_balance()
        if charge:
            issues.append(f"{self.key}: charge imbalance ({charge:+g})")
        return issues


@dataclass
class ReactionNetwork:
    """The full graph of chemical states and the hops between them."""

    title: str
    states: tuple[ChemicalState, ...]
    transitions: tuple[StateTransition, ...]
    _state_map: dict[str, ChemicalState] = field(init=False, repr=False)
    _transition_map: dict[str, StateTransition] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._state_map = self._unique(self.states, "state")
        self._transition_map = self._unique(self.transitions, "transition")
        known = set(self._state_map)
        for transition in self.transitions:
            missing = [
                endpoint
                for endpoint in (transition.source, transition.target)
                if endpoint not in known
            ]
            if missing:
                raise ValueError(
                    f"Transition {transition.key!r} has unknown endpoint(s): {missing}"
                )

    @staticmethod
    def _unique(items, label: str) -> dict:
        found = {}
        for item in items:
            if item.key in found:
                raise ValueError(f"Duplicate {label} key {item.key!r}")
            found[item.key] = item
        return found

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(self._state_map)

    def state(self, key: str) -> ChemicalState:
        try:
            return self._state_map[key]
        except KeyError:
            raise KeyError(f"No state {key!r} in {self.title!r}") from None

    def transition(self, key: str) -> StateTransition:
        try:
            return self._transition_map[key]
        except KeyError:
            raise KeyError(f"No transition {key!r} in {self.title!r}") from None

    @cached_property
    def outgoing(self) -> dict[str, tuple[StateTransition, ...]]:
        return {
            key: tuple(t for t in self.transitions if t.source == key)
            for key in self.keys
        }

    @cached_property
    def incoming(self) -> dict[str, tuple[StateTransition, ...]]:
        return {
            key: tuple(t for t in self.transitions if t.target == key)
            for key in self.keys
        }

    def outgoing_neighbors(self, key: str, *, semantic: bool = True) -> tuple[str, ...]:
        self.state(key)
        neighbors = [t.target for t in self.outgoing[key]]
        if semantic:
            neighbors.extend(
                t.source
                for t in self.incoming[key]
                if t.reversible and t.source not in neighbors
            )
        return tuple(dict.fromkeys(neighbors))

    def reachable(self, source: str, *, semantic: bool = True) -> tuple[str, ...]:
        """States reachable from ``source``, in stable breadth-first order."""
        self.state(source)
        seen = {source}
        queue = deque([source])
        order: list[str] = []
        while queue:
            current = queue.popleft()
            for neighbor in self.outgoing_neighbors(current, semantic=semantic):
                if neighbor not in seen:
                    seen.add(neighbor)
                    order.append(neighbor)
                    queue.append(neighbor)
        return tuple(order)

    def shortest_path(
        self, source: str, target: str, *, semantic: bool = True
    ) -> tuple[str, ...]:
        """Shortest state path; empty when the target is unreachable."""
        self.state(source)
        self.state(target)
        queue = deque([source])
        parent: dict[str, str | None] = {source: None}
        while queue:
            current = queue.popleft()
            if current == target:
                break
            for neighbor in self.outgoing_neighbors(current, semantic=semantic):
                if neighbor not in parent:
                    parent[neighbor] = current
                    queue.append(neighbor)
        if target not in parent:
            return ()
        path = [target]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])  # type: ignore[arg-type]
        return tuple(reversed(path))

    @cached_property
    def strongly_connected_components(self) -> tuple[tuple[str, ...], ...]:
        """Tarjan SCCs over directed edges, treating equilibria as bidirectional."""
        index = 0
        stack: list[str] = []
        on_stack: set[str] = set()
        indices: dict[str, int] = {}
        low: dict[str, int] = {}
        components: list[tuple[str, ...]] = []

        def visit(node: str) -> None:
            nonlocal index
            indices[node] = low[node] = index
            index += 1
            stack.append(node)
            on_stack.add(node)
            for neighbor in self.outgoing_neighbors(node):
                if neighbor not in indices:
                    visit(neighbor)
                    low[node] = min(low[node], low[neighbor])
                elif neighbor in on_stack:
                    low[node] = min(low[node], indices[neighbor])
            if low[node] == indices[node]:
                members: list[str] = []
                while True:
                    member = stack.pop()
                    on_stack.remove(member)
                    members.append(member)
                    if member == node:
                        break
                declared = tuple(key for key in self.keys if key in members)
                components.append(declared)

        for key in self.keys:
            if key not in indices:
                visit(key)
        return tuple(components)

    @property
    def cycles(self) -> tuple[tuple[str, ...], ...]:
        loops = {t.source for t in self.transitions if t.source == t.target}
        return tuple(
            component
            for component in self.strongly_connected_components
            if len(component) > 1 or component[0] in loops
        )

    @property
    def equilibrium_pairs(self) -> tuple[tuple[str, str], ...]:
        """State pairs linked by a reversible edge or reciprocal transitions."""
        pairs: list[tuple[str, str]] = []
        directed = {(t.source, t.target) for t in self.transitions}
        for transition in self.transitions:
            if transition.source == transition.target:
                continue
            if transition.reversible or (transition.target, transition.source) in directed:
                pair = tuple(
                    sorted(
                        (transition.source, transition.target),
                        key=self.keys.index,
                    )
                )
                if pair not in pairs:
                    pairs.append(pair)
        return tuple(pairs)

    def transitions_between(self, source: str, target: str) -> tuple[StateTransition, ...]:
        return tuple(
            t for t in self.transitions if t.source == source and t.target == target
        )

    def validate(self) -> list[str]:
        issues: list[str] = []
        for transition in self.transitions:
            issues.extend(transition.warnings())
        return issues


@dataclass(frozen=True)
class ChemicalPathway:
    """An ordered route through a reaction network."""

    states: tuple[ChemicalState, ...]
    transitions: tuple[StateTransition, ...] = ()
    reversed_transitions: tuple[bool, ...] = ()

    def __post_init__(self) -> None:
        if not self.states:
            raise ValueError("ChemicalPathway requires at least one state")
        if len(self.transitions) != len(self.states) - 1:
            raise ValueError("ChemicalPathway needs one transition between each pair of states")
        if len(self.reversed_transitions) != len(self.transitions):
            raise ValueError("reversed_transitions must align with transitions")
        for previous, transition, following, reversed_edge in zip(
            self.states,
            self.transitions,
            self.states[1:],
            self.reversed_transitions,
        ):
            if reversed_edge and not transition.reversible:
                raise ValueError("An irreversible transition cannot be reversed")
            source = transition.target if reversed_edge else transition.source
            target = transition.source if reversed_edge else transition.target
            if previous.key != source or following.key != target:
                raise ValueError("Transition endpoints must match adjacent states")

    @property
    def state_ids(self) -> tuple[str, ...]:
        return tuple(state.key for state in self.states)

    @property
    def transition_ids(self) -> tuple[str, ...]:
        return tuple(transition.key for transition in self.transitions)


def _edge_direction(
    transition: StateTransition,
    source: str,
) -> tuple[str, bool]:
    if transition.source == source:
        return transition.target, False
    if transition.reversible and transition.target == source:
        return transition.source, True
    raise ValueError(
        f"Transition {transition.key!r} is discontinuous after state {source!r}"
    )


def _transition_for_pair(
    network: ReactionNetwork,
    source: str,
    target: str,
) -> tuple[StateTransition, bool]:
    direct = network.transitions_between(source, target)
    if direct:
        return direct[0], False
    reverse = tuple(
        transition
        for transition in network.transitions_between(target, source)
        if transition.reversible
    )
    if reverse:
        return reverse[0], True
    raise ValueError(f"No traversable transition from {source!r} to {target!r}")


def compile_chemical_pathway(
    network: ReactionNetwork,
    *,
    transition_ids: Sequence[str] | None = None,
    source: str | None = None,
    target: str | None = None,
) -> ChemicalPathway:
    """Select one route through ``network`` as an ordered sequence of states.

    Supply explicit ``transition_ids`` for editorial control, or ``source`` and
    ``target`` to use the network's stable breadth-first shortest path.
    Reversible edges may be traversed backwards; irreversible ones may not.
    """
    chosen: list[StateTransition] = []
    reversed_flags: list[bool] = []
    states: list[ChemicalState] = []

    if transition_ids is not None:
        if not transition_ids:
            if source is None:
                raise ValueError("An empty transition pathway requires source")
            states = [network.state(source)]
        else:
            chosen = [network.transition(key) for key in transition_ids]
            current = source or chosen[0].source
            states.append(network.state(current))
            for transition in chosen:
                current, reversed_edge = _edge_direction(transition, current)
                reversed_flags.append(reversed_edge)
                states.append(network.state(current))
            if target is not None and current != target:
                raise ValueError(
                    f"Pathway ends at {current!r}, not requested target {target!r}"
                )
    else:
        if source is None or target is None:
            raise ValueError("Provide transition_ids or both source and target")
        state_ids = network.shortest_path(source, target)
        if not state_ids:
            raise ValueError(f"No pathway from {source!r} to {target!r}")
        states = [network.state(key) for key in state_ids]
        for left, right in zip(state_ids, state_ids[1:]):
            transition, reversed_edge = _transition_for_pair(network, left, right)
            chosen.append(transition)
            reversed_flags.append(reversed_edge)

    return ChemicalPathway(
        states=tuple(states),
        transitions=tuple(chosen),
        reversed_transitions=tuple(reversed_flags),
    )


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


_DRAWING = frozenset({"ReactionNetworkMobject"})


def _install_drawing() -> None:
    from collections.abc import Mapping as LayoutMapping

    from manim import (
        DOWN,
        MathTex,
        RoundedRectangle,
        ShowPassingFlash,
        Text,
        TipableVMobject,
        UP,
        VGroup,
    )

    from chemanimate.models.chemistry import chem_tex_template
    from chemanimate.styles import PRESENTATION_PALETTE, ScenePalette

    def _wrapped_text(
        text: str,
        *,
        max_width: float,
        font_size: int = 22,
        color: str,
        line_buff: float = 0.06,
    ) -> VGroup:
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

    class _FlowConnector(TipableVMobject):
        def __init__(
            self,
            points,
            *,
            tip_length: float = 0.18,
            tip_width: float = 0.16,
            **kwargs,
        ) -> None:
            super().__init__(**kwargs)
            route = [np.array(point, dtype=float) for point in points]
            if len(route) != 4:
                raise ValueError("Flow connectors require four cubic Bézier points")
            self.start_new_path(route[0])
            self.add_cubic_bezier_curve_to(*route[1:])
            self.add_tip(tip_length=tip_length, tip_width=tip_width)

    def _badge(
        tex: str,
        *,
        template,
        color: str,
        fill: str,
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

    class _ChemicalStateCard(VGroup):
        """Compact composition and observable card for one chemical state."""

        def __init__(
            self,
            state: ChemicalState,
            *,
            template,
            palette: ScenePalette,
            width: float = 3.15,
            title_font_size: int = 20,
            formula_font_size: int = 25,
            badge_font_size: int = 13,
            **kwargs,
        ) -> None:
            super().__init__(**kwargs)
            aqueous = state.phase is not None and "aq" in state.phase
            accent = palette.aqua if aqueous else palette.organic
            inner = width - 0.34
            title = _wrapped_text(
                state.title,
                max_width=inner,
                font_size=title_font_size,
                color=palette.ink,
            )
            self.composition = MathTex(
                formula_to_tex(state.terms_tex()),
                font_size=formula_font_size,
                color=palette.ink,
                tex_template=template,
            )
            if self.composition.width > inner:
                self.composition.scale(inner / self.composition.width)

            self.badges = VGroup()
            specs: list[str] = []
            ph = state.ph_tex()
            if ph is not None:
                specs.append(ph)
            if state.phase:
                specs.append(rf"\mathrm{{{state.phase.replace(' ', r'\,')}}}")
            for source in specs:
                self.badges.add(
                    _badge(
                        source,
                        template=template,
                        color=palette.cation,
                        fill=palette.canvas,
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
                fill_color=palette.panel,
                fill_opacity=0.97,
                stroke_width=2.2,
            )
            rows.move_to(self.card)
            self.halo = RoundedRectangle(
                width=self.card.width + 0.14,
                height=self.card.height + 0.14,
                corner_radius=0.18,
                color=palette.cation,
                stroke_width=4,
                fill_opacity=0,
            ).move_to(self.card)
            self.halo.set_stroke(opacity=0)
            self.add(self.card, rows, self.halo)

    class ReactionNetworkMobject(VGroup):
        """Cycle-capable visual graph for :class:`ReactionNetwork`.

        Reversible transitions receive arrowheads at both ends, reciprocal
        transitions bow to opposite sides, and self-transitions route as loops.
        Pass ``layout`` to place nodes; otherwise :func:`circular_layout` is used.
        """

        def __init__(
            self,
            network: ReactionNetwork,
            *,
            palette: ScenePalette | None = None,
            node_width: float = 3.15,
            radius: tuple[float, float] = (5.0, 2.2),
            layout: LayoutMapping[str, np.ndarray] | None = None,
            edge_labels: bool = True,
            fit: tuple[float, float] | None = (13.6, 6.2),
            **kwargs,
        ) -> None:
            super().__init__(**kwargs)
            self.network = network
            palette = palette or PRESENTATION_PALETTE
            self.edge_color = palette.frame
            self.edge_label_color = palette.cation
            self.active_color = palette.cation
            self.template = chem_tex_template()
            positions = self._positions(network.keys, radius=radius, layout=layout)
            self.nodes = {
                state.key: _ChemicalStateCard(
                    state,
                    template=self.template,
                    palette=palette,
                    width=node_width,
                ).move_to(positions[state.key])
                for state in network.states
            }
            self.node_group = VGroup(*(self.nodes[key] for key in network.keys))
            self.edges: dict[str, _FlowConnector] = {}
            self.edge_group = VGroup()
            self.label_group = VGroup()
            self._connect(edge_labels, palette)
            self.add(self.edge_group, self.label_group, self.node_group)
            if fit is not None:
                self._fit_into(*fit)

        @staticmethod
        def _positions(
            keys: tuple[str, ...],
            *,
            radius: tuple[float, float],
            layout: LayoutMapping[str, np.ndarray] | None,
        ) -> dict[str, np.ndarray]:
            if layout is None:
                return circular_layout(keys, radius=radius)
            missing = [key for key in keys if key not in layout]
            if missing:
                raise KeyError(f"layout is missing state(s): {missing}")
            return {key: np.asarray(layout[key], dtype=float) for key in keys}

        def _connect(self, edge_labels: bool, palette: ScenePalette) -> None:
            for transition in self.network.transitions:
                connector, label_point = self._connector(transition)
                connector.set_stroke(color=self.edge_color, width=2.5, opacity=0.85)
                if transition.reversible:
                    connector.add_tip(
                        at_start=True,
                        tip_length=0.16,
                        tip_width=0.14,
                    )
                if edge_labels:
                    equation = MathTex(
                        transition.equation_tex(),
                        font_size=20,
                        color=self.edge_label_color,
                        tex_template=self.template,
                    )
                    if equation.width > 2.8:
                        equation.scale(2.8 / equation.width)
                    backdrop = RoundedRectangle(
                        width=equation.width + 0.16,
                        height=equation.height + 0.1,
                        corner_radius=0.06,
                        stroke_width=0,
                        fill_color=palette.canvas,
                        fill_opacity=0.92,
                    )
                    label = VGroup(backdrop, equation)
                    equation.move_to(backdrop)
                    label.move_to(label_point)
                    self._avoid_label_collisions(label)
                    self.label_group.add(label)
                self.edges[transition.key] = connector
                self.edge_group.add(connector)

        def _avoid_label_collisions(self, label) -> None:
            direction = np.array(label.get_center(), dtype=float)
            direction[2] = 0
            norm = float(np.linalg.norm(direction))
            direction = direction / norm if norm > 1e-8 else UP
            obstacles = [node.card for node in self.nodes.values()] + list(
                self.label_group
            )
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
            reverse = self.network.transitions_between(
                transition.target, transition.source
            )
            if not reverse:
                return 0.0
            return 0.7

        @staticmethod
        def _boundary(card, direction: np.ndarray) -> np.ndarray:
            dx, dy = abs(float(direction[0])), abs(float(direction[1]))
            tx = card.width / (2 * dx) if dx > 1e-9 else float("inf")
            ty = card.height / (2 * dy) if dy > 1e-9 else float("inf")
            return card.get_center() + direction * min(tx, ty)

        def _fit_into(self, width: float, height: float) -> None:
            if self.width > width > 0:
                self.scale(width / self.width)
            if self.height > height > 0:
                self.scale(height / self.height)
            self.move_to([0, 0, 0])

        def focus_state(self, key: str, *, dim: float = 0.25):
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
            connector = self.edges[key].copy()
            connector.pop_tips()
            connector.set_stroke(color=self.active_color, width=7, opacity=1)
            return ShowPassingFlash(connector, time_width=0.5, run_time=run_time)

    globals()["ReactionNetworkMobject"] = ReactionNetworkMobject


def __getattr__(name: str):
    if name not in _DRAWING:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    _install_drawing()
    return globals()[name]


def __dir__():
    return sorted(set(globals()) | _DRAWING)


__all__ = [
    "ChemicalPathway",
    "ChemicalState",
    "ReactionNetwork",
    "ReactionNetworkMobject",
    "StateTransition",
    "circular_layout",
    "compile_chemical_pathway",
]
