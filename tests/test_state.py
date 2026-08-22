"""Headless tests for reaction networks and pathway compilation.

Nothing here imports Manim; the network and pathway layers are
pure chemistry and graph logic.
"""

from __future__ import annotations

import pytest

from chemanimate.demos.mescaline import (
    MESCALINE_CITRATE_TRANSITION_PATH,
    mescaline_citrate_pathway,
    mescaline_citrate_network,
)
from chemanimate.models import Term, reagent
from chemanimate.process import (
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    compile_chemical_pathway,
)


@pytest.fixture(scope="module")
def network():
    return mescaline_citrate_network()


class TestReactionNetwork:
    def test_validates_cleanly(self, network):
        assert network.validate() == []

    def test_state_and_transition_lookup(self, network):
        assert network.state("acidic").ph == 3.9
        assert network.transition("oil_out").target == "oil"
        with pytest.raises(KeyError):
            network.state("nope")
        with pytest.raises(KeyError):
            network.transition("nope")

    def test_reachability(self, network):
        # reachable() reports discovered states only, never the source itself.
        reached = network.reachable("acidic")
        assert set(reached) == set(network.keys) - {"acidic"}

    def test_shortest_path(self, network):
        path = network.shortest_path("acidic", "oil")
        assert path[0] == "acidic"
        assert path[-1] == "oil"
        assert len(path) == 6

    def test_cycle_detected_as_single_scc(self, network):
        # acid_reset closes the loop, so the whole graph is one component.
        components = network.strongly_connected_components
        assert any(set(c) == set(network.keys) for c in components)

    def test_equilibrium_pairs(self, network):
        pairs = {frozenset(pair) for pair in network.equilibrium_pairs}
        assert frozenset(("acidic", "buffer_a2")) in pairs
        # oil <-> freebase_aq via reciprocal one-way edges.
        assert frozenset(("freebase_aq", "oil")) in pairs

    def test_self_loop_absorbed_into_enclosing_cycle(self, network):
        # buffer_a2's lime-reservoir self-loop sits inside the big cycle, so
        # it is not reported as a separate singleton.
        assert all("buffer_a2" in cycle for cycle in network.cycles)
        assert ("buffer_a2",) not in network.cycles

    def test_transitions_between(self, network):
        found = network.transitions_between("buffer_a3", "buffer_removed")
        assert [t.key for t in found] == ["precipitate"]
        assert network.transitions_between("acidic", "oil") == ()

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
        model = ReactionNetwork("Invalid", (left, right), (transition,))

        assert model.validate() == ["unbalanced: atom imbalance (O-1)"]


class TestCompileChemicalPathway:
    def test_explicit_transition_path(self, network):
        pathway = mescaline_citrate_pathway()
        assert pathway.transition_ids == MESCALINE_CITRATE_TRANSITION_PATH
        assert pathway.state_ids[0] == "acidic"
        assert pathway.state_ids[-1] == "oil"

    def test_states_are_the_primary_collection(self, network):
        pathway = compile_chemical_pathway(network, source="acidic", target="oil")
        assert len(pathway.transitions) == len(pathway.states) - 1
        assert [state.key for state in pathway.states] == list(pathway.state_ids)

    def test_reversible_edge_traversed_backwards(self, network):
        pathway = compile_chemical_pathway(
            network, transition_ids=("citrate_a2",), source="buffer_a2"
        )
        assert pathway.reversed_transitions == (True,)
        assert pathway.state_ids == ("buffer_a2", "acidic")

    def test_irreversible_edge_rejected_backwards(self, network):
        with pytest.raises(ValueError, match="discontinuous"):
            compile_chemical_pathway(
                network, transition_ids=("precipitate",), source="buffer_removed"
            )

    def test_target_mismatch_rejected(self, network):
        with pytest.raises(ValueError, match="not requested target"):
            compile_chemical_pathway(
                network,
                transition_ids=("citrate_a2",),
                source="acidic",
                target="oil",
            )

    def test_requires_path_specification(self, network):
        with pytest.raises(ValueError):
            compile_chemical_pathway(network, source="acidic")
        with pytest.raises(ValueError):
            compile_chemical_pathway(network)

    def test_single_state_pathway(self, network):
        pathway = compile_chemical_pathway(network, transition_ids=(), source="oil")
        assert pathway.transitions == ()
        assert [state.key for state in pathway.states] == ["oil"]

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
        model = ReactionNetwork("Parallel", (left, right), (first, second))

        automatic = compile_chemical_pathway(model, source="left", target="right")
        explicit = compile_chemical_pathway(
            model, transition_ids=("second",), source="left", target="right"
        )

        assert automatic.transition_ids == ("first",)
        assert explicit.transition_ids == ("second",)
