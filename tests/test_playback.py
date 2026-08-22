"""PathwayPlayer compiles beats and plays synchronized tracks."""

from __future__ import annotations

import pytest
from manim import FadeIn, Indicate, ReplacementTransform, Restore, ShowPassingFlash, Text

from chemanimate.drawing import ChemicalEquation, Molecule, PathwayOverlay, PathwayPlayer
from chemanimate.drawing.playback import (
    compile_pathway_beats,
    product_track,
    reactant_track,
)
from chemanimate.drawing.step import TransformMatchingAtoms, mapped_morph
from chemanimate.models import (
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    Step,
    Term,
    compile_chemical_pathway,
    compile_pathway_beats as model_compile_pathway_beats,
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
    assert compile_pathway_beats is model_compile_pathway_beats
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
    products = product_track(equation, molecule, product, step)
    assert any(isinstance(anim, Indicate) for anim in reactants)
    assert any(isinstance(anim, TransformMatchingAtoms) for anim in products)


def test_dissolution_fades_ionic_contacts_without_flashing():
    from manim import FadeOut, Indicate, Transform

    from chemanimate.demos.cielo_chemistry import LIME, LIME_STEP

    equation = ChemicalEquation.from_step(LIME_STEP)
    lime = Molecule(LIME, target_span=1.8)
    anims = reactant_track(equation, lime, LIME_STEP, mutate=False)
    fades = [anim for anim in anims if isinstance(anim, FadeOut)]
    assert len(fades) >= len(lime._ionic_pairs) == 2
    assert all(not anim.remover for anim in fades)
    assert not any(isinstance(anim, Indicate) for anim in anims)
    assert any(isinstance(anim, Transform) for anim in anims)


def test_mapped_morph_overlays_corresponding_atoms():
    import numpy as np
    from manim import RIGHT

    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    reactant = Molecule(ammonia, target_span=1.5)
    product = Molecule(step.product, target_span=1.5).shift(RIGHT * 3)
    anims = mapped_morph(reactant, product, step)
    gap = np.linalg.norm(reactant.atom(0).get_center() - product.atom(0).get_center())
    assert gap < 0.2
    assert isinstance(anims[0], TransformMatchingAtoms)
    assert reactant.bonds in reactant.submobjects
    assert reactant.atoms in reactant.submobjects
    assert getattr(reactant.atom(0), "_chemanimate_morph_key") == getattr(
        product.atom(0), "_chemanimate_morph_key"
    )


def test_unmapped_morph_keeps_identity_replacement():
    water = Term("water", "O", tex="H2O", phase="l")
    steam = Term("steam", "O", tex="H2O", phase="g")
    step = Step("boil", (water.as_role("substrate"),), (steam,), kind="phase")
    reactant = Molecule(water, target_span=1.2)
    product = Molecule(steam, target_span=1.2)
    anims = mapped_morph(reactant, product, step)
    assert len(anims) == 1
    assert isinstance(anims[0], ReplacementTransform)
    assert anims[0].mobject is reactant


def test_mapped_morph_pairs_mescaline_skeleton():
    from chemanimate.demos.cielo_chemistry import MESCALINE_STEP, MESCALINIUM
    from chemanimate.drawing.step import _MORPH_KEY

    reactant = Molecule(MESCALINIUM, target_span=2.0)
    product = Molecule(MESCALINE_STEP.product, target_span=2.0)
    mapped_morph(reactant, product, MESCALINE_STEP)
    mapped_reactant = {item.reactant_index for item in MESCALINE_STEP.mapping}
    mapped_product = {item.product_index for item in MESCALINE_STEP.mapping}
    assert mapped_reactant
    for item in MESCALINE_STEP.mapping:
        assert getattr(reactant.atom(item.reactant_index), _MORPH_KEY) == getattr(
            product.atom(item.product_index), _MORPH_KEY
        )
    leftover = [
        index
        for index in reactant.atom_indices
        if index not in mapped_reactant and reactant.has_atom(index)
    ]
    appearing = [
        index
        for index in product.atom_indices
        if index not in mapped_product and product.has_atom(index)
    ]
    assert leftover == []
    assert appearing == []


def test_mapped_morph_fades_unmapped_atoms():
    from chemanimate.models.chemistry import AtomMap
    from chemanimate.drawing.step import _MORPH_KEY

    ethanol = Term("ethanol", "CCO", tex="EtOH")
    ethane = Term("ethane", "CC", tex="C2H6")
    step = Step(
        "drop_oxygen",
        (ethanol,),
        (ethane,),
        mapping=(AtomMap(0, 0, "C"), AtomMap(1, 1, "C")),
    )
    reactant = Molecule(ethanol, target_span=2.0)
    product = Molecule(ethane, target_span=2.0)
    mapped_morph(reactant, product, step)
    assert getattr(reactant.atom(0), _MORPH_KEY) == getattr(product.atom(0), _MORPH_KEY)
    assert not hasattr(reactant.atom(2), _MORPH_KEY)


def test_align_mapped_undoes_a_flip():
    import numpy as np
    from chemanimate.models.chemistry import AtomMap

    from chemanimate.drawing.step import align_mapped

    reactant = Molecule("CCO", target_span=2.0)
    product = Molecule("CCO", target_span=2.0)
    product.flip()
    product.shift(np.array([2.5, 1.1, 0.0]))
    mapping = (
        AtomMap(0, 0, "C"),
        AtomMap(1, 1, "C"),
        AtomMap(2, 2, "O"),
    )
    before = np.linalg.norm(reactant.atom(2).get_center() - product.atom(2).get_center())
    align_mapped(product, reactant, mapping)
    after = max(
        np.linalg.norm(reactant.atom(index).get_center() - product.atom(index).get_center())
        for index in (0, 1, 2)
    )
    assert after < before
    assert after < 0.05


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


def test_player_graph_draws_only_the_walked_hops():
    from chemanimate.demos.cielo_chemistry import (
        MESCALINE_CITRATE_TRANSITION_PATH,
        mescaline_citrate_network,
        mescaline_citrate_pathway,
    )

    player = PathwayPlayer(mescaline_citrate_network(), mescaline_citrate_pathway())
    player.prepare()
    assert tuple(player.graph.edges) == MESCALINE_CITRATE_TRANSITION_PATH
    assert "acid_reset" not in player.graph.edges
    assert "redissolve" not in player.graph.edges
    assert "lime_reservoir" not in player.graph.edges
    oil_out = mescaline_citrate_network().transition("oil_out")
    assert player.graph._bend(oil_out) == 0.0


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
    assert TransformMatchingAtoms not in {kind for group in kinds for kind in group}
    assert Restore in kinds[3]
    assert player.molecule is not None
    assert player.molecule.term is not None
    assert player.molecule.term.key == "ammonia"
    assert player.stage is not None
    assert player.molecule in player.stage.get_family()
    assert player._slot_product is not None
    assert player._slot_product.term is not None
    assert player._slot_product.term.key == "ammonium"
    assert player._slot_product in player.stage.get_family()
    assert player.gallery is not None
    assert any(
        isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "ammonia"
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule)
    )
    assert any(
        isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "ammonium"
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule)
    )


