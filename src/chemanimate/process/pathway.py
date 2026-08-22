"""Compile a reaction network into a linear chemical pathway."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from chemanimate.process.state import (
    ChemicalState,
    ReactionNetwork,
    StateTransition,
)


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


__all__ = [
    "ChemicalPathway",
    "compile_chemical_pathway",
]
