"""Tests for chemanimate.models: records, RDKit helpers, and the Molecule mobject."""

from __future__ import annotations

import numpy as np
import pytest

from chemanimate.models import Molecule, derive, reagent
from chemanimate.models.chemistry import (
    Atom,
    Bond,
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


def test_reagent_reports_rdkit_facts_and_hydrate_composition():
    salt = reagent(
        "calcium_chloride",
        "[Ca+2].[Cl-].[Cl-]",
        tex="CaCl2 * 2 H2O",
        phase="s",
        hydrate=2,
    )

    assert salt.formula == "CaCl2H4O2"
    assert salt.charge == 0
    assert salt.component_formulas == ("Ca+2", "Cl-", "Cl-", "H2O")
    assert salt.average_mass == pytest.approx(147.01, abs=0.05)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"smiles": "not-smiles"}, "Invalid SMILES"),
        ({"smiles": "O", "phase": "plasma"}, "Unknown phase"),
        ({"smiles": "..."}, "needs at least one SMILES component"),
    ],
)
def test_reagent_rejects_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        reagent("bad", tex="X", **kwargs)


def test_derive_runs_smarts():
    ammonia = reagent("ammonia", "N", tex="NH3")
    ammonium = derive(
        ammonia,
        "[N:1]>>[N+:1]",
        key="ammonium",
        tex="NH4+",
    )

    assert ammonium.canonical_smiles == "[NH4+]"
    assert ammonium.formula == "H4N+"


def test_derive_rejects_a_non_matching_transform():
    water = reagent("water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError, match="does not apply"):
        derive(
            water,
            "[N:1]>>[N+:1]",
            key="impossible",
            tex="X",
        )


def test_center_and_scale_spans_target():
    positions = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]])
    scaled = center_and_scale(positions, target_span=5.0)
    assert np.isclose(np.ptp(scaled[:, 0]), 5.0)
    assert np.allclose(scaled.mean(axis=0), 0.0)


def test_molecule_builds():
    m = Molecule("c1ccccc1")  # benzene
    assert len(m._atom_records) == 6
    assert len(m._bond_records) == 6


def test_atoms_by_symbol_and_caption():
    m = Molecule("CCO", caption="EtOH", target_span=2.0)
    assert len(m.atoms_by_symbol("O")) == 1
    assert m.caption_mobject is not None
    assert "EtOH" in m.caption_mobject.text


def test_formal_charges():
    m = Molecule("COc1cc(CC[NH3+])cc(OC)c1OC")
    assert m.net_charge == 1
    assert len(m.charged_atoms()) == 1
    assert len(m._charge_mobjects) == 1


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


def test_circular_layout_covers_declared_order():
    from chemanimate.models import circular_layout

    keys = ("a", "b", "c")
    positions = circular_layout(keys)
    assert tuple(positions) == keys
    assert all(point.shape == (3,) for point in positions.values())
    assert np.allclose(circular_layout(keys)["a"], positions["a"])


def test_network_layout_requires_every_state():
    from chemanimate.models.state import ReactionNetworkMobject

    with pytest.raises(KeyError, match="missing state"):
        ReactionNetworkMobject._positions(
            ("left", "right"),
            radius=(1.0, 1.0),
            layout={"left": np.zeros(3)},
        )


def test_with_style_preserves_geometry():
    molecule = Molecule(MESCALINE)
    alternate = molecule.with_style("presentation")
    assert alternate.render_style.name == "presentation"
    for index, position in molecule.atom_positions.items():
        assert np.allclose(position, alternate.atom_positions[index])
    assert len(molecule.highlight_atoms([0, 1])) == 2


def test_formula_to_tex_wraps_mhchem_source():
    from chemanimate.models import formula_to_tex, format_terms, reagent, Term

    assert formula_to_tex("H2O") == r"\ce{H2O}"
    assert formula_to_tex("NH4+") == r"\ce{NH4+}"
    assert formula_to_tex("(MesH)H2Cit * 1.5 H2O") == (
        r"\ce{(MesH)H2Cit * 1.5 H2O}"
    )
    water = Term(reagent("water", "O", tex="H2O", phase="l"), count=2)
    assert water.as_tex() == "2 H2O (l)"
    assert water.as_tex(include_phase=False) == "2 H2O"
    assert format_terms((water,)) == "2 H2O (l)"


def test_chemical_equation_is_exported():
    from manim import VGroup

    from chemanimate.models import ChemicalEquation

    assert issubclass(ChemicalEquation, VGroup)
    from chemanimate.models.chemistry import chem_tex_template

    assert "mhchem" in chem_tex_template().preamble
    for method in ("piece", "flash_anims", "unflash_anims", "reveal", "pulse"):
        assert callable(getattr(ChemicalEquation, method))
