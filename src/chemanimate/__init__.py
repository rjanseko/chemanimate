"""chemanimate — molecule visualization with Manim Community and RDKit."""

from importlib import import_module

from chemanimate.molecule_styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    list_molecule_render_styles,
    resolve_molecule_render_style,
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
    "Molecule": ("chemanimate.molecule", "Molecule"),
    "HydrationShell": ("chemanimate.ionic", "HydrationShell"),
    "IonicContact": ("chemanimate.ionic", "IonicContact"),
    "SaltLattice": ("chemanimate.ionic", "SaltLattice"),
    "SaltUnit": ("chemanimate.ionic", "SaltUnit"),
    "WaterMolecule": ("chemanimate.ionic", "WaterMolecule"),
    "AtomStyle": ("chemanimate.style", "AtomStyle"),
    "CPK_COLORS": ("chemanimate.style", "CPK_COLORS"),
    "DEFAULT_STYLE": ("chemanimate.style", "DEFAULT_STYLE"),
    "charge_label_text": ("chemanimate.style", "charge_label_text"),
    "THEMES": ("chemanimate.themes", "THEMES"),
    "list_themes": ("chemanimate.themes", "list_themes"),
    "style_from_theme": ("chemanimate.themes", "style_from_theme"),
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
    "CIELO_molecules": (
        "chemanimate.demos.cielo_new",
        "CIELO_molecules",
    ),
    "CIELOMolecules": (
        "chemanimate.demos.cielo_new",
        "CIELOMolecules",
    ),
    "MescalineMoleculeStylesDemo": (
        "chemanimate.demos.molecule_styles",
        "MescalineMoleculeStylesDemo",
    ),
    "SesquihydrateLattice": (
        "chemanimate.demos.sesquihydrate_lattice",
        "SesquihydrateLattice",
    ),
    "SlideLayoutDemo": (
        "chemanimate.demos.slide_layouts",
        "SlideLayoutDemo",
    ),
    "TitleContent": ("chemanimate.slides", "TitleContent"),
    "TwoContent": ("chemanimate.slides", "TwoContent"),
    "FullMedia": ("chemanimate.slides", "FullMedia"),
    "SlideScene": ("chemanimate.slides", "SlideScene"),
    "CieloFromWater": (
        "chemanimate.demos.cielo_from_water",
        "CieloFromWater",
    ),
    "chemistry_label": ("chemanimate.labels", "chemistry_label"),
}


def __getattr__(name: str):
    if name not in _LAZY:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = _LAZY[name]
    value = getattr(import_module(module_name), attribute)
    globals()[name] = value
    return value


__all__ = [
    "Molecule",
    "AtomStyle",
    "CPK_COLORS",
    "DEFAULT_STYLE",
    "charge_label_text",
    "MoleculeRenderStyle",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
    "IonicContact",
    "SaltUnit",
    "SaltLattice",
    "WaterMolecule",
    "HydrationShell",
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
    "TransitionMoleculeSpec",
    "compile_molecular_video",
    "compile_state_video",
    "segment_for_spec",
    "select_principal_species",
    "CIELO_molecules",
    "CIELOMolecules",
    "CieloFromWater",
    "MescalineMoleculeStylesDemo",
    "SesquihydrateLattice",
    "SlideLayoutDemo",
    "TitleContent",
    "TwoContent",
    "FullMedia",
    "SlideScene",
    "chemistry_label",
    "__version__",
]

__version__ = "0.1.0"
