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
    ChemTex,
    ChemicalState,
    ChemicalStateDiagram,
    ContinuityPair,
    MolecularVideoSpec,
    MoleculeActorSpec,
    Process,
    StateMoleculeSpec,
    StateTransition,
    StateVideoPlan,
    StateVideoSegment,
    Step,
    compile_molecular_video,
    compile_state_video,
    segment_for_spec,
    select_principal_species,
)

_LAZY = {
    "Molecule": ("chemanimate.models", "Molecule"),
    "ChemicalEquation": ("chemanimate.models", "ChemicalEquation"),
    "chemistry_label": ("chemanimate.models", "chemistry_label"),
    "formula_to_tex": ("chemanimate.models", "formula_to_tex"),
    "ProcessGraph": ("chemanimate.process.flowchart", "ProcessGraph"),
    "ProcessNode": ("chemanimate.process.flowchart", "ProcessNode"),
    "StateDiagramMobject": (
        "chemanimate.process.state_diagram",
        "StateDiagramMobject",
    ),
    "ChemicalStateCard": (
        "chemanimate.process.state_diagram",
        "ChemicalStateCard",
    ),
    "StateMoleculePresenter": (
        "chemanimate.process.state_molecule_presenter",
        "StateMoleculePresenter",
    ),
    "MoleculeStylesScene": (
        "chemanimate.scenes.molecule_styles",
        "MoleculeStylesScene",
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
    "ChemTex",
    "ChemicalState",
    "ChemicalStateDiagram",
    "ContinuityPair",
    "Process",
    "MolecularVideoSpec",
    "MoleculeActorSpec",
    "StateTransition",
    "StateMoleculeSpec",
    "StateVideoPlan",
    "StateVideoSegment",
    "Step",
    "ProcessGraph",
    "ProcessNode",
    "StateDiagramMobject",
    "ChemicalStateCard",
    "StateMoleculePresenter",
    "compile_molecular_video",
    "compile_state_video",
    "segment_for_spec",
    "select_principal_species",
    "CieloFromWater",
    "MoleculeStylesScene",
    "SesquihydrateLattice",
    "chemistry_label",
    "formula_to_tex",
    "__version__",
]

__version__ = "0.1.0"
