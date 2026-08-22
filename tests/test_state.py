"""Headless tests for reaction networks and pathway compilation.

Nothing here imports Manim; the network and pathway layers are
pure chemistry and graph logic. Demo chemistry is covered separately
as an integration check, not as the algorithm fixture.
"""

from __future__ import annotations

import pytest

from chemanimate.models import (
    ChemicalState,
    PathwayBeat,
    ReactionNetwork,
    StateTransition,
    Step,
    Term,
    compile_chemical_pathway,
    compile_pathway_beats,
)


def _water():
    return Term("water", "O", tex="H2O", phase="l")


def _hop(key: str, source: str, target: str, *, reversible: bool = False):
    water = _water()
    return StateTransition(
        key, source, target, Step(key, (water,), (water,), reversible=reversible)
    )


def _state(key: str, **kwargs):
    return ChemicalState(key, key.replace("_", " "), (_water(),), **kwargs)


@pytest.fixture(scope="module")
def network():
    """Synthetic graph: reversible hop, self-loop, reciprocal pair, cycle closer."""
    return ReactionNetwork(
        "Fixture",
        (
            _state("a", ph=1.0, phase="aq"),
            _state("b", phase="aq"),
            _state("c", phase="l"),
            _state("d", phase="l + aq"),
        ),
        (
            _hop("ab", "a", "b", reversible=True),
            _hop("loop", "b", "b", reversible=True),
            _hop("bc", "b", "c"),
            _hop("cd", "c", "d"),
            _hop("dc", "d", "c"),
            _hop("da", "d", "a"),
        ),
    )


class TestReactionNetwork:
    def test_validates_cleanly(self, network):
        assert network.validate() == []

    def test_state_and_transition_lookup(self, network):
        assert network.state("a").ph == 1.0
        assert network.transition("cd").target == "d"
        with pytest.raises(KeyError):
            network.state("nope")
        with pytest.raises(KeyError):
            network.transition("nope")

    def test_transition_equation_tex_is_headless(self, network):
        hop = network.transition("ab")
        assert hop.equation_arrow == "<=>"
        assert hop.equation_tex() == r"\ce{H2O <=> H2O}"
        assert network.state("a").terms_tex() == "H2O (l)"

    def test_reachability(self, network):
        # reachable() reports discovered states only, never the source itself.
        reached = network.reachable("a")
        assert set(reached) == set(network.keys) - {"a"}

    def test_shortest_path(self, network):
        path = network.shortest_path("a", "d")
        assert path == ("a", "b", "c", "d")

    def test_cycle_detected_as_single_scc(self, network):
        components = network.strongly_connected_components
        assert any(set(c) == set(network.keys) for c in components)

    def test_equilibrium_pairs(self, network):
        pairs = {frozenset(pair) for pair in network.equilibrium_pairs}
        assert frozenset(("a", "b")) in pairs
        assert frozenset(("c", "d")) in pairs

    def test_self_loop_absorbed_into_enclosing_cycle(self, network):
        assert all("b" in cycle for cycle in network.cycles)
        assert ("b",) not in network.cycles

    def test_transitions_between(self, network):
        found = network.transitions_between("c", "d")
        assert [t.key for t in found] == ["cd"]
        assert network.transitions_between("a", "d") == ()

    def test_validate_reports_unbalanced_transition(self):
        water = _water()
        hydrogen = Term("hydrogen", "[H][H]", tex="H2", phase="g")
        left = ChemicalState("left", "Water", (water,))
        right = ChemicalState("right", "Hydrogen", (hydrogen,))
        transition = StateTransition(
            "unbalanced",
            "left",
            "right",
            Step("unbalanced", (water,), (hydrogen,)),
        )
        model = ReactionNetwork("Invalid", (left, right), (transition,))

        assert model.validate() == ["unbalanced: atom imbalance (O-1)"]

    def test_transition_reports_atom_and_charge_balance(self):
        ammonium = Term("ammonium", "[NH4+]", tex="NH4+")
        hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
        ammonia = Term("ammonia", "N", tex="NH3")
        water = _water()

        balanced = StateTransition(
            "deprotonate",
            "ammonium",
            "ammonia",
            Step("deprotonate", (ammonium, hydroxide), (ammonia, water)),
        )
        unbalanced = StateTransition(
            "missing_water",
            "ammonium",
            "ammonia",
            Step("missing_water", (ammonium, hydroxide), (ammonia,)),
        )

        assert balanced.atom_balance() == {}
        assert balanced.charge_balance() == 0
        assert balanced.warnings() == []
        assert unbalanced.atom_balance() == {"H": -2.0, "O": -1.0}
        assert unbalanced.charge_balance() == 0
        assert "atom imbalance" in unbalanced.warnings()[0]


