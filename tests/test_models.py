"""Chemistry records, styles, and the Molecule mobject."""

from __future__ import annotations

import numpy as np
import pytest

from chemanimate.drawing import Molecule, electron_arrows, step_animations
from chemanimate.models import Term, transform
from chemanimate.models.chemistry import (
    Atom,
    Bond,
    BondChange,
    Conditions,
    ElectronPush,
    center_and_scale,
    ensure_2d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
)

MESCALINE = "COc1cc(CCN)cc(OC)c1OC"
STYLE_NAMES = ("skeletal", "ball-and-stick", "space-filling", "presentation")


def test_atom_and_bond_extraction():
    mol = ensure_2d_coords(mol_from_smiles("CCO"))
    atoms = extract_atoms(mol)
    bonds = extract_bonds(mol)
    assert [a.symbol for a in atoms] == ["C", "C", "O"]
    assert all(isinstance(a, Atom) and a.formal_charge == 0 for a in atoms)
    assert len(bonds) == 2
    assert all(isinstance(b, Bond) and b.order == 1.0 for b in bonds)


def test_records_are_immutable():
    atom = Atom(index=0, symbol="C", position=np.zeros(3))
    with pytest.raises(AttributeError):
        atom.symbol = "N"  # type: ignore[misc]


def test_invalid_smiles_raises():
    with pytest.raises(ValueError, match="Invalid SMILES"):
        mol_from_smiles("not-a-molecule")


def test_term_counts_formula_units_including_hydrates():
    water = Term("water", "O", tex="H2O", phase="l")
    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    hydrate = Term(
        "calcium_chloride",
        "[Ca+2].[Cl-].[Cl-]",
        tex="CaCl2 * 2 H2O",
        phase="s",
        hydrate=2,
    )

    assert water.structure_smiles == "O"
    assert hydroxide.charge == -1
    assert lime.part_formulas == ("Ca+2", "HO-", "HO-")
    assert hydrate.formula == "CaCl2H4O2"
    assert hydrate.charge == 0
    assert hydrate.part_formulas == ("Ca+2", "Cl-", "Cl-", "H2O")
    assert hydrate.average_mass == pytest.approx(147.01, abs=0.05)
    assert (hydroxide * 2).count == 2
    assert hydroxide.as_role("reagent").role == "reagent"


@pytest.mark.parametrize(
    ("args", "kwargs", "message"),
    [
        (("not-smiles",), {}, "Invalid SMILES"),
        (("O",), {"phase": "plasma"}, "Unknown phase"),
        (("...",), {}, "needs at least one SMILES part"),
    ],
)
def test_term_rejects_invalid_inputs(args, kwargs, message):
    with pytest.raises(ValueError, match=message):
        Term("bad", *args, tex="X", **kwargs)


def test_transform_records_atom_changes():
    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")

    assert step.kind == "elementary"
    assert step.product.canonical_smiles == "[NH4+]"
    assert step.product.formula == "H4N+"
    assert step.reactants[0].role == "substrate"
    assert len(step.atom_changes) == 1
    change = step.atom_changes[0]
    assert change.charge_from == 0 and change.charge_to == 1
    assert change.hydrogens_from == 3 and change.hydrogens_to == 4
    assert step.bond_changes == ()
    assert step.mapping[0].map_number == 1


def test_transform_records_bond_order_changes():
    step = transform(
        Term("ethene", "C=C", tex="C2H4"),
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
    )
    assert step.bond_changes == (
        BondChange(action="change", begin=0, end=1, order_from=2.0, order_to=1.0),
    )


