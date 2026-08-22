"""chemanimate — molecule visualization with Manim Community and RDKit."""

from importlib import import_module

from chemanimate.models import (
    Atom,
    Bond,
    ChemicalPathway,
    ChemicalState,
    Conditions,
    ElectronPush,
    ReactionNetwork,
    StateTransition,
    Step,
    Term,
    compile_chemical_pathway,
    formula_to_tex,
    transform,
)
from chemanimate.styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    PRESENTATION_PALETTE,
    charge_label_text,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)

_LAZY = {
    "Molecule": ("chemanimate.drawing", "Molecule"),
    "ChemicalEquation": ("chemanimate.drawing", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.drawing", "chemistry_label"),
    "ReactionNetworkMobject": ("chemanimate.drawing", "ReactionNetworkMobject"),
    "electron_arrows": ("chemanimate.drawing", "electron_arrows"),
    "step_animations": ("chemanimate.drawing", "step_animations"),
    "CieloFromWater": (
        "chemanimate.demos.cielo",
        "CieloFromWater",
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
    "Bond",
    "Term",
    "Step",
    "Conditions",
    "ElectronPush",
    "transform",
    "Molecule",
    "ChemicalEquation",
    "charge_label_text",
    "MoleculeRenderStyle",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "PRESENTATION_PALETTE",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
    "ChemicalPathway",
    "ChemicalState",
    "ReactionNetwork",
    "StateTransition",
    "ReactionNetworkMobject",
    "compile_chemical_pathway",
    "step_animations",
    "electron_arrows",
    "CieloFromWater",
    "chemistry_label",
    "formula_to_tex",
    "__version__",
]

__version__ = "0.1.0"
