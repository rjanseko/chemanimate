"""Public API surface: lazy exports resolve and Manim-free paths stay Manim-free."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys

import pytest

import chemanimate
import chemanimate.models as models
import chemanimate.process as process


def test_every_public_name_resolves():
    for name in chemanimate.__all__:
        assert getattr(chemanimate, name) is not None, name


def test_process_exports_only_the_headless_core():
    assert set(process.__all__) == {
        "ChemicalPathway",
        "ChemicalState",
        "ReactionNetwork",
        "Reagent",
        "StateTransition",
        "Term",
        "compile_chemical_pathway",
        "derive",
        "reagent",
    }
    assert "ReactionNetworkMobject" not in process.__all__
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("chemanimate.process.state_diagram")


def test_drawing_types_live_on_models():
    assert "ReactionNetworkMobject" in models.__all__
    assert "circular_layout" in models.__all__
    from chemanimate.models import ReactionNetworkMobject
    from chemanimate import ReactionNetworkMobject as RootMobject

    assert RootMobject is ReactionNetworkMobject


def test_chemistry_models_have_canonical_models_exports():
    from chemanimate.models import chemistry

    for name in ("Reagent", "Term", "derive", "reagent", "Atom", "Bond"):
        assert name in models.__all__
        assert getattr(models, name) is getattr(chemistry, name)
    for name in ("Reagent", "Term", "derive", "reagent"):
        assert getattr(process, name) is getattr(models, name)


def test_runnable_scenes_are_exported():
    from chemanimate import (
        CieloFromWater,
        MescalineReactionNetwork,
        MoleculeStylesScene,
        SesquihydrateLattice,
    )
    from chemanimate.demos import CieloFromWater as CieloExport
    from chemanimate.demos import MescalineReactionNetwork as NetworkExport
    from chemanimate.demos import MoleculeStylesScene as StylesExport
    from chemanimate.demos import SesquihydrateLattice as LatticeExport

    assert StylesExport is MoleculeStylesScene
    assert NetworkExport is MescalineReactionNetwork
    assert CieloExport is CieloFromWater
    assert LatticeExport is SesquihydrateLattice


def test_headless_api_imports_with_manim_blocked():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "from chemanimate.styles import "
        "list_molecule_render_styles, resolve_molecule_render_style, THEMES; "
        "from chemanimate.models import Term, reagent; "
        "from chemanimate.models.chemistry import Atom, Bond, mol_from_smiles; "
        "from chemanimate.process import "
        "ReactionNetwork, compile_chemical_pathway; "
        "from chemanimate import ReactionNetwork as RootNetwork; "
        "assert list_molecule_render_styles()[0] == 'skeletal'; "
        "assert resolve_molecule_render_style().name == 'skeletal'; "
        "assert THEMES['jmol']['O'] == '#FF0D0D'; "
        "assert mol_from_smiles('CCO').GetNumAtoms() == 3; "
        "assert RootNetwork is ReactionNetwork; "
        "assert callable(compile_chemical_pathway) and callable(reagent)"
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
