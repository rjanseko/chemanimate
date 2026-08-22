"""The Cielo narrative: reaction network and water-to-crystals."""

from importlib import import_module

from chemanimate.demos.cielo_chemistry import (
    MESCALINE_CITRATE_FORMULA,
    MESCALINE_CITRATE_TRANSITION_PATH,
    MESCALINE_SMILES,
    MESCALINIUM_SMILES,
    cielo_from_water_network,
    cielo_from_water_pathway,
    mescaline_citrate_network,
    mescaline_citrate_pathway,
)
from chemanimate.demos.cielo_fumarate_chemistry import (
    MESCALINE_FUMARATE_FORMULA,
    MESCALINE_FUMARATE_TRANSITION_PATH,
    cielo_fumarate_from_water_network,
    cielo_fumarate_from_water_pathway,
    mescaline_fumarate_network,
    mescaline_fumarate_pathway,
)

_LAZY = {
    "CieloFromWater": ("chemanimate.demos.cielo", "CieloFromWater"),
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
    "CieloFromWater",
    "CieloFumarateFromWater",
    "CieloFumarateRdkit",
    "MescalineFumarateCrystallize",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_FUMARATE_FORMULA",
    "MESCALINE_FUMARATE_TRANSITION_PATH",
    "MESCALINE_SMILES",
    "MESCALINIUM_SMILES",
    "cielo_from_water_network",
    "cielo_from_water_pathway",
    "cielo_fumarate_from_water_network",
    "cielo_fumarate_from_water_pathway",
    "mescaline_citrate_network",
    "mescaline_citrate_pathway",
    "mescaline_fumarate_network",
    "mescaline_fumarate_pathway",
]
