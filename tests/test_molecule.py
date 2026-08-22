"""Lightweight tests that do not require rendering."""

from chemanimate import Molecule, AtomStyle
from chemanimate.layout import mol_from_smiles, ensure_2d_coords, extract_bonds


def test_ethanol_bond_count():
    mol = ensure_2d_coords(mol_from_smiles("CCO"))
    assert len(extract_bonds(mol)) == 2


def test_molecule_builds():
    m = Molecule("c1ccccc1")  # benzene
    assert len(m._atom_records) == 6
    assert len(m._bond_records) == 6


def test_atoms_by_symbol():
    style = AtomStyle(show_carbons=False, show_hydrogens=False)
    m = Molecule("CCO", style=style)
    assert len(m.atoms_by_symbol("O")) == 1


def test_molecule_caption():
    m = Molecule("CCO", caption="EtOH", target_span=2.0)
    assert m.caption_mobject is not None
    assert "EtOH" in m.caption_mobject.text


def test_themes():
    from chemanimate.themes import list_themes, style_from_theme

    assert "jmol" in list_themes()
    s = style_from_theme("jmol")
    assert s.color_for("O") == "#FF0D0D"
    assert s.color_for("N") == "#3050F8"


def test_dmt_species():
    from chemanimate.demos.species import dmt, dmth

    assert dmt().net_charge == 0
    assert dmth().net_charge == 1


def test_formula_to_tex_uses_subscripts_and_charges():
    from chemanimate.labels import formula_to_tex

    plain = formula_to_tex("H2O", mhchem=False)
    assert "_{2}" in plain
    assert formula_to_tex("NH4+", mhchem=True) == r"\ce{NH4+}"
    assert r"\cdot" in formula_to_tex("(MesH)H2Cit * 1.5 H2O", mhchem=False)


def test_mescalinium_charge():
    from chemanimate.demos.species import (
        MONOMESCALINE_CITRATE_SESQUIHYDRATE,
        dihydrogen_citrate,
        mescaline,
        mescalinium,
    )

    cat = mescalinium()
    an = dihydrogen_citrate()
    assert cat.net_charge == 1
    assert an.net_charge == -1
    assert len(cat.charged_atoms()) >= 1
    assert len(an.charged_atoms()) >= 1

    salt = MONOMESCALINE_CITRATE_SESQUIHYDRATE
    assert salt.cation_count == 1
    assert salt.anion_count == 1
    assert salt.water_count == 1.5
    assert mescaline().net_charge == 0
