"""Reaction networks: states, transitions, and pathways.

A network is the full graph. States describe chemically meaningful
populations or phases. Transitions describe reactions or operations
between them. Equilibria, reciprocal edges, and cycles are allowed.
A pathway is one selected route through the network.
:func:`compile_pathway_beats` zips that walk into hops. Graph types are
headless. Node placement lives in :mod:`chemanimate.drawing.layout`.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property

from chemanimate.models.chemistry import (
    BALANCE_TOL,
    Step,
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
    """Directed hop between two system states, carrying a :class:`Step`."""

    key: str
    source: str
    target: str
    step: Step

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("StateTransition key cannot be empty")

    @property
    def reactants(self) -> tuple[Term, ...]:
        return self.step.reactants

    @property
    def products(self) -> tuple[Term, ...]:
        return self.step.products

    @property
    def reversible(self) -> bool:
        return self.step.reversible

    @property
    def conditions(self):
        return self.step.conditions

    @property
    def arrow(self) -> str:
        return self.step.arrow

    @property
    def equation_arrow(self) -> str:
        return self.step.equation_arrow

    def equation_tex(self, *, include_phase: bool = False) -> str:
        return self.step.equation_tex(include_phase=include_phase)

    def atom_balance(self) -> dict[str, float]:
        return self.step.atom_balance()

    def charge_balance(self) -> float:
        return self.step.charge_balance()

    def warnings(self) -> list[str]:
        return self.step.warnings()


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


@dataclass(frozen=True)
class PathwayBeat:
    """One hop on a compiled pathway: source state, transition, target state."""

    index: int
    source: ChemicalState
    target: ChemicalState
    transition: StateTransition
    reversed: bool

    @property
    def step(self) -> Step:
        return self.transition.step

    @property
    def substrate(self) -> Term:
        return self.step.substrate

    @property
    def product(self) -> Term:
        return self.step.product

    @property
    def mapped(self) -> bool:
        return bool(self.step.mapping)


def compile_pathway_beats(pathway: ChemicalPathway) -> tuple[PathwayBeat, ...]:
    """Turn a linear pathway into indexable hops."""
    return tuple(
        PathwayBeat(
            index=index,
            source=source,
            target=target,
            transition=transition,
            reversed=reversed_edge,
        )
        for index, (source, target, transition, reversed_edge) in enumerate(
            zip(
                pathway.states,
                pathway.states[1:],
                pathway.transitions,
                pathway.reversed_transitions,
            )
        )
    )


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


__all__ = [
    "ChemicalPathway",
    "ChemicalState",
    "ReactionNetwork",
    "StateTransition",
    "compile_chemical_pathway",
    "compile_pathway_beats",
    "PathwayBeat",
]
