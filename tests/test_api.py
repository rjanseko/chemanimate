"""Public API surface, headless imports, and the TeX rendering requirement."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

import chemanimate


def test_every_public_name_resolves():
    for name in chemanimate.__all__:
        assert getattr(chemanimate, name) is not None, name


def test_headless_api_imports_with_manim_blocked():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "from chemanimate.drawing.styles import PALETTE, ELEMENT_COLOR, element_color; "
        "from chemanimate.styles import PALETTE as ShimPalette; "
        "assert ShimPalette is PALETTE; "
        "from chemanimate.models import Term, Step, transform, Conditions, "
        "ElectronPush, ReactionNetwork, compile_chemical_pathway, "
        "compile_pathway_beats, PathwayBeat, formula_to_tex, "
        "deprotonate, dissociate; "
        "from chemanimate.drawing.layout import circular_layout, process_layout; "
        "from chemanimate.drawing.rdkit_draw import term_to_svg, step_to_svg; "
        "from chemanimate.models.chemistry import Atom, Bond, mol_from_smiles; "
        "from chemanimate import ( "
        "ReactionNetwork as RootNetwork, formula_to_tex as RootTex, "
        "Term as RootTerm, Step as RootStep, transform as RootTransform, "
        "deprotonate as RootDeprotonate, dissociate as RootDissociate, "
        "Conditions as RootConditions, ElectronPush as RootPush, "
        "PALETTE as RootPalette); "
        "assert element_color('O') == PALETTE.anion; "
        "assert ELEMENT_COLOR['N'] == PALETTE.cation; "
        "assert RootPalette is PALETTE; "
        "assert mol_from_smiles('CCO').GetNumAtoms() == 3; "
        "assert formula_to_tex('H2O') == r'\\ce{H2O}'; "
        "assert RootTex is formula_to_tex; "
        "assert tuple(circular_layout(('a',))) == ('a',); "
        "assert tuple(process_layout(('a', 'b'), (('a', 'b'),))) == ('a', 'b'); "
        "assert RootNetwork is ReactionNetwork; "
        "assert RootTerm is Term and RootStep is Step and RootTransform is transform; "
        "assert RootDeprotonate is deprotonate and RootDissociate is dissociate; "
        "assert RootConditions is Conditions and RootPush is ElectronPush; "
        "assert callable(compile_chemical_pathway) and callable(transform); "
        "assert callable(deprotonate) and callable(dissociate); "
        "assert callable(compile_pathway_beats); "
        "water = Term('water', 'O', tex='H2O', phase='l'); "
        "assert water.formula == 'H2O'; "
        "lime = Term('lime', '[Ca+2].[OH-].[OH-]', tex='Ca(OH)2', phase='s'); "
        "assert lime.charge == 0; "
        "step = transform(Term('ammonia', 'N', tex='NH3'), '[N:1]>>[N+:1]', key='ammonium', tex='NH4+'); "
        "assert isinstance(step, Step) and step.atom_changes; "
        "assert '<svg' in term_to_svg(water); "
        "assert '<svg' in step_to_svg(step); "
        "assert Conditions(note='OH-').note == 'OH-'; "
        "from chemanimate.demos.cielo_chemistry import mescaline_citrate_network, "
        "cielo_from_water_network; "
        "from chemanimate.demos.cielo_fumarate_chemistry import "
        "mescaline_fumarate_network, cielo_fumarate_from_water_network; "
        "assert mescaline_citrate_network().validate() == []; "
        "assert cielo_from_water_network().validate() == []; "
        "assert mescaline_fumarate_network().validate() == []; "
        "assert cielo_fumarate_from_water_network().validate() == []"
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


def test_mhchem_is_installed():
    kpsewhich = shutil.which("kpsewhich")
    assert kpsewhich is not None, "TeX Live (kpsewhich) is required for rendering"

    completed = subprocess.run(
        [kpsewhich, "mhchem.sty"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert completed.returncode == 0
    assert completed.stdout.strip(), (
        "mhchem.sty is required; install the TeX Live chemistry collection"
    )
