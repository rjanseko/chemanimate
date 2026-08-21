"""Headless chemical state diagrams with cyclic graph algorithms.

States describe chemically meaningful populations or phases.  Transitions
describe reactions/operations between them; unlike :class:`Process`, the graph
is intentionally allowed to contain equilibria, reciprocal edges and cycles.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from functools import cached_property

from chemanimate.process.model import (
    BALANCE_TOL,
    BufferNote,
    ConstantNote,
    Step,
    Term,
    hill_formula,
)


@dataclass(frozen=True)
class ChemicalState:
    """A system state: species population plus optional observables."""

    key: str
    title: str
    composition: tuple[Term, ...]
    ph: float | tuple[float, float] | None = None
    phase: str | None = None
    temperature_c: float | None = None
    solvent: str | None = None
    energy: float | None = None
    free_energy: float | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("ChemicalState key cannot be empty")
        if not self.composition:
            raise ValueError(f"State {self.key!r} needs at least one composition term")

    @property
    def atom_counts(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for term in self.composition:
            for symbol, count in term.reagent.atom_counts.items():
                totals[symbol] = totals.get(symbol, 0.0) + count * term.count
        return {key: value for key, value in totals.items() if abs(value) > BALANCE_TOL}

    @property
    def charge(self) -> float:
        return sum(term.reagent.charge * term.count for term in self.composition)

    @property
    def formula(self) -> str:
        """Aggregate Hill formula for the represented population."""
        return hill_formula(self.atom_counts, self.charge)


@dataclass(frozen=True)
class StateTransition:
    """Directed reaction or operation connecting two system states."""

    key: str
    source: str
    target: str
    title: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    reversible: bool = False
    equilibrium: bool = False
    conditions: str | None = None
    rate_constant: ConstantNote | None = None
    equilibrium_constant: ConstantNote | None = None
    note: BufferNote | ConstantNote | None = None
    kind: str = "reaction"

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("StateTransition key cannot be empty")
        if not self.reactants or not self.products:
            raise ValueError(f"Transition {self.key!r} needs reactants and products")
        if self.equilibrium and not self.reversible:
            object.__setattr__(self, "reversible", True)

    @property
    def arrow(self) -> str:
        return "<=>" if self.reversible else "->"

    def as_step(self) -> Step:
        """Adapt to the shared chemistry/equation implementation."""
        return Step(
            key=self.key,
            title=self.title,
            reactants=self.reactants,
            products=self.products,
            arrow=self.arrow,
            over=self.conditions,
            kind=self.kind,
            note=self.note or self.equilibrium_constant or self.rate_constant,
        )

    def atom_balance(self) -> dict[str, float]:
        return self.as_step().atom_balance()

    def charge_balance(self) -> float:
        return self.as_step().charge_balance()

    def warnings(self) -> list[str]:
        return self.as_step().warnings()


@dataclass
class ChemicalStateDiagram:
    """A directed, cycle-aware graph of chemical states and transitions."""

    title: str
    states: tuple[ChemicalState, ...]
    transitions: tuple[StateTransition, ...]
    subtitle: str = ""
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

    def incoming_neighbors(self, key: str, *, semantic: bool = True) -> tuple[str, ...]:
        self.state(key)
        neighbors = [t.source for t in self.incoming[key]]
        if semantic:
            neighbors.extend(
                t.target
                for t in self.outgoing[key]
                if t.reversible and t.target not in neighbors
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
