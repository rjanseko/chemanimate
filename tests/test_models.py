"""Tests for chemanimate.models: records, RDKit helpers, and the Molecule mobject."""

from __future__ import annotations

import numpy as np
import pytest

from chemanimate.models import Molecule
from chemanimate.models.chem import (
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


def test_style_and_render_style_are_exclusive():
    from chemanimate.styles import DEFAULT_MOLECULE_RENDER_STYLE, DEFAULT_STYLE

    molecule = Molecule("CCO")
    assert molecule.render_style is DEFAULT_MOLECULE_RENDER_STYLE
    legacy = Molecule("CCO", style=DEFAULT_STYLE)
    assert legacy.render_style is None
    with pytest.raises(ValueError, match="either style= or render_style="):
        Molecule("CCO", style=DEFAULT_STYLE, render_style="skeletal")


def test_with_style_preserves_geometry():
    molecule = Molecule(MESCALINE)
    alternate = molecule.with_style("presentation")
    assert alternate.render_style.name == "presentation"
    for index, position in molecule.atom_positions.items():
        assert np.allclose(position, alternate.atom_positions[index])
    assert len(molecule.highlight_atoms([0, 1])) == 2


def test_formula_to_tex_uses_subscripts_and_charges():
    from chemanimate.models import formula_to_tex

    plain = formula_to_tex("H2O", mhchem=False)
    assert "_{2}" in plain
    assert formula_to_tex("NH4+", mhchem=True) == r"\ce{NH4+}"
    assert r"\cdot" in formula_to_tex("(MesH)H2Cit * 1.5 H2O", mhchem=False)


def test_chemical_equation_is_exported():
    from manim import VGroup

    from chemanimate.models import ChemicalEquation

    assert issubclass(ChemicalEquation, VGroup)
    for method in ("piece", "flash_anims", "unflash_anims", "reveal", "pulse"):
        assert callable(getattr(ChemicalEquation, method))
