"""Chemistry models: records, reagents, reaction networks, and drawing types.

Manim-free records, reagents, and reaction networks import immediately.
Drawing types (``Molecule``, ``ChemicalEquation``, ``ReactionNetworkMobject``)
load lazily so chemistry-only code can run when Manim is unavailable.
"""

from importlib import import_module

from chemanimate.models.chemistry import (
    Atom,
    Bond,
    Reagent,
    Term,
    center_and_scale,
    derive,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
    reagent,
)
from chemanimate.models.state import (
    ChemicalPathway,
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    compile_chemical_pathway,
)

_LAZY = {
    "Molecule": ("chemanimate.models.molecule", "Molecule"),
    "ChemicalEquation": ("chemanimate.models.equation", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models.equation", "chemistry_label"),
    "formula_to_tex": ("chemanimate.models.equation", "formula_to_tex"),
    "ReactionNetworkMobject": (
        "chemanimate.models.network",
        "ReactionNetworkMobject",
    ),
    "circular_layout": ("chemanimate.models.network", "circular_layout"),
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
    "Bond",
    "ChemicalEquation",
    "ChemicalPathway",
    "ChemicalState",
    "Molecule",
    "ReactionNetwork",
    "ReactionNetworkMobject",
    "Reagent",
    "StateTransition",
    "Term",
    "center_and_scale",
    "chemistry_label",
    "circular_layout",
    "compile_chemical_pathway",
    "derive",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "formula_to_tex",
    "mol_from_smiles",
    "reagent",
]