class TestCompileChemicalPathway:
    def test_explicit_transition_path(self, network):
        pathway = compile_chemical_pathway(
            network, transition_ids=("ab", "bc", "cd"), source="a", target="d"
        )
        assert pathway.transition_ids == ("ab", "bc", "cd")
        assert pathway.state_ids == ("a", "b", "c", "d")

    def test_states_are_the_primary_collection(self, network):
        pathway = compile_chemical_pathway(network, source="a", target="d")
        assert len(pathway.transitions) == len(pathway.states) - 1
        assert [state.key for state in pathway.states] == list(pathway.state_ids)

    def test_reversible_edge_traversed_backwards(self, network):
        pathway = compile_chemical_pathway(
            network, transition_ids=("ab",), source="b"
        )
        assert pathway.reversed_transitions == (True,)
        assert pathway.state_ids == ("b", "a")

    def test_irreversible_edge_rejected_backwards(self, network):
        with pytest.raises(ValueError, match="discontinuous"):
            compile_chemical_pathway(
                network, transition_ids=("bc",), source="c"
            )

    def test_target_mismatch_rejected(self, network):
        with pytest.raises(ValueError, match="not requested target"):
            compile_chemical_pathway(
                network,
                transition_ids=("ab",),
                source="a",
                target="d",
            )

    def test_requires_path_specification(self, network):
        with pytest.raises(ValueError):
            compile_chemical_pathway(network, source="a")
        with pytest.raises(ValueError):
            compile_chemical_pathway(network)

    def test_single_state_pathway(self, network):
        pathway = compile_chemical_pathway(network, transition_ids=(), source="d")
        assert pathway.transitions == ()
        assert [state.key for state in pathway.states] == ["d"]

    def test_parallel_transitions_use_stable_declared_order(self):
        water = _water()
        left = ChemicalState("left", "Left", (water,))
        right = ChemicalState("right", "Right", (water,))
        first = StateTransition("first", "left", "right", Step("first", (water,), (water,)))
        second = StateTransition(
            "second", "left", "right", Step("second", (water,), (water,))
        )
        model = ReactionNetwork("Parallel", (left, right), (first, second))

        automatic = compile_chemical_pathway(model, source="left", target="right")
        explicit = compile_chemical_pathway(
            model, transition_ids=("second",), source="left", target="right"
        )

        assert automatic.transition_ids == ("first",)
        assert explicit.transition_ids == ("second",)

    def test_compile_pathway_beats_follow_the_pathway(self, network):
        pathway = compile_chemical_pathway(
            network, transition_ids=("ab", "bc"), source="a", target="c"
        )
        beats = compile_pathway_beats(pathway)
        assert len(beats) == 2
        first = beats[0]
        assert isinstance(first, PathwayBeat)
        assert first.index == 0
        assert first.source.key == "a"
        assert first.target.key == "b"
        assert first.transition.key == "ab"
        assert first.step.key == "ab"
        assert not first.reversed
        assert beats[1].index == 1
        assert beats[1].source.key == "b"
        assert beats[1].target.key == "c"

    def test_reversed_beats_keep_the_edge_flag(self, network):
        pathway = compile_chemical_pathway(
            network, transition_ids=("ab",), source="b"
        )
        beat = compile_pathway_beats(pathway)[0]
        assert beat.reversed
        assert beat.source.key == "b"
        assert beat.target.key == "a"


