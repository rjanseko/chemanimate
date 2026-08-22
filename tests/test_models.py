"""Chemistry records, styles, and the Molecule mobject."""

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
