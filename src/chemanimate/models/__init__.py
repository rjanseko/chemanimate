"""Chemistry models: records, reaction steps, networks, and drawing types.

Manim-free records, steps, and reaction networks import immediately.
Drawing types (``Molecule``, ``ChemicalEquation``, ``ReactionNetworkMobject``)
load lazily so chemistry-only code can run when Manim is unavailable.
"""

from importlib import import_module

from chemanimate.models.chemistry import (
    Atom,
    AtomChange,
    AtomMap,
    Bond,
    BondChange,
    Conditions,
    ElectronPush,
    Step,
    Term,
    center_and_scale,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    format_terms,
    formula_to_tex,
    mol_from_smiles,
    transform,
)
from chemanimate.models.state import (
    ChemicalPathway,
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    circular_layout,
    compile_chemical_pathway,
)

_LAZY = {
    "Molecule": ("chemanimate.models.molecule", "Molecule"),
    "ChemicalEquation": ("chemanimate.models.chemistry", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models.chemistry", "chemistry_label"),
    "chem_tex_template": ("chemanimate.models.chemistry", "chem_tex_template"),
    "ReactionNetworkMobject": (
        "chemanimate.models.state",
        "ReactionNetworkMobject",
    ),
}


def __getattr__(name: str):
    if name not in _LAZY:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = _LAZY[name]
    value = getattr(import_module(module_name), attribute)
    globals()[name] = value
    return value


__all__ = [
    "Atom",
    "AtomChange",
    "AtomMap",
    "Bond",
    "BondChange",
    "ChemicalEquation",
    "ChemicalPathway",
    "ChemicalState",
    "Conditions",
    "ElectronPush",
    "Molecule",
    "ReactionNetwork",
    "ReactionNetworkMobject",
    "StateTransition",
    "Step",
    "Term",
    "center_and_scale",
    "chem_tex_template",
    "chemistry_label",
    "circular_layout",
    "compile_chemical_pathway",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "format_terms",
    "formula_to_tex",
    "mol_from_smiles",
    "transform",
]
