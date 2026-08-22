"""Compile cyclic chemical state graphs into deterministic linear plans."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, cast

from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)

SegmentKind = Literal["state", "transition"]


@dataclass(frozen=True)
class StateSegment:
    """One state arrival or directed transition in a selected traversal."""

    index: int
    kind: SegmentKind
    state: ChemicalState | None = None
    transition: StateTransition | None = None
    source: ChemicalState | None = None
    target: ChemicalState | None = None
    is_reversed: bool = False

    def __post_init__(self) -> None:
        if self.index < 0:
            raise ValueError("StateSegment index cannot be negative")
        if self.kind == "state":
            if self.state is None:
                raise ValueError("A state segment requires state")
            if any(
                item is not None
                for item in (self.transition, self.source, self.target)
            ) or self.is_reversed:
                raise ValueError("A state segment cannot contain transition data")
            return
        if self.kind == "transition":
            if self.transition is None or self.source is None or self.target is None:
                raise ValueError(
                    "A transition segment requires transition, source, and target"
                )
            if self.state is not None:
                raise ValueError("A transition segment cannot contain state")
            return
        raise ValueError(f"Unknown segment kind {self.kind!r}")

    @property
    def key(self) -> str:
        item = self.state if self.kind == "state" else self.transition
        if item is None:  # guarded by __post_init__
            raise RuntimeError("Invalid StateSegment")
        return item.key


@dataclass(frozen=True)
class StatePlan:
    """A linear, executable view of a graph that may contain cycles."""

    diagram: ChemicalStateDiagram
    segments: tuple[StateSegment, ...]

    def __post_init__(self) -> None:
        if not self.segments:
            raise ValueError("StatePlan requires at least one segment")
        if tuple(segment.index for segment in self.segments) != tuple(
            range(len(self.segments))
        ):
            raise ValueError("StatePlan segment indices must be contiguous")
        expected = tuple(
            "state" if index % 2 == 0 else "transition"
            for index in range(len(self.segments))
        )
        if tuple(segment.kind for segment in self.segments) != expected:
            raise ValueError("StatePlan segments must alternate state and transition")
        for previous, edge, following in zip(
            self.segments[::2], self.segments[1::2], self.segments[2::2]
        ):
            if edge.source is not previous.state or edge.target is not following.state:
                raise ValueError("Transition segment endpoints must match adjacent states")

    @property
    def states(self) -> tuple[ChemicalState, ...]:
        return tuple(
            cast(ChemicalState, segment.state)
            for segment in self.segments
            if segment.kind == "state"
        )

    @property
    def transitions(self) -> tuple[StateTransition, ...]:
        return tuple(
            cast(StateTransition, segment.transition)
            for segment in self.segments
            if segment.kind == "transition"
        )

    @property
    def reversed_transitions(self) -> tuple[bool, ...]:
        return tuple(
            segment.is_reversed
            for segment in self.segments
            if segment.kind == "transition"
        )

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
    diagram: ChemicalStateDiagram,
    source: str,
    target: str,
) -> tuple[StateTransition, bool]:
    direct = diagram.transitions_between(source, target)
    if direct:
        return direct[0], False
    reverse = tuple(
        transition
        for transition in diagram.transitions_between(target, source)
        if transition.reversible
    )
    if reverse:
        return reverse[0], True
    raise ValueError(f"No traversable transition from {source!r} to {target!r}")


def compile_state_plan(
    diagram: ChemicalStateDiagram,
    *,
    transition_ids: Sequence[str] | None = None,
    source: str | None = None,
    target: str | None = None,
) -> StatePlan:
    """Select a path and compile alternating state/transition segments.

    Supply explicit ``transition_ids`` for editorial control, or ``source`` and
    ``target`` to use the diagram's stable breadth-first shortest path.
    Reversible edges may be traversed backwards; irreversible ones may not.
    """
    chosen: list[StateTransition] = []
    reversed_flags: list[bool] = []
    states: list[ChemicalState] = []

    if transition_ids is not None:
        if not transition_ids:
            if source is None:
                raise ValueError("An empty transition path requires source")
            states = [diagram.state(source)]
        else:
            chosen = [diagram.transition(key) for key in transition_ids]
            current = source or chosen[0].source
            states.append(diagram.state(current))
            for transition in chosen:
                current, reversed_edge = _edge_direction(transition, current)
                reversed_flags.append(reversed_edge)
                states.append(diagram.state(current))
            if target is not None and current != target:
                raise ValueError(
                    f"Path ends at {current!r}, not requested target {target!r}"
                )
    else:
        if source is None or target is None:
            raise ValueError("Provide transition_ids or both source and target")
        state_ids = diagram.shortest_path(source, target)
        if not state_ids:
            raise ValueError(f"No path from {source!r} to {target!r}")
        states = [diagram.state(key) for key in state_ids]
        for left, right in zip(state_ids, state_ids[1:]):
            transition, reversed_edge = _transition_for_pair(diagram, left, right)
            chosen.append(transition)
            reversed_flags.append(reversed_edge)

    segments: list[StateSegment] = []
    if states:
        segments.append(
            StateSegment(
                index=0,
                kind="state",
                state=states[0],
            )
        )
    for transition, reversed_edge, left, right in zip(
        chosen, reversed_flags, states, states[1:]
    ):
        segments.append(
            StateSegment(
                index=len(segments),
                kind="transition",
                transition=transition,
                source=left,
                target=right,
                is_reversed=reversed_edge,
            )
        )
        segments.append(
            StateSegment(
                index=len(segments),
                kind="state",
                state=right,
            )
        )

    return StatePlan(
        diagram=diagram,
        segments=tuple(segments),
    )


__all__ = [
    "SegmentKind",
    "StatePlan",
    "StateSegment",
    "compile_state_plan",
]