class TestDemoNetwork:
    def test_mescaline_citrate_balances_and_compiles(self):
        from chemanimate.demos.cielo_chemistry import (
            MESCALINE_CITRATE_TRANSITION_PATH,
            mescaline_citrate_network,
            mescaline_citrate_pathway,
        )

        network = mescaline_citrate_network()
        assert network.validate() == []
        pathway = mescaline_citrate_pathway()
        assert pathway.transition_ids == MESCALINE_CITRATE_TRANSITION_PATH
        assert pathway.state_ids[0] == "acidic"
        assert pathway.state_ids[-1] == "oil"

    def test_storyboard_steps_balance_and_map_the_salt(self):
        from chemanimate.demos.cielo_chemistry import (
            CRYSTAL_STEP,
            DEPROTONATE_STEP,
            DIHYDROGEN_CITRATE,
            LIME_STEP,
            MESCALINIUM,
            OIL_OUT_STEP,
            SALT_STEP,
        )

        for step in (LIME_STEP, DEPROTONATE_STEP, OIL_OUT_STEP, SALT_STEP, CRYSTAL_STEP):
            assert step.warnings() == [], step.warnings()
        assert SALT_STEP.atom_changes
        assert SALT_STEP.smarts
        assert [term.key for term in SALT_STEP.reactants] == ["mescaline", "citric_acid"]
        assert [term.key for term in SALT_STEP.products] == ["mescalinium", "dihydrogen_citrate"]
        assert SALT_STEP.product.canonical_smiles == MESCALINIUM.canonical_smiles
        assert SALT_STEP.products[1].canonical_smiles == DIHYDROGEN_CITRATE.canonical_smiles
        assert CRYSTAL_STEP.kind == "association"

    def test_cielo_from_water_balances_and_compiles(self):
        from chemanimate.demos.cielo_chemistry import (
            CIELO_FROM_WATER_TRANSITION_PATH,
            cielo_from_water_network,
            cielo_from_water_pathway,
        )

        network = cielo_from_water_network()
        assert network.validate() == []
        assert [term.key for term in network.states[0].composition] == [
            "mescaline_salt",
            "lime",
            "water",
        ]
        pathway = cielo_from_water_pathway()
        assert pathway.transition_ids == CIELO_FROM_WATER_TRANSITION_PATH
        assert pathway.state_ids[0] == "wet"
        assert pathway.state_ids[-1] == "crystal"

    def test_mescaline_fumarate_balances_and_compiles(self):
        from chemanimate.demos.cielo_fumarate_chemistry import (
            MESCALINE_FUMARATE_TRANSITION_PATH,
            mescaline_fumarate_network,
            mescaline_fumarate_pathway,
        )

        network = mescaline_fumarate_network()
        assert network.validate() == []
        pathway = mescaline_fumarate_pathway()
        assert pathway.transition_ids == MESCALINE_FUMARATE_TRANSITION_PATH
        assert pathway.state_ids[0] == "acidic"
        assert pathway.state_ids[-1] == "oil"

    def test_fumarate_storyboard_steps_balance_and_map_the_salt(self):
        from chemanimate.demos.cielo_chemistry import (
            DEPROTONATE_POWDER_STEP,
            DEPROTONATE_STEP,
            LIME_STEP,
            MESCALINIUM,
            OIL_OUT_STEP,
        )
        from chemanimate.demos.cielo_fumarate_chemistry import (
            CRYSTAL_STEP,
            FUMARATE,
            MESCALINE_FUMARATE,
            SALT_STEP,
        )

        for step in (
            LIME_STEP,
            DEPROTONATE_STEP,
            DEPROTONATE_POWDER_STEP,
            OIL_OUT_STEP,
            SALT_STEP,
            CRYSTAL_STEP,
        ):
            assert step.warnings() == [], step.warnings()
        assert DEPROTONATE_POWDER_STEP.substrate.key == "mescaline_salt"
        assert DEPROTONATE_POWDER_STEP.substrate.tex == "(MesH)X"
        assert SALT_STEP.atom_changes
        assert SALT_STEP.smarts
        assert [term.key for term in SALT_STEP.reactants] == ["mescaline", "fumaric_acid"]
        assert SALT_STEP.reactants[0].count == 2
        assert [term.key for term in SALT_STEP.products] == [
            "mescalinium",
            "fumarate",
        ]
        assert SALT_STEP.products[0].count == 2
        assert SALT_STEP.product.canonical_smiles == MESCALINIUM.canonical_smiles
        assert SALT_STEP.products[1].canonical_smiles == FUMARATE.canonical_smiles
        assert CRYSTAL_STEP.kind == "association"
        assert CRYSTAL_STEP.reactants[0].count == 2
        assert MESCALINE_FUMARATE.hydrate == 0
        assert MESCALINE_FUMARATE.tex == "(MesH)2Fum"

    def test_cielo_fumarate_from_water_balances_and_compiles(self):
        from chemanimate.demos.cielo_fumarate_chemistry import (
            CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH,
            cielo_fumarate_from_water_network,
            cielo_fumarate_from_water_pathway,
        )

        network = cielo_fumarate_from_water_network()
        assert network.validate() == []
        assert [term.key for term in network.states[0].composition] == [
            "mescaline_salt",
            "lime",
            "water",
        ]
        assert network.states[-1].composition[0].tex == "(MesH)2Fum"
        pathway = cielo_fumarate_from_water_pathway()
        assert pathway.transition_ids == CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH
        assert pathway.state_ids[0] == "wet"
        assert pathway.state_ids[-1] == "crystal"


