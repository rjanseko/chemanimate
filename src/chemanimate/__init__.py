"""chemanimate — molecule visualization with Manim Community and RDKit."""

from importlib import import_module

from chemanimate.models import Atom, Bond
from chemanimate.styles import (
    AtomStyle,
    CPK_COLORS,
    DEFAULT_MOLECULE_RENDER_STYLE,
    DEFAULT_STYLE,
    MoleculeRenderStyle,
    THEMES,
    charge_label_text,
    list_molecule_render_styles,
    list_themes,
    resolve_molecule_render_style,
    style_from_theme,
)
from chemanimate.process import (
    ChemicalState,
    ChemicalStateDiagram,
    StatePlan,
    StateSegment,
    StateTransition,
    Step,
    compile_state_plan,
)

_LAZY = {
    "Molecule": ("chemanimate.models", "Molecule"),
    "ChemicalEquation": ("chemanimate.models", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models", "chemistry_label"),
    "formula_to_tex": ("chemanimate.models", "formula_to_tex"),
    "StateDiagramMobject": (
        "chemanimate.process.state_diagram",
        "StateDiagramMobject",
    ),
    "ChemicalStateCard": (
        "chemanimate.process.state_diagram",
        "ChemicalStateCard",
    ),
    "MoleculeStylesScene": (
        "chemanimate.demos.molecule_styles",
        "MoleculeStylesScene",
    ),
    "MescalineStateDiagram": (
        "chemanimate.demos.state_diagram",
        "MescalineStateDiagram",
    ),
    "SesquihydrateLattice": (
        "chemanimate.demos.sesquihydrate_lattice",
        "SesquihydrateLattice",
    ),
    "CieloFromWater": (
        "chemanimate.demos.cielo_from_water",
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
    "AtomStyle",
    "CPK_COLORS",
    "DEFAULT_STYLE",
    "charge_label_text",
    "MoleculeRenderStyle",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
    "THEMES",
    "list_themes",
    "style_from_theme",
    "ChemicalState",
    "ChemicalStateDiagram",
    "StateTransition",
    "StatePlan",
    "StateSegment",
    "Step",
    "StateDiagramMobject",
    "ChemicalStateCard",
    "compile_state_plan",
    "CieloFromWater",
    "MescalineStateDiagram",
    "MoleculeStylesScene",
    "SesquihydrateLattice",
    "chemistry_label",
    "formula_to_tex",
    "__version__",
]

__version__ = "0.1.0"
