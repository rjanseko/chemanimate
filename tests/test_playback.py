"""PathwayPlayer compiles beats and plays synchronized tracks."""

from __future__ import annotations

import pytest
from manim import FadeIn, Indicate, ReplacementTransform, ShowPassingFlash

from chemanimate.drawing import ChemicalEquation, Molecule, PathwayPlayer
from chemanimate.drawing.playback import (
    compile_pathway_beats,
    product_track,
    reactant_track,
)
from chemanimate.models import (
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    Step,
    Term,
    compile_chemical_pathway,
    transform,
)


def _tiny_network() -> ReactionNetwork:
    ammonia = Term("ammonia", "N", tex="NH3")
    protonate = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    steam = Term("steam", "O", tex="H2O", phase="g")
    water = Term("water", "O", tex="H2O", phase="l")
    boil = Step("boil", (water.as_role("substrate"),), (steam,), kind="phase")
    return ReactionNetwork(
        "Tiny",
        (
            ChemicalState("gas", "Ammonia", (ammonia,), phase="g"),
            ChemicalState("ion", "Ammonium", (protonate.product,), phase="aq"),
            ChemicalState("liquid", "Water", (water,), phase="l"),
            ChemicalState("vapor", "Steam", (steam,), phase="g"),
        ),
        (
            StateTransition("protonate", "gas", "ion", protonate),
            StateTransition("condense", "vapor", "liquid", boil),
            StateTransition("boil", "liquid", "vapor", boil),
        ),
    )


class FakeScene:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple, dict]] = []

    def play(self, *anims, **kwargs) -> None:
        self.calls.append(("play", anims, kwargs))


def test_compile_pathway_beats_follow_the_pathway():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    beats = compile_pathway_beats(pathway)
    assert len(beats) == 1
    beat = beats[0]
    assert beat.source.key == "gas"
    assert beat.target.key == "ion"
    assert beat.transition.key == "protonate"
    assert beat.mapped
    assert beat.substrate.key == "ammonia"
    assert beat.product.key == "ammonium"
    assert not beat.reversed


def test_phase_hop_is_unmapped_and_uses_the_substrate_role():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("boil",), source="liquid", target="vapor"
    )
    player = PathwayPlayer(network, pathway)
    beat = player.beats[0]
    assert beat.step.kind == "phase"
    assert not beat.mapped
    assert beat.substrate.key == "water"
    assert beat.product.key == "steam"


def test_player_rejects_a_pathway_that_is_not_on_the_network():
    network = _tiny_network()
    other = Term("other", "O", tex="H2O")
    foreign = compile_chemical_pathway(
        ReactionNetwork(
            "Other",
            (ChemicalState("a", "A", (other,),), ChemicalState("b", "B", (other,),)),
            (StateTransition("ab", "a", "b", Step("ab", (other,), (other,))),),
        ),
        source="a",
        target="b",
    )
    with pytest.raises(KeyError):
        PathwayPlayer(network, foreign)


def test_reactant_and_product_tracks_share_the_step():
    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    equation = ChemicalEquation.from_step(step)
    molecule = Molecule(ammonia, target_span=1.5)
    product = Molecule(step.product, target_span=1.5)
    reactants = reactant_track(equation, molecule, step)
    products = product_track(equation, molecule, product)
    assert any(isinstance(anim, Indicate) for anim in reactants)
    assert any(isinstance(anim, ReplacementTransform) for anim in products)


def test_cielo_player_walks_the_canonical_hops():
    from chemanimate.demos.cielo_chemistry import (
        MESCALINE_CITRATE_TRANSITION_PATH,
        mescaline_citrate_network,
        mescaline_citrate_pathway,
    )

    pathway = mescaline_citrate_pathway()
    player = PathwayPlayer(mescaline_citrate_network(), pathway)
    assert (
        tuple(beat.transition.key for beat in player.beats)
        == MESCALINE_CITRATE_TRANSITION_PATH
    )
    assert [beat.mapped for beat in player.beats] == [True, True, False, True, False]
    assert player.beats[-1].step.kind == "phase"
    assert player.beats[0].substrate.key == "dihydrogen_citrate"
    assert player.beats[3].substrate.key == "mescalinium"


def test_player_play_runs_intro_hop_and_outro_on_a_fake_scene():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway)
    scene = FakeScene()
    player.play(scene, run_time=0.2, intro_time=0.1)

    assert len(scene.calls) == 5
    kinds = [[type(anim) for anim in call[1]] for call in scene.calls]
    assert FadeIn in kinds[0]
    assert ShowPassingFlash in kinds[2]
    assert ReplacementTransform in kinds[3]
    assert player.molecule is not None
    assert player.molecule.term is not None
    assert player.molecule.term.key == "ammonium"
