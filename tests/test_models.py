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


def test_transform_maps_a_bimolecular_proton_transfer():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    step = transform(
        ammonia,
        "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
        key="protonate",
        reagents=(hydronium.as_role("reagent"),),
        product_keys=("ammonium", "water"),
        tex=("NH4+", "H2O"),
    )

    assert [term.key for term in step.reactants] == ["ammonia", "hydronium"]
    assert [term.key for term in step.products] == ["ammonium", "water"]
    assert step.product.canonical_smiles == "[NH4+]"
    assert step.products[1].canonical_smiles == "O"
    assert step.warnings() == []
    assert step.mapping[0].reactant_index == 0
    assert all(item.reactant_index == 0 for item in step.mapping)
    drawn = Molecule(ammonia)
    assert all(drawn.has_atom(item.reactant_index) for item in step.mapping)


def test_transform_keeps_cleavage_fragments_as_products():
    ethane = Term("ethane", "CC", tex="C2H6")
    step = transform(
        ethane,
        "[C:1]-[C:2]>>[C:1].[C:2]",
        key="split",
        product_keys=("left", "right"),
        tex=("CH3", "CH3"),
    )
    assert [term.canonical_smiles for term in step.products] == ["C", "C"]
    assert {item.reactant_index for item in step.mapping} == {0}


def test_transform_rejects_too_few_reagents_for_the_smarts():
    ammonia = Term("ammonia", "N", tex="NH3")
    with pytest.raises(ValueError, match="needs 2 reactant"):
        transform(
            ammonia,
            "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
            key="protonate",
            tex="NH4+",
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
    assert net.substrate.key == "ammonia"
    assert step.substrate.role == "substrate"


def test_around_keeps_mapped_smarts_products():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    chloride = Term("chloride", "[Cl-]", tex="Cl-")
    step = transform(
        ammonia,
        "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
        key="protonate",
        reagents=(hydronium.as_role("reagent"),),
        product_keys=("ammonium", "water"),
        tex=("NH4+", "H2O"),
    )
    net = step.around(coproducts=(chloride,))
    assert [term.key for term in net.products] == ["ammonium", "water", "chloride"]
    assert [term.key for term in net.reactants] == ["ammonia", "hydronium"]


def test_step_substrate_falls_back_to_the_first_reactant():
    from chemanimate.models import Step

    water = Term("water", "O", tex="H2O", phase="l")
    steam = Term("steam", "O", tex="H2O", phase="g")
    hop = Step("boil", (water,), (steam,), kind="phase")
    assert hop.substrate is water
    assert hop.product is steam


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


def test_center_and_scale_does_not_stretch_tiny_molecules():
    bond = np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0]])
    stretched = center_and_scale(bond, target_span=2.2)
    capped = center_and_scale(bond, target_span=2.2, min_source_span=5.0)
    assert np.isclose(np.ptp(stretched[:, 0]), 2.2)
    assert np.ptp(capped[:, 0]) < 1.0


def test_molecule_builds():
    m = Molecule("c1ccccc1")  # benzene
    assert len(m._atom_records) == 6
    assert len(m._bond_records) == 6
    assert m.term is None


def test_drawing_molecule_accepts_a_term():
    water = Term("water", "O", tex="H2O", phase="l")
    drawn = Molecule(water)
    assert drawn.term is water
    symbols = [atom.symbol for atom in drawn._atom_records]
    assert symbols.count("O") == 1
    assert symbols.count("H") == 2
    assert drawn.has_bond(0, 1) and drawn.has_bond(0, 2)


def test_mol_from_term_spreads_disconnected_fragments():
    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import extract_atoms, mol_from_term

    mol = mol_from_term(MESCALINE_CITRATE)
    assert mol.GetNumConformers() == 1
    positions = np.stack([atom.position for atom in extract_atoms(mol)])
    assert np.ptp(positions[:, 0]) > 12.0


def test_mol_from_term_keeps_salt_fragments_comparable():
    from rdkit import Chem

    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import extract_atoms, mol_from_term

    mol = mol_from_term(MESCALINE_CITRATE)
    positions = np.stack([atom.position for atom in extract_atoms(mol)])
    spans = []
    for fragment in Chem.GetMolFrags(mol):
        xy = positions[list(fragment)][:, :2]
        spans.append(float(np.ptp(xy, axis=0).max()) if xy.size else 0.0)
    assert min(spans) > max(spans) * 0.35


def test_inorganic_ions_draw_explicit_hydrogens_and_all_salt_parts():
    from chemanimate.models.chemistry import mol_from_term

    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    drawn_oh = Molecule(hydroxide)
    drawn_lime = Molecule(lime)
    oh_symbols = [atom.symbol for atom in drawn_oh._atom_records]
    lime_symbols = [atom.symbol for atom in drawn_lime._atom_records]
    assert oh_symbols.count("O") == 1 and oh_symbols.count("H") == 1
    assert drawn_oh.net_charge == -1
    assert drawn_oh.has_bond(0, 1)
    assert drawn_oh.charge_badge(0) is not None
    oxygen = next(atom for atom in drawn_oh._atom_records if atom.symbol == "O")
    hydrogen = next(atom for atom in drawn_oh._atom_records if atom.symbol == "H")
    assert oxygen.formal_charge == -1
    assert hydrogen.formal_charge == 0
    bond_len = float(np.linalg.norm(oxygen.position - hydrogen.position))
    assert bond_len > 0.8
    assert lime_symbols.count("Ca") == 1
    assert lime_symbols.count("O") == 2
    assert lime_symbols.count("H") == 2
    facts = mol_from_term(lime)
    assert facts.GetNumAtoms() == 5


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
    anims = step_animations(cation, deprotonate)
    kinds = [type(anim) for anim in anims]
    assert Indicate in kinds
    assert FadeOut in kinds
    faded = next(anim for anim in anims if isinstance(anim, FadeOut))
    assert not faded.remover
    for anim in anims:
        if isinstance(anim, Indicate):
            assert anim.mobject in cation.get_family()


def test_step_animations_flash_bond_changes():
    from manim import Indicate, Restore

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
    assert any(isinstance(anim, Restore) for anim in anims)
    assert len(drawn) == before + 1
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


def test_highlight_atoms_uses_the_palette():
    molecule = Molecule(MESCALINE)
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


def test_palette_is_the_only_color_scheme():
    from chemanimate.styles import ELEMENT_COLOR, PALETTE, element_color

    assert element_color("O") == PALETTE.anion
    assert element_color("N") == PALETTE.cation
    assert ELEMENT_COLOR["S"] == PALETTE.active
    with pytest.raises((AttributeError, TypeError)):
        PALETTE.ink = "#000000"  # type: ignore[misc]
    with pytest.raises(TypeError):
        ELEMENT_COLOR["O"] = "#000000"  # type: ignore[index]


def test_charge_label_text():
    from chemanimate.styles import charge_label_text

    assert charge_label_text(0) == ""
    assert charge_label_text(1) == "+"
    assert charge_label_text(-1) == "−"
    assert charge_label_text(2) == "2+"
    assert charge_label_text(-3) == "3−"
