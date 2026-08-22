"""Chemistry models: atoms, bonds, molecules, and chemical notation.

Manim-free records and RDKit helpers import immediately. Drawing types
(``Molecule``, ``ChemicalEquation``) load lazily so chemistry-only code can
run when Manim is unavailable.
"""

from importlib import import_module

from chemanimate.models.chem import (
    Atom,
    Bond,
    center_and_scale,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
)
from chemanimate.models.chemistry import Reagent, Term, derive, reagent

_LAZY = {
    "Molecule": ("chemanimate.models.molecule", "Molecule"),
    "ChemicalEquation": ("chemanimate.models.equation", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models.equation", "chemistry_label"),
    "formula_to_tex": ("chemanimate.models.equation", "formula_to_tex"),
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
    "Molecule",
    "Reagent",
    "Term",
    "center_and_scale",
    "chemistry_label",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "formula_to_tex",
    "mol_from_smiles",
    "derive",
    "reagent",
]