def test_transform_rejects_a_non_matching_smarts():
    water = Term("water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError, match="does not apply"):
        transform(
            water,
            "[N:1]>>[N+:1]",
            key="impossible",
            tex="X",
        )


def test_step_equation_parts_are_named_mhchem_fragments():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    water = Term("water", "O", tex="H2O", phase="l")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    net = step.around(
        reagents=(hydronium.as_role("reagent"),),
        coproducts=(water,),
        conditions=Conditions(note="H3O+"),
    )

    keys = [key for key, _tex in net.equation_parts()]
    assert keys == ["ammonia", "plus_r1", "hydronium", "arrow", "ammonium", "plus_p1", "water"]
    tex = dict(net.equation_parts())
    assert tex["ammonia"] == r"\ce{NH3}"
    assert tex["arrow"] == r"\ce{->[H3O+]}"
    assert tex["water"] == r"\ce{H2O}"
    assert dict(net.equation_parts(include_phase=True))["water"] == r"\ce{H2O (l)}"


def test_step_around_adds_reagents_and_conditions():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    water = Term("water", "O", tex="H2O", phase="l")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    net = step.around(
        reagents=(hydronium.as_role("reagent"),),
        coproducts=(water,),
        conditions=Conditions(note="H3O+"),
    )

    assert net.equation_arrow == "->[H3O+]"
    assert [term.key for term in net.reactants] == ["ammonia", "hydronium"]
    assert [term.key for term in net.products] == ["ammonium", "water"]
    assert net.atom_changes == step.atom_changes


def test_electron_push_is_stored_on_a_step():
    ammonia = Term("ammonia", "N", tex="NH3")
    push = ElectronPush(source=(0,), target=(0,), electrons=2)
    step = transform(
        ammonia,
        "[N:1]>>[N+:1]",
        key="ammonium",
        tex="NH4+",
        pushes=(push,),
    )
    assert step.pushes == (push,)


def test_center_and_scale_spans_target():
    positions = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]])
    scaled = center_and_scale(positions, target_span=5.0)
    assert np.isclose(np.ptp(scaled[:, 0]), 5.0)
    assert np.allclose(scaled.mean(axis=0), 0.0)


def test_molecule_builds():
    m = Molecule("c1ccccc1")  # benzene
    assert len(m._atom_records) == 6
    assert len(m._bond_records) == 6
    assert m.term is None


def test_drawing_molecule_accepts_a_term():
    water = Term("water", "O", tex="H2O", phase="l")
    drawn = Molecule(water)
    assert drawn.term is water
    assert len(drawn._atom_records) == 1
    assert drawn.with_style("presentation").term is water


def test_step_animations_indicate_charge_change():
    from manim import FadeOut, Indicate

    ammonia = Term("ammonia", "N", tex="NH3")
    protonate = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    drawn = Molecule(ammonia)
    anims = step_animations(drawn, protonate)
    assert any(isinstance(anim, Indicate) for anim in anims)

    mescalinium = Term(
        "mescalinium", "COc1cc(CC[NH3+])cc(OC)c1OC", tex="MesH+"
    )
    deprotonate = transform(
        mescalinium,
        "[NX4+;H3:1]>>[NX3+0;H2:1]",
        key="mescaline",
        tex="Mes",
    )
    cation = Molecule(mescalinium)
    kinds = [type(anim) for anim in step_animations(cation, deprotonate)]
    assert Indicate in kinds
    assert FadeOut in kinds


def test_step_animations_flash_bond_changes():
    from manim import FadeIn, Indicate

    ethene = Term("ethene", "C=C", tex="C2H4")
    step = transform(
        ethene,
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
        pushes=(ElectronPush(source=(0,), target=(1,), electrons=2),),
    )
    drawn = Molecule(ethene)
    before = len(drawn)
    assert drawn.bond(0, 1)
    anims = step_animations(drawn, step)
    assert any(isinstance(anim, Indicate) for anim in anims)
    assert any(isinstance(anim, FadeIn) for anim in anims)
    assert len(drawn) == before
    same = transform(
        ethene,
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
        pushes=(ElectronPush(source=(0,), target=(0,), electrons=2),),
    )
    assert len(electron_arrows(drawn, same)) == 0


def test_atoms_by_symbol_and_caption():
    m = Molecule("CCO", caption="EtOH", target_span=2.0)
    assert len(m.atoms_by_symbol("O")) == 1
    assert m.caption_mobject is not None
    assert "EtOH" in m.caption_mobject.text


def test_formal_charges():
    m = Molecule("COc1cc(CC[NH3+])cc(OC)c1OC")
    assert m.net_charge == 1
    assert len(m.charged_atoms()) == 1
    badges = [m.charge_badge(index) for index in m.atom_positions]
    assert sum(badge is not None for badge in badges) == 1


def test_molecule_exposes_atom_and_bond_lookups():
    m = Molecule("CCO")
    assert m.has_atom(0) and m.has_atom(2)
    assert not m.has_atom(99)
    assert m.atom(0)
    assert m.has_bond(0, 1) and m.has_bond(1, 0)
    assert not m.has_bond(0, 2)
    assert m.charge_badge(0) is None


def test_geometry_is_invariant_across_render_styles():
    molecules = [Molecule(MESCALINE, render_style=name) for name in STYLE_NAMES]
    reference = molecules[0]
    for molecule in molecules[1:]:
        assert molecule.atom_positions.keys() == reference.atom_positions.keys()
        for index, position in molecule.atom_positions.items():
            assert np.allclose(position, reference.atom_positions[index])


