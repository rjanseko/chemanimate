"""RDKit molecule rendering, atom styles, and schematic ionic cartoons.

Manim-free style/layout helpers import immediately. Drawing types load lazily
so chemistry models can be used when Manim is unavailable.
"""

from importlib import import_module

from chemanimate.molecule.styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)

_LAZY = {
    "AtomStyle": ("chemanimate.molecule.atom_style", "AtomStyle"),
    "CPK_COLORS": ("chemanimate.molecule.atom_style", "CPK_COLORS"),
    "DEFAULT_STYLE": ("chemanimate.molecule.atom_style", "DEFAULT_STYLE"),
    "charge_label_text": ("chemanimate.molecule.atom_style", "charge_label_text"),
    "HydrationShell": ("chemanimate.molecule.ionic", "HydrationShell"),
    "IonicContact": ("chemanimate.molecule.ionic", "IonicContact"),
    "SaltLattice": ("chemanimate.molecule.ionic", "SaltLattice"),
    "SaltUnit": ("chemanimate.molecule.ionic", "SaltUnit"),
    "WaterMolecule": ("chemanimate.molecule.ionic", "WaterMolecule"),
    "chemistry_label": ("chemanimate.molecule.labels", "chemistry_label"),
    "formula_to_tex": ("chemanimate.molecule.labels", "formula_to_tex"),
    "Molecule": ("chemanimate.molecule.render", "Molecule"),
    "THEMES": ("chemanimate.molecule.themes", "THEMES"),
    "list_themes": ("chemanimate.molecule.themes", "list_themes"),
    "style_from_theme": ("chemanimate.molecule.themes", "style_from_theme"),
}


def __getattr__(name: str):
    if name not in _LAZY:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = _LAZY[name]
    value = getattr(import_module(module_name), attribute)
    globals()[name] = value
    return value


__all__ = [
    "AtomStyle",
    "CPK_COLORS",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "DEFAULT_STYLE",
    "HydrationShell",
    "IonicContact",
    "Molecule",
    "MoleculeRenderStyle",
    "SaltLattice",
    "SaltUnit",
    "THEMES",
    "WaterMolecule",
    "charge_label_text",
    "chemistry_label",
    "formula_to_tex",
    "list_molecule_render_styles",
    "list_themes",
    "resolve_molecule_render_style",
    "style_from_theme",
]