class RecordingOverlay(PathwayOverlay):
    def __init__(self) -> None:
        self.presented: list[int] = []
        self.reactant_beats: list[int] = []
        self.product_beats: list[int] = []
        self.intro_called = False

    def intro(self, scene, player) -> list:
        self.intro_called = True
        return []

    def present(self, scene, player, beat) -> None:
        self.presented.append(beat.index)

    def reactants(self, player, beat) -> list:
        from manim import Dot, FadeIn

        self.reactant_beats.append(beat.index)
        return [FadeIn(Dot())]

    def products(self, player, beat) -> list:
        self.product_beats.append(beat.index)
        return []


def test_overlay_hooks_ride_the_player_clocks():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway)
    scene = FakeScene()
    overlay = RecordingOverlay()
    player.play(scene, overlay=overlay, run_time=0.2, intro_time=0.1)

    assert overlay.intro_called
    assert overlay.presented == [0]
    assert overlay.reactant_beats == [0]
    assert overlay.product_beats == [0]
    kinds = [[type(anim) for anim in call[1]] for call in scene.calls]
    assert FadeIn in kinds[2]


def test_show_graph_false_skips_network_flashes():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway)
    scene = FakeScene()
    player.play(scene, show_graph=False, run_time=0.2, intro_time=0.1, outro=True)

    kinds = [[type(anim) for anim in call[1]] for call in scene.calls]
    assert ShowPassingFlash not in {kind for group in kinds for kind in group}
    assert player._graph is None
    assert TransformMatchingAtoms not in {kind for group in kinds for kind in group}
    assert Restore in kinds[-1]
    assert player._slot_product is not None
    assert player._slot_product.term.key == "ammonium"
    assert player.molecule in player.stage.get_family()
    assert player.molecule.term.key == "ammonia"


