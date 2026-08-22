"""Focused tests for the selectable molecule rendering API."""

from __future__ import annotations

import os
import subprocess
import sys

import numpy as np
import pytest

from chemanimate.molecule import Molecule
from chemanimate.molecule.styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)
from chemanimate.molecule.atom_style import DEFAULT_STYLE

MESCALINE = "COc1cc(CCN)cc(OC)c1OC"
STYLE_NAMES = (
    "skeletal",
    "ball-and-stick",
    "space-filling",
    "presentation",
)


def test_registry_lists_and_resolves_public_style_names():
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
    style = resolve_molecule_render_style("skeletal")
    with pytest.raises((AttributeError, TypeError)):
        style.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        style.colors["C"] = "#000000"  # type: ignore[index]


def test_geometry_and_rdkit_indexing_are_invariant_across_styles():
    molecules = [Molecule(MESCALINE, render_style=name) for name in STYLE_NAMES]
    reference = molecules[0]
    for molecule in molecules[1:]:
        assert molecule.rdkit_mol.GetNumAtoms() == reference.rdkit_mol.GetNumAtoms()
        assert molecule.rdkit_mol.GetNumBonds() == reference.rdkit_mol.GetNumBonds()
        assert molecule.atom_positions.keys() == reference.atom_positions.keys()
        for index, position in molecule.atom_positions.items():
            assert np.allclose(position, reference.atom_positions[index])


def test_logical_atom_selection_and_highlights_work_for_every_style():
    for name in STYLE_NAMES:
        molecule = Molecule(MESCALINE, render_style=name)
        nitrogens = molecule.atoms_by_symbol("N")
        carbons = molecule.atoms_by_symbol("C")
        assert len(nitrogens) == 1
        assert len(carbons) == 11
        assert len(molecule.highlight_atoms([0, 1, 2])) == 3
        # Skeletal implicit carbons still expose a real anchor group.
        assert len(molecule.atom(2)) >= 1


def test_formal_charge_markers_work_for_every_style():
    for name in STYLE_NAMES:
        molecule = Molecule("COc1cc(CC[NH3+])cc(OC)c1OC", render_style=name)
        assert molecule.net_charge == 1
        assert len(molecule.charged_atoms()) == 1
        assert len(molecule._charge_mobjects) == 1


def test_skeletal_is_default_and_legacy_atom_style_requires_explicit_opt_in():
    molecule = Molecule("CCO")
    assert molecule.style is DEFAULT_STYLE
    assert molecule.render_style is DEFAULT_MOLECULE_RENDER_STYLE
    legacy = Molecule("CCO", style=DEFAULT_STYLE)
    assert legacy.style is DEFAULT_STYLE
    assert legacy.render_style is None
    with pytest.raises(ValueError, match="either style= or render_style="):
        Molecule("CCO", style=DEFAULT_STYLE, render_style="skeletal")


def test_state_molecule_presenter_defaults_to_skeletal():
    from chemanimate.demos.mescaline import mescaline_citrate_video_plan
    from chemanimate.process.state_molecule_presenter import StateMoleculePresenter

    presenter = StateMoleculePresenter(mescaline_citrate_video_plan())
    assert presenter.render_style is DEFAULT_MOLECULE_RENDER_STYLE
    assert presenter._molecule_style_kwargs == {
        "render_style": DEFAULT_MOLECULE_RENDER_STYLE
    }


def test_style_registry_imports_with_manim_blocked():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "from chemanimate.molecule.styles import "
        "list_molecule_render_styles, resolve_molecule_render_style; "
        "assert list_molecule_render_styles()[0] == 'skeletal'; "
        "assert resolve_molecule_render_style().name == 'skeletal'; "
        "assert resolve_molecule_render_style('space_filling').atom_mode == 'space_filling'"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, ["src", env.get("PYTHONPATH", "")])
    )
    done = subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        env=env,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr


def test_with_style_preserves_geometry_and_highlight_rings():
    molecule = Molecule(MESCALINE)
    alternate = molecule.with_style("presentation")
    assert alternate.render_style.name == "presentation"
    for index, position in molecule.atom_positions.items():
        assert np.allclose(position, alternate.atom_positions[index])
    rings = molecule.highlight_atoms([0, 1])
    assert len(rings) == 2


def test_demo_scene_is_exported_and_listed():
    from chemanimate import CieloFromWater, MescalineMoleculeStylesDemo, SesquihydrateLattice
    from chemanimate.cli import DEMO_SCENES
    from chemanimate.scenes import CieloFromWater as CieloExport
    from chemanimate.scenes import MescalineMoleculeStylesDemo as SceneExport
    from chemanimate.scenes import SesquihydrateLattice as LatticeExport

    assert MescalineMoleculeStylesDemo is not None
    assert SceneExport is not None
    assert CieloFromWater is not None
    assert CieloExport is not None
    assert SesquihydrateLattice is not None
    assert LatticeExport is not None
    assert "MescalineMoleculeStylesDemo" in DEMO_SCENES
    assert "SesquihydrateLattice" in DEMO_SCENES
    assert "CieloFromWater" in DEMO_SCENES
    assert "SlideLayoutDemo" in DEMO_SCENES