def test_default_render_style_is_skeletal():
    from chemanimate.styles import DEFAULT_MOLECULE_RENDER_STYLE

    molecule = Molecule("CCO")
    assert molecule.render_style is DEFAULT_MOLECULE_RENDER_STYLE


def test_with_style_preserves_geometry():
    molecule = Molecule(MESCALINE)
    alternate = molecule.with_style("presentation")
    assert alternate.render_style.name == "presentation"
    for index, position in molecule.atom_positions.items():
        assert np.allclose(position, alternate.atom_positions[index])
    assert len(molecule.highlight_atoms([0, 1])) == 2


def test_formula_to_tex_wraps_mhchem_source():
    from chemanimate.models import formula_to_tex, format_terms, Term

    assert formula_to_tex("H2O") == r"\ce{H2O}"
    assert formula_to_tex("NH4+") == r"\ce{NH4+}"
    assert formula_to_tex("(MesH)H2Cit * 1.5 H2O") == (
        r"\ce{(MesH)H2Cit * 1.5 H2O}"
    )
    water = Term("water", "O", tex="H2O", phase="l", count=2)
    assert water.as_tex() == "2 H2O (l)"
    assert water.as_tex(include_phase=False) == "2 H2O"
    assert format_terms((water,)) == "2 H2O (l)"


def test_chemical_equation_is_exported():
    from manim import VGroup

    from chemanimate.drawing import ChemicalEquation, chem_tex_template

    assert issubclass(ChemicalEquation, VGroup)
    assert "mhchem" in chem_tex_template().preamble
    for method in ("piece", "flash_anims", "unflash_anims", "reveal", "pulse", "from_step"):
        assert callable(getattr(ChemicalEquation, method))


def test_registry_lists_and_resolves_public_style_names():
    from chemanimate.styles import (
        DEFAULT_MOLECULE_RENDER_STYLE,
        MoleculeRenderStyle,
        list_molecule_render_styles,
        resolve_molecule_render_style,
    )

    assert list_molecule_render_styles() == STYLE_NAMES
    assert DEFAULT_MOLECULE_RENDER_STYLE.name == "skeletal"
    assert resolve_molecule_render_style() is DEFAULT_MOLECULE_RENDER_STYLE
    for name in STYLE_NAMES:
        style = resolve_molecule_render_style(name)
        assert isinstance(style, MoleculeRenderStyle)
        assert style.name == name
        assert resolve_molecule_render_style(name.replace("-", "_")) is style
    with pytest.raises(ValueError, match="Unknown molecule render style"):
        resolve_molecule_render_style("wireframe")


def test_render_style_configuration_is_immutable():
    from chemanimate.styles import resolve_molecule_render_style

    style = resolve_molecule_render_style("skeletal")
    with pytest.raises((AttributeError, TypeError)):
        style.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        style.colors["C"] = "#000000"  # type: ignore[index]


def test_used_palettes_feed_the_render_styles():
    from chemanimate.styles import (
        CPK_HEX,
        PRESENTATION,
        PRESENTATION_HEX,
        PRESENTATION_PALETTE,
        SKELETAL,
        resolve_molecule_render_style,
    )

    assert SKELETAL.colors is PRESENTATION_HEX
    assert PRESENTATION.colors is PRESENTATION_HEX
    assert resolve_molecule_render_style("ball-and-stick").colors is CPK_HEX
    assert resolve_molecule_render_style("space-filling").colors is CPK_HEX
    assert PRESENTATION_HEX["O"] == PRESENTATION_PALETTE.anion
    assert CPK_HEX["O"] == "#FF0D0D"
    assert CPK_HEX["N"] == "#3050F8"


def test_presentation_stroke_follows_label_color():
    from chemanimate.styles import PRESENTATION, resolve_molecule_render_style

    balls = resolve_molecule_render_style("ball-and-stick")
    assert PRESENTATION.stroke_color_for("O") == PRESENTATION.label_color
    assert balls.stroke_color_for("O") == balls.color_for("O")


def test_charge_label_text():
    from chemanimate.styles import charge_label_text

    assert charge_label_text(0) == ""
    assert charge_label_text(1) == "+"
    assert charge_label_text(-1) == "−"
    assert charge_label_text(2) == "2+"
    assert charge_label_text(-3) == "3−"