def test_cielo_from_water_player_walks_editorial_hops():
    from chemanimate.demos.cielo_chemistry import (
        CIELO_FROM_WATER_TRANSITION_PATH,
        cielo_from_water_network,
        cielo_from_water_pathway,
    )

    player = PathwayPlayer(cielo_from_water_network(), cielo_from_water_pathway())
    assert (
        tuple(beat.transition.key for beat in player.beats)
        == CIELO_FROM_WATER_TRANSITION_PATH
    )
    assert [beat.mapped for beat in player.beats] == [False, True, False, True, False]
    assert player.beats[1].substrate.key == "mescaline_salt"
    assert player.beats[1].substrate.tex == "(MesH)X"
    assert player.beats[3].substrate.key == "mescaline"


def test_cielo_fumarate_from_water_player_walks_editorial_hops():
    from chemanimate.demos.cielo_fumarate_chemistry import (
        CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH,
        cielo_fumarate_from_water_network,
        cielo_fumarate_from_water_pathway,
    )

    player = PathwayPlayer(
        cielo_fumarate_from_water_network(), cielo_fumarate_from_water_pathway()
    )
    assert (
        tuple(beat.transition.key for beat in player.beats)
        == CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH
    )
    assert [beat.mapped for beat in player.beats] == [False, True, False, True, False]
    assert player.beats[1].substrate.key == "mescaline_salt"
    assert player.beats[3].step.key == "fumarate_salt"
    assert player.beats[3].product.key == "mescalinium"
    assert player.beats[4].step.kind == "association"


def test_phase_hop_play_fades_products_without_morphing():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("boil",), source="liquid", target="vapor"
    )
    player = PathwayPlayer(network, pathway)
    scene = FakeScene()
    player.play(scene, show_graph=False, run_time=0.2, intro_time=0.1, outro=True)

    kinds = [[type(anim) for anim in call[1]] for call in scene.calls]
    assert TransformMatchingAtoms not in {kind for group in kinds for kind in group}
    assert ReplacementTransform not in {kind for group in kinds for kind in group}
    assert player.molecule.term.key == "water"
    assert player._slot_product is None
    assert player.molecule in player.gallery.get_family()
    assert any(
        isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "steam"
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule)
    )


def test_gallery_draws_every_equation_term():
    from chemanimate.demos.cielo_chemistry import DEPROTONATE_STEP, LIME_STEP

    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway, gallery_span=1.2)
    player._stage_step(LIME_STEP)
    drawn = [
        mob.term.key
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule) and mob.term is not None
    ]
    assert drawn == ["lime", "calcium", "hydroxide"]
    assert player.molecule.term.key == "lime"
    assert player._slot_product is None
    assert player._product_items
    lime = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "lime"
    )
    hydroxide = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "hydroxide"
    )
    assert "O" in {atom.symbol for atom in lime._atom_records}
    assert "H" in {atom.symbol for atom in hydroxide._atom_records}

    player._stage_step(DEPROTONATE_STEP)
    drawn = [
        mob.term.key
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule) and mob.term is not None
    ]
    assert drawn == ["mescalinium", "mescaline", "hydroxide", "mescaline", "water"]
    assert player._slot_product is not None
    assert player._slot_product.term.key == "mescaline"
    water = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule) and mob.term is not None and mob.term.key == "water"
    )
    assert [atom.symbol for atom in water._atom_records].count("H") == 2


