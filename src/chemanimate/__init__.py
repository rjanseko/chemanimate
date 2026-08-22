"""chemanimate — molecule visualization with Manim Community and RDKit."""

from importlib import import_module

from chemanimate.models import (
    Atom,
    Bond,
    ChemicalPathway,
    ChemicalState,
    ReactionNetwork,
    StateTransition,
    compile_chemical_pathway,
)
from chemanimate.styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    PRESENTATION_PALETTE,
    THEMES,
    charge_label_text,
    list_molecule_render_styles,
    list_themes,
    resolve_molecule_render_style,
)

_LAZY = {
    "Molecule": ("chemanimate.models", "Molecule"),
    "ChemicalEquation": ("chemanimate.models", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models", "chemistry_label"),
    "formula_to_tex": ("chemanimate.models", "formula_to_tex"),
    "ReactionNetworkMobject": (
        "chemanimate.models.network",
        "ReactionNetworkMobject",
    ),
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
    "Molecule",
    "ChemicalEquation",
    "charge_label_text",
    "MoleculeRenderStyle",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "PRESENTATION_PALETTE",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
    "THEMES",
    "list_themes",
    "ChemicalPathway",
    "ChemicalState",
    "ReactionNetwork",
    "StateTransition",
    "ReactionNetworkMobject",
    "compile_chemical_pathway",
    "CieloFromWater",
    "chemistry_label",
    "formula_to_tex",
    "__version__",
]

__version__ = "0.1.0"
