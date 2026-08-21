"""Compile cyclic chemical state graphs into deterministic video traversals."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)

SegmentKind = Literal["state", "transition"]
BranchPolicy = Literal["exclude", "announce"]


@dataclass(frozen=True)
class StateVideoSegment:
    """One state arrival or directed transition in a selected traversal."""

    index: int
    kind: SegmentKind
    state: ChemicalState | None = None
    transition: StateTransition | None = None
    source: ChemicalState | None = None
    target: ChemicalState | None = None
    reversed: bool = False
    presenter: Callable[..., Any] | None = None

    @property
    def key(self) -> str:
        item = self.state if self.kind == "state" else self.transition
        assert item is not None
        return item.key


@dataclass(frozen=True)
class StateVideoPlan:
    """A linear, executable view of a graph that may contain cycles."""

    diagram: ChemicalStateDiagram
    states: tuple[ChemicalState, ...]
    transitions: tuple[StateTransition, ...]
    segments: tuple[StateVideoSegment, ...]
    reversed_transitions: tuple[bool, ...]
    branch_policy: BranchPolicy
    omitted_transition_ids: tuple[str, ...]

    @property
    def state_ids(self) -> tuple[str, ...]:
        return tuple(state.key for state in self.states)

    @property
    def transition_ids(self) -> tuple[str, ...]:
        return tuple(transition.key for transition in self.transitions)


def _edge_direction(
    diagram: ChemicalStateDiagram,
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


def compile_state_video(
    diagram: ChemicalStateDiagram,
    *,
    transition_ids: Sequence[str] | None = None,
    source: str | None = None,
    target: str | None = None,
    branch_policy: BranchPolicy = "exclude",
    presenters: Mapping[str, Callable[..., Any]] | None = None,
) -> StateVideoPlan:
    """Select a path and compile alternating state/transition segments.

    Supply explicit ``transition_ids`` for editorial control, or ``source`` and
    ``target`` to use the diagram's stable breadth-first shortest path.
    Reversible edges may be traversed backwards; irreversible ones may not.
    """
    if branch_policy not in ("exclude", "announce"):
        raise ValueError(f"Unknown branch policy {branch_policy!r}")
    callbacks = presenters or {}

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
                current, reversed_edge = _edge_direction(diagram, transition, current)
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

    segments: list[StateVideoSegment] = []
    if states:
        segments.append(
            StateVideoSegment(
                index=0,
                kind="state",
                state=states[0],
                presenter=callbacks.get(states[0].key),
            )
        )
    for transition, reversed_edge, left, right in zip(
        chosen, reversed_flags, states, states[1:]
    ):
        segments.append(
            StateVideoSegment(
                index=len(segments),
                kind="transition",
                transition=transition,
                source=left,
                target=right,
                reversed=reversed_edge,
                presenter=callbacks.get(transition.key),
            )
        )
        segments.append(
            StateVideoSegment(
                index=len(segments),
                kind="state",
                state=right,
                presenter=callbacks.get(right.key),
            )
        )

    selected = {transition.key for transition in chosen}
    omitted = tuple(
        transition.key for transition in diagram.transitions if transition.key not in selected
    )
    return StateVideoPlan(
        diagram=diagram,
        states=tuple(states),
        transitions=tuple(chosen),
        segments=tuple(segments),
        reversed_transitions=tuple(reversed_flags),
        branch_policy=branch_policy,
        omitted_transition_ids=omitted,
    )


__all__ = [
    "BranchPolicy",
    "StateVideoPlan",
    "StateVideoSegment",
    "compile_state_video",
]
