"""The Cielo narrative: styles, reaction network, and water-to-crystals."""

from importlib import import_module

_LAZY = {
    "CieloFromWater": ("chemanimate.demos.cielo", "CieloFromWater"),
    "MESCALINE_CITRATE_FORMULA": (
        "chemanimate.demos.cielo",
        "MESCALINE_CITRATE_FORMULA",
    ),
    "MESCALINE_CITRATE_TRANSITION_PATH": (
        "chemanimate.demos.cielo",
        "MESCALINE_CITRATE_TRANSITION_PATH",
    ),
    "MESCALINE_SMILES": ("chemanimate.demos.cielo", "MESCALINE_SMILES"),
    "MESCALINIUM_SMILES": ("chemanimate.demos.cielo", "MESCALINIUM_SMILES"),
    "mescaline_citrate_network": (
        "chemanimate.demos.cielo",
        "mescaline_citrate_network",
    ),
    "mescaline_citrate_pathway": (
        "chemanimate.demos.cielo",
        "mescaline_citrate_pathway",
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
    "CieloFromWater",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_SMILES",
    "MESCALINIUM_SMILES",
    "mescaline_citrate_network",
    "mescaline_citrate_pathway",
]