def test_circular_layout_covers_declared_order():
    import numpy as np

    from chemanimate.drawing.layout import circular_layout

    keys = ("a", "b", "c")
    positions = circular_layout(keys)
    assert tuple(positions) == keys
    assert all(point.shape == (3,) for point in positions.values())
    assert np.allclose(circular_layout(keys)["a"], positions["a"])


def test_process_layout_snakes_a_linear_basing_path():
    import numpy as np

    from chemanimate.demos.cielo_chemistry import mescaline_citrate_network
    from chemanimate.drawing.layout import process_layout

    network = mescaline_citrate_network()
    edges = tuple((hop.source, hop.target) for hop in network.transitions)
    positions = process_layout(network.keys, edges)
    acidic, a2, a3 = (positions[key] for key in ("acidic", "buffer_a2", "buffer_a3"))
    removed, freebase, oil = (
        positions[key] for key in ("buffer_removed", "freebase_aq", "oil")
    )
    assert acidic[0] < a2[0] < a3[0]
    assert np.allclose(acidic[1], a2[1])
    assert np.allclose(a3[0], removed[0])
    assert oil[0] < freebase[0] < removed[0]
    assert oil[1] < acidic[1]


def test_process_layout_stacks_parallel_states_in_a_column():
    import numpy as np

    from chemanimate.drawing.layout import process_layout

    keys = ("start", "left", "right", "end")
    edges = (("start", "left"), ("start", "right"), ("left", "end"), ("right", "end"))
    positions = process_layout(keys, edges)
    assert positions["start"][0] < positions["left"][0] < positions["end"][0]
    assert np.allclose(positions["left"][0], positions["right"][0])
    assert positions["left"][1] != positions["right"][1]


def test_network_layout_requires_every_state():
    import numpy as np

    from chemanimate.drawing import ReactionNetworkMobject

    with pytest.raises(KeyError, match="missing state"):
        ReactionNetworkMobject._positions(
            ("left", "right"),
            radius=(1.0, 1.0),
            layout={"left": np.zeros(3)},
        )


def test_select_transitions_keeps_recycle_hops_off_the_walk():
    from chemanimate.demos.cielo_chemistry import (
        MESCALINE_CITRATE_TRANSITION_PATH,
        mescaline_citrate_network,
    )
    from chemanimate.drawing.network import select_transitions

    network = mescaline_citrate_network()
    drawn = select_transitions(network, MESCALINE_CITRATE_TRANSITION_PATH)
    assert tuple(hop.key for hop in drawn) == MESCALINE_CITRATE_TRANSITION_PATH
    assert "acid_reset" not in {hop.key for hop in drawn}
    assert "redissolve" not in {hop.key for hop in drawn}
    with pytest.raises(KeyError, match="unknown transition"):
        select_transitions(network, ("missing",))