def test_gallery_salt_hop_restores_an_ionic_contact():
    from chemanimate.demos.cielo_chemistry import LIME_STEP
    from chemanimate.demos.cielo_fumarate_chemistry import CRYSTAL_STEP, SALT_STEP

    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway, gallery_span=1.2)
    player._stage_step(LIME_STEP)
    assert player._ionic_items == []

    player._stage_step(SALT_STEP)
    assert len(player._ionic_items) == 1
    line = player._ionic_items[0]
    assert line in player.stage.get_family()
    assert line.get_fill_opacity() == 0
    cation = next(
        mob
        for mob in player._product_molecules
        if mob.term is not None and mob.term.key == "mescalinium"
    )
    nitrogen = next(atom for atom in cation._atom_records if atom.symbol == "N")
    nx = cation.atom(nitrogen.index).get_center()[0]
    assert nx > 0.5 * (cation.get_left()[0] + cation.get_right()[0])

    player._stage_step(CRYSTAL_STEP)
    assert player._ionic_items == []
    salt = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule)
        and mob.term is not None
        and mob.term.key == "mescaline_fumarate"
    )
    assert len(salt._ionic_pairs) == 2


def test_wide_gallery_stacks_instead_of_shrinking_species():
    from chemanimate.demos.cielo_chemistry import CRYSTAL_STEP

    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway, gallery_span=2.8)
    player._stage_step(CRYSTAL_STEP)
    mescalinium = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Molecule)
        and mob.term is not None
        and mob.term.key == "mescalinium"
    )
    arrow = next(
        mob
        for mob in player.gallery.get_family()
        if isinstance(mob, Text) and getattr(mob, "text", None) == "→"
    )
    assert mescalinium.width > 1.6
    assert arrow.get_center()[1] < mescalinium.get_center()[1] - 0.2


def test_cielo_scene_plays_molecules_and_equations():
    import inspect

    from chemanimate.demos import cielo

    source = inspect.getsource(cielo)
    assert "PathwayPlayer" in source
    assert "cielo_from_water_pathway" in source
    assert "show_graph=False" in source
    assert "step_animations" not in source
    assert "ChemicalEquation" not in source
    assert "MESCALINE_STEP" not in source
    assert "mescaline_citrate_pathway" not in source
    assert "_CieloPathOverlay" not in source
    assert "WaterGlyph" not in source
    assert "RoundedRectangle" not in source
    assert "_act_network" not in source


def test_cielo_fumarate_scene_plays_molecules_and_equations():
    import inspect

    from chemanimate.demos import cielo_fumarate

    source = inspect.getsource(cielo_fumarate)
    assert "PathwayPlayer" in source
    assert "cielo_fumarate_from_water_pathway" in source
    assert "show_graph=False" in source
    assert "citrate" not in source
    assert "step_animations" not in source
    assert "ChemicalEquation" not in source
    assert "MescalineFumarateCrystallize" in source
    assert "CieloFumarateRdkit" in source
    assert 'depict="rdkit"' in source
    assert "HemifumarateDock" in source


def test_cielo_player_keeps_one_stage_root_on_a_real_scene():
    """Indicate/morph must not dissolve the gallery into scene-level leftovers."""
    from manim import Group, Scene, tempconfig

    from chemanimate.demos.cielo_chemistry import (
        cielo_from_water_network,
        cielo_from_water_pathway,
    )

    records = []

    class Probe(Scene):
        def construct(self) -> None:
            player = PathwayPlayer(
                cielo_from_water_network(),
                cielo_from_water_pathway(),
                include_phase=True,
                gallery_span=2.2,
            )
            orig = Scene.play.__get__(self, Scene)

            def play(*anims, **kwargs):
                orig(*anims, **kwargs)
                records.append(
                    {
                        "n": len(self.mobjects),
                        "stage": player.stage in self.mobjects,
                        "root_mols": sum(
                            isinstance(mob, Molecule) for mob in self.mobjects
                        ),
                        "groups": sum(
                            type(mob) is Group for mob in self.mobjects
                        ),
                    }
                )

            self.play = play
            player.play(self, show_graph=False, hold_time=0)

    with tempconfig(
        {
            "dry_run": True,
            "write_to_movie": False,
            "disable_caching": True,
            "verbosity": "ERROR",
            "pixel_height": 180,
            "pixel_width": 320,
            "frame_rate": 5,
        }
    ):
        Probe().render()

    assert records
    for row in records:
        assert row["n"] == 1, row
        assert row["stage"], row
        assert row["root_mols"] == 0, row
        assert row["groups"] == 0, row


