"""Headless tests for chemical state diagrams and pathway compilation.

Nothing here imports Manim; the diagram and pathway layers are
pure chemistry and graph logic.
"""

from __future__ import annotations

import pytest

from chemanimate.demos.mescaline import (
    MESCALINE_CITRATE_TRANSITION_PATH,
    mescaline_citrate_pathway,
    mescaline_citrate_state_diagram,
)
from chemanimate.models import Term, reagent
from chemanimate.process import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
    compile_state_pathway,
)


@pytest.fixture(scope="module")
def diagram():
    return mescaline_citrate_state_diagram()


class TestChemicalStateDiagram:
    def test_validates_cleanly(self, diagram):
        assert diagram.validate() == []

    def test_state_and_transition_lookup(self, diagram):
        assert diagram.state("acidic").ph == 3.9
        assert diagram.transition("oil_out").target == "oil"
        with pytest.raises(KeyError):
            diagram.state("nope")
        with pytest.raises(KeyError):
            diagram.transition("nope")

    def test_reachability(self, diagram):
        # reachable() reports discovered states only, never the source itself.
        reached = diagram.reachable("acidic")
        assert set(reached) == set(diagram.keys) - {"acidic"}

    def test_shortest_path(self, diagram):
        path = diagram.shortest_path("acidic", "oil")
        assert path[0] == "acidic"
        assert path[-1] == "oil"
        assert len(path) == 6

    def test_cycle_detected_as_single_scc(self, diagram):
        # acid_reset closes the loop, so the whole graph is one component.
        components = diagram.strongly_connected_components
        assert any(set(c) == set(diagram.keys) for c in components)

    def test_equilibrium_pairs(self, diagram):
        pairs = {frozenset(pair) for pair in diagram.equilibrium_pairs}
        assert frozenset(("acidic", "buffer_a2")) in pairs
        # oil <-> freebase_aq via reciprocal one-way edges.
        assert frozenset(("freebase_aq", "oil")) in pairs

    def test_self_loop_absorbed_into_enclosing_cycle(self, diagram):
        # buffer_a2's lime-reservoir self-loop sits inside the big cycle, so
        # it is not reported as a separate singleton.
        assert all("buffer_a2" in cycle for cycle in diagram.cycles)
        assert ("buffer_a2",) not in diagram.cycles

    def test_transitions_between(self, diagram):
        found = diagram.transitions_between("buffer_a3", "buffer_removed")
        assert [t.key for t in found] == ["precipitate"]
        assert diagram.transitions_between("acidic", "oil") == ()

    def test_validate_reports_unbalanced_transition(self):
        water = reagent("water", "O", tex="H2O", phase="l")
        hydrogen = reagent("hydrogen", "[H][H]", tex="H2", phase="g")
        left = ChemicalState("left", "Water", (Term(water),))
        right = ChemicalState("right", "Hydrogen", (Term(hydrogen),))
        transition = StateTransition(
            "unbalanced",
            "left",
            "right",
            (Term(water),),
            (Term(hydrogen),),
        )
        model = ChemicalStateDiagram("Invalid", (left, right), (transition,))

        assert model.validate() == ["unbalanced: atom imbalance (O-1)"]


class TestCompileStatePathway:
    def test_explicit_transition_path(self, diagram):
        pathway = mescaline_citrate_pathway()
        assert pathway.transition_ids == MESCALINE_CITRATE_TRANSITION_PATH
        assert pathway.state_ids[0] == "acidic"
        assert pathway.state_ids[-1] == "oil"

    def test_segments_alternate_and_cover_path(self, diagram):
        pathway = compile_state_pathway(diagram, source="acidic", target="oil")
        kinds = [segment.kind for segment in pathway.segments]
        assert kinds[::2] == ["state"] * len(pathway.states)
        assert kinds[1::2] == ["transition"] * len(pathway.transitions)
        assert len(pathway.segments) == 2 * len(pathway.transitions) + 1

    def test_reversible_edge_traversed_backwards(self, diagram):
        pathway = compile_state_pathway(
            diagram, transition_ids=("citrate_a2",), source="buffer_a2"
        )
        assert pathway.reversed_transitions == (True,)
        assert pathway.segments[1].is_reversed
        assert pathway.state_ids == ("buffer_a2", "acidic")

    def test_irreversible_edge_rejected_backwards(self, diagram):
        with pytest.raises(ValueError, match="discontinuous"):
            compile_state_pathway(
                diagram, transition_ids=("precipitate",), source="buffer_removed"
            )

    def test_target_mismatch_rejected(self, diagram):
        with pytest.raises(ValueError, match="not requested target"):
            compile_state_pathway(
                diagram,
                transition_ids=("citrate_a2",),
                source="acidic",
                target="oil",
            )

    def test_requires_path_specification(self, diagram):
        with pytest.raises(ValueError):
            compile_state_pathway(diagram, source="acidic")
        with pytest.raises(ValueError):
            compile_state_pathway(diagram)

    def test_single_state_pathway(self, diagram):
        pathway = compile_state_pathway(diagram, transition_ids=(), source="oil")
        assert pathway.transitions == ()
        assert [segment.key for segment in pathway.segments] == ["oil"]

    def test_parallel_transitions_use_stable_declared_order(self):
        water = reagent("water", "O", tex="H2O", phase="l")
        left = ChemicalState("left", "Left", (Term(water),))
        right = ChemicalState("right", "Right", (Term(water),))
        first = StateTransition(
            "first", "left", "right", (Term(water),), (Term(water),)
        )
        second = StateTransition(
            "second", "left", "right", (Term(water),), (Term(water),)
        )
        model = ChemicalStateDiagram("Parallel", (left, right), (first, second))

        automatic = compile_state_pathway(model, source="left", target="right")
        explicit = compile_state_pathway(
            model, transition_ids=("second",), source="left", target="right"
        )

        assert automatic.transition_ids == ("first",)
        assert explicit.transition_ids == ("second",)
