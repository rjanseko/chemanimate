"""Headless molecular presentation specifications for state-video roadmaps.

This module decides *what* to draw without importing Manim.  The corresponding
runtime in :mod:`chemanimate.process.state_molecule_presenter` decides how to
draw and animate it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from chemanimate.process.model import Reagent, Term
from chemanimate.process.state_video import StateVideoPlan, StateVideoSegment

ActorKind = Literal["structure", "ion", "association"]
ContinuityMethod = Literal["scaffold_crossfade", "association", "phase_move"]

_BULK_KEYS = frozenset({"water"})
_ION_KEYS = frozenset({"calcium", "hydroxide", "hydronium", "lime"})
_CITRATE_KEYS = frozenset(
    {"dihydrogen_citrate", "hydrogen_citrate", "citrate", "calcium_citrate"}
)
_MESCALINE_KEYS = frozenset({"mescalinium", "mescaline", "mescaline_oil"})


@dataclass(frozen=True)
class MoleculeActorSpec:
    """One meaningful structure or compact formula actor."""

    reagent: Reagent
    term_count: float
    phase: str
    kind: ActorKind
    label: str

    @property
    def reagent_id(self) -> str:
        return self.reagent.key


@dataclass(frozen=True)
class StateMoleculeSpec:
    """Molecular panel attached to one state arrival segment."""

    segment_index: int
    state_id: str
    actors: tuple[MoleculeActorSpec, ...]


@dataclass(frozen=True)
class ContinuityPair:
    """How a principal actor continues through a transition."""

    source_reagent_id: str
    target_reagent_id: str
    method: ContinuityMethod
    focus: str


@dataclass(frozen=True)
class TransitionMoleculeSpec:
    """Molecular choreography attached to one transition segment."""

    segment_index: int
    transition_id: str
    source_state_id: str
    target_state_id: str
    reactants: tuple[MoleculeActorSpec, ...]
    products: tuple[MoleculeActorSpec, ...]
    continuity: tuple[ContinuityPair, ...]


@dataclass(frozen=True)
class MolecularVideoSpec:
    """Complete, segment-indexed molecular view of a ``StateVideoPlan``."""

    plan: StateVideoPlan
    states: tuple[StateMoleculeSpec, ...]
    transitions: tuple[TransitionMoleculeSpec, ...]

    def state(self, state_id: str) -> StateMoleculeSpec:
        return next(item for item in self.states if item.state_id == state_id)

    def transition(self, transition_id: str) -> TransitionMoleculeSpec:
        return next(
            item for item in self.transitions if item.transition_id == transition_id
        )


def _actor(term: Term) -> MoleculeActorSpec:
    reagent = term.reagent
    phase = term.phase or reagent.phase
    if reagent.key == "calcium_citrate":
        kind: ActorKind = "association"
    elif reagent.key in _ION_KEYS or _carbon_count(reagent) < 2:
        kind = "ion"
    else:
        kind = "structure"
    return MoleculeActorSpec(
        reagent=reagent,
        term_count=term.count,
        phase=phase,
        kind=kind,
        label=reagent.tex,
    )


def _carbon_count(reagent: Reagent) -> float:
    return reagent.atom_counts.get("C", 0.0)


def select_principal_species(
    terms: Sequence[Term],
    *,
    override: Sequence[str] | None = None,
    max_actors: int = 3,
) -> tuple[MoleculeActorSpec, ...]:
    """Select meaningful actors while suppressing bulk solvent and duplicates.

    Organic structures rank first, followed by associations and compact ions.
    ``override`` is an ordered reagent-key registry entry and is validated
    against the supplied population.
    """

    by_key = {term.reagent.key: term for term in terms}
    if override is not None:
        missing = [key for key in override if key not in by_key]
        if missing:
            raise KeyError(f"Unknown selection override reagent(s): {missing}")
        return tuple(_actor(by_key[key]) for key in dict.fromkeys(override))

    candidates = [
        term for term in terms if term.reagent.key not in _BULK_KEYS
    ]

    def rank(term: Term) -> tuple[int, float, str]:
        actor = _actor(term)
        priority = {"structure": 0, "association": 1, "ion": 2}[actor.kind]
        return priority, -_carbon_count(term.reagent), term.reagent.key

    return tuple(_actor(term) for term in sorted(candidates, key=rank)[:max_actors])


def _continuity(
    source: tuple[MoleculeActorSpec, ...],
    target: tuple[MoleculeActorSpec, ...],
) -> tuple[ContinuityPair, ...]:
    source_ids = {actor.reagent_id for actor in source}
    target_ids = {actor.reagent_id for actor in target}
    pairs: list[ContinuityPair] = []

    for reagent_id in sorted(source_ids & target_ids):
        pairs.append(
            ContinuityPair(reagent_id, reagent_id, "scaffold_crossfade", "none")
        )

    source_citrate = next(
        (key for key in source_ids if key in _CITRATE_KEYS), None
    )
    target_citrate = next(
        (key for key in target_ids if key in _CITRATE_KEYS), None
    )
    if source_citrate and target_citrate and source_citrate != target_citrate:
        method: ContinuityMethod = (
            "association" if target_citrate == "calcium_citrate"
            else "scaffold_crossfade"
        )
        pairs.append(
            ContinuityPair(source_citrate, target_citrate, method, "carboxyl")
        )

    source_mes = next((key for key in source_ids if key in _MESCALINE_KEYS), None)
    target_mes = next((key for key in target_ids if key in _MESCALINE_KEYS), None)
    if source_mes and target_mes and source_mes != target_mes:
        method = "phase_move" if target_mes == "mescaline_oil" else "scaffold_crossfade"
        focus = "phase" if method == "phase_move" else "amine"
        pairs.append(ContinuityPair(source_mes, target_mes, method, focus))

    return tuple(pairs)


def compile_molecular_video(
    plan: StateVideoPlan,
    *,
    selection_overrides: Mapping[str, Sequence[str]] | None = None,
) -> MolecularVideoSpec:
    """Compile molecular choices directly from every segment in ``plan``."""

    overrides = dict(selection_overrides or {})
    unknown_states = set(overrides) - set(plan.state_ids)
    if unknown_states:
        raise KeyError(f"Selection overrides target untraversed states: {sorted(unknown_states)}")

    state_specs: list[StateMoleculeSpec] = []
    state_by_id: dict[str, StateMoleculeSpec] = {}
    for segment in plan.segments:
        if segment.kind != "state":
            continue
        assert segment.state is not None
        spec = StateMoleculeSpec(
            segment_index=segment.index,
            state_id=segment.state.key,
            actors=select_principal_species(
                segment.state.composition,
                override=overrides.get(segment.state.key),
            ),
        )
        state_specs.append(spec)
        state_by_id[spec.state_id] = spec

    transition_specs: list[TransitionMoleculeSpec] = []
    for segment in plan.segments:
        if segment.kind != "transition":
            continue
        assert segment.transition is not None
        assert segment.source is not None and segment.target is not None
        source = state_by_id[segment.source.key]
        target = state_by_id[segment.target.key]
        transition_specs.append(
            TransitionMoleculeSpec(
                segment_index=segment.index,
                transition_id=segment.transition.key,
                source_state_id=segment.source.key,
                target_state_id=segment.target.key,
                reactants=select_principal_species(segment.transition.reactants),
                products=select_principal_species(segment.transition.products),
                continuity=_continuity(source.actors, target.actors),
            )
        )

    expected = tuple(segment.index for segment in plan.segments)
    actual = tuple(
        sorted(
            [item.segment_index for item in state_specs]
            + [item.segment_index for item in transition_specs]
        )
    )
    if actual != expected:
        raise ValueError("Molecular specification does not cover every video segment")

    return MolecularVideoSpec(plan, tuple(state_specs), tuple(transition_specs))


def segment_for_spec(
    plan: StateVideoPlan, spec: StateMoleculeSpec | TransitionMoleculeSpec
) -> StateVideoSegment:
    """Return and validate the roadmap segment referenced by a molecular spec."""

    segment = plan.segments[spec.segment_index]
    if isinstance(spec, StateMoleculeSpec):
        if segment.kind != "state" or segment.key != spec.state_id:
            raise ValueError("State molecular specification is detached from its segment")
    elif segment.kind != "transition" or segment.key != spec.transition_id:
        raise ValueError("Transition molecular specification is detached from its segment")
    return segment


__all__ = [
    "ActorKind",
    "ContinuityMethod",
    "ContinuityPair",
    "MolecularVideoSpec",
    "MoleculeActorSpec",
    "StateMoleculeSpec",
    "TransitionMoleculeSpec",
    "compile_molecular_video",
    "segment_for_spec",
    "select_principal_species",
]
