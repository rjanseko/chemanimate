"""The Cielo narrative: styles, reaction network, and water-to-crystals."""

from importlib import import_module

from chemanimate.demos.cielo_chemistry import (
    MESCALINE_CITRATE_FORMULA,
    MESCALINE_CITRATE_TRANSITION_PATH,
    MESCALINE_SMILES,
    MESCALINIUM_SMILES,
    mescaline_citrate_network,
    mescaline_citrate_pathway,
)

_LAZY = {
    "CieloFromWater": ("chemanimate.demos.cielo", "CieloFromWater"),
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
