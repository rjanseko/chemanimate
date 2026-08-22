"""Drawing types: molecules, equations, network graphs, and pathway playback.

Manim mobjects load lazily so :mod:`chemanimate.drawing.layout` stays
importable without Manim.
"""

from importlib import import_module

_LAZY = {
    "ChemicalEquation": ("chemanimate.drawing.equation", "ChemicalEquation"),
    "chem_tex_template": ("chemanimate.drawing.equation", "chem_tex_template"),
    "chemistry_label": ("chemanimate.drawing.equation", "chemistry_label"),
    "circular_layout": ("chemanimate.drawing.layout", "circular_layout"),
    "process_layout": ("chemanimate.drawing.layout", "process_layout"),
    "Molecule": ("chemanimate.drawing.molecule", "Molecule"),
    "draw_ionic_contact": ("chemanimate.drawing.molecule", "draw_ionic_contact"),
    "ionic_contacts": ("chemanimate.drawing.molecule", "ionic_contacts"),
    "ReactionNetworkMobject": ("chemanimate.drawing.network", "ReactionNetworkMobject"),
    "PathwayBeat": ("chemanimate.models.state", "PathwayBeat"),
    "PathwayOverlay": ("chemanimate.drawing.playback", "PathwayOverlay"),
    "PathwayPlayer": ("chemanimate.drawing.playback", "PathwayPlayer"),
    "TransformMatchingAtoms": ("chemanimate.drawing.step", "TransformMatchingAtoms"),
    "electron_arrows": ("chemanimate.drawing.step", "electron_arrows"),
    "mapped_morph": ("chemanimate.drawing.step", "mapped_morph"),
    "step_animations": ("chemanimate.drawing.step", "step_animations"),
}


def __getattr__(name: str):
    if name not in _LAZY:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = _LAZY[name]
    value = getattr(import_module(module_name), attribute)
    globals()[name] = value
    return value


__all__ = [
    "ChemicalEquation",
    "circular_layout",
    "draw_ionic_contact",
    "ionic_contacts",
    "Molecule",
    "PathwayBeat",
    "PathwayOverlay",
    "PathwayPlayer",
    "process_layout",
    "ReactionNetworkMobject",
    "chem_tex_template",
    "chemistry_label",
    "TransformMatchingAtoms",
    "electron_arrows",
    "mapped_morph",
    "step_animations",
]