def test_hemifumarate_dock_keeps_one_stage_root_on_a_real_scene():
    from manim import Group, Scene, tempconfig

    from chemanimate.demos.cielo_chemistry import MESCALINIUM
    from chemanimate.demos.cielo_fumarate_chemistry import FUMARATE
    from chemanimate.drawing.dock import HemifumarateDock
    from chemanimate.drawing.molecule import Molecule

    records = []

    class Probe(Scene):
        def construct(self) -> None:
            dock = HemifumarateDock.from_terms(MESCALINIUM, FUMARATE)
            orig = Scene.play.__get__(self, Scene)

            def play(*anims, **kwargs):
                orig(*anims, **kwargs)
                records.append(
                    {
                        "n": len(self.mobjects),
                        "stage": dock.stage in self.mobjects,
                        "root_mols": sum(
                            isinstance(mob, Molecule) for mob in self.mobjects
                        ),
                        "groups": sum(type(mob) is Group for mob in self.mobjects),
                    }
                )

            self.play = play
            dock.play(self, hold_time=0)

    with tempconfig(
        {
            "dry_run": True,
            "write_to_movie": False,
            "disable_caching": True,
            "verbosity": "ERROR",
            "pixel_height": 180,
            "pixel_width": 320,
            "frame_rate": 5,
        }
    ):
        Probe().render()

    assert records
    for row in records:
        assert row["n"] == 1, row
        assert row["stage"], row
        assert row["root_mols"] == 0, row
        assert row["groups"] == 0, row


def test_player_rejects_unknown_depict():
    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    with pytest.raises(ValueError, match="depict"):
        PathwayPlayer(network, pathway, depict="cairo")


def test_rdkit_player_fades_schemes_without_molecule_morph():
    from chemanimate.drawing import RdkitTransition

    network = _tiny_network()
    pathway = compile_chemical_pathway(
        network, transition_ids=("protonate",), source="gas", target="ion"
    )
    player = PathwayPlayer(network, pathway, depict="rdkit")
    scene = FakeScene()
    player.play(scene, show_graph=False, run_time=0.2, intro_time=0.1, outro=True)

    kinds = [[type(anim) for anim in call[1]] for call in scene.calls]
    assert TransformMatchingAtoms not in {kind for group in kinds for kind in group}
    assert player.molecule is None
    assert player._slot_product is None
    assert isinstance(player.gallery, RdkitTransition)
    assert player.stage is not None
    assert player.equation is not None
    assert player.gallery in player.stage.get_family()


def test_rdkit_transition_is_a_vmobject():
    from manim import VGroup, VMobject

    from chemanimate.drawing import RdkitMolecule, RdkitTransition

    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    molecule = RdkitMolecule(ammonia)
    scheme = RdkitTransition(step)
    assert isinstance(molecule, VMobject)
    assert isinstance(scheme, VMobject)
    packed = VGroup(scheme)
    assert scheme in packed.submobjects
    assert molecule.width > 0
    assert scheme.width > molecule.width


def test_rdkit_player_keeps_one_stage_root_on_a_real_scene():
    from manim import Group, Scene, tempconfig

    from chemanimate.demos.cielo_fumarate_chemistry import (
        cielo_fumarate_from_water_network,
        cielo_fumarate_from_water_pathway,
    )

    records = []

    class Probe(Scene):
        def construct(self) -> None:
            player = PathwayPlayer(
                cielo_fumarate_from_water_network(),
                cielo_fumarate_from_water_pathway(),
                include_phase=True,
                depict="rdkit",
            )
            orig = Scene.play.__get__(self, Scene)

            def play(*anims, **kwargs):
                orig(*anims, **kwargs)
                records.append(
                    {
                        "n": len(self.mobjects),
                        "stage": player.stage in self.mobjects,
                        "root_mols": sum(
                            isinstance(mob, Molecule) for mob in self.mobjects
                        ),
                        "groups": sum(type(mob) is Group for mob in self.mobjects),
                    }
                )

            self.play = play
            player.play(self, show_graph=False, hold_time=0)

    with tempconfig(
        {
            "dry_run": True,
            "write_to_movie": False,
            "disable_caching": True,
            "verbosity": "ERROR",
            "pixel_height": 180,
            "pixel_width": 320,
            "frame_rate": 5,
        }
    ):
        Probe().render()

    assert records
    for row in records:
        assert row["n"] == 1, row
        assert row["stage"], row
        assert row["root_mols"] == 0, row
        assert row["groups"] == 0, row
