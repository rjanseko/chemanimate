"""chemanimate — molecule visualization with Manim Community and RDKit."""

from importlib import import_module

from chemanimate.models import (
    AMMONIUM_DEPROTONATION,
    CARBOXYL_DEPROTONATION,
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
    deprotonate,
    dissociate,
    formula_to_tex,
    transform,
)
from chemanimate.drawing.styles import PALETTE, charge_label_text

_LAZY = {
    "Molecule": ("chemanimate.drawing", "Molecule"),
    "ChemicalEquation": ("chemanimate.drawing", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.drawing", "chemistry_label"),
    "ReactionNetworkMobject": ("chemanimate.drawing", "ReactionNetworkMobject"),
    "PathwayPlayer": ("chemanimate.drawing", "PathwayPlayer"),
    "PathwayOverlay": ("chemanimate.drawing", "PathwayOverlay"),
    "electron_arrows": ("chemanimate.drawing", "electron_arrows"),
    "mapped_morph": ("chemanimate.drawing", "mapped_morph"),
    "step_animations": ("chemanimate.drawing", "step_animations"),
    "CieloFromWater": (
        "chemanimate.demos.cielo",
        "CieloFromWater",
    ),
    "CieloFumarateFromWater": (
        "chemanimate.demos.cielo_fumarate",
        "CieloFumarateFromWater",
    ),
    "CieloFumarateRdkit": (
        "chemanimate.demos.cielo_fumarate",
        "CieloFumarateRdkit",
    ),
    "MescalineFumarateCrystallize": (
        "chemanimate.demos.cielo_fumarate",
        "MescalineFumarateCrystallize",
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
    "AMMONIUM_DEPROTONATION",
    "CARBOXYL_DEPROTONATION",
    "deprotonate",
    "dissociate",
    "transform",
    "Molecule",
    "ChemicalEquation",
    "charge_label_text",
    "PALETTE",
    "ChemicalPathway",
    "ChemicalState",
    "ReactionNetwork",
    "StateTransition",
    "ReactionNetworkMobject",
    "compile_chemical_pathway",
    "step_animations",
    "electron_arrows",
    "mapped_morph",
    "PathwayPlayer",
    "PathwayOverlay",
    "CieloFromWater",
    "CieloFumarateFromWater",
    "CieloFumarateRdkit",
    "MescalineFumarateCrystallize",
    "chemistry_label",
    "formula_to_tex",
    "__version__",
]

__version__ = "0.1.0"
