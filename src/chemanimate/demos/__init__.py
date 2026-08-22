"""Example narratives, mescaline chemistry, and shared demo utils."""

from importlib import import_module

_LAZY = {
    "CACTUS_TO_CRYSTALS_ACTS": (
        "chemanimate.demos.cactus",
        "CACTUS_TO_CRYSTALS_ACTS",
    ),
    "CACTUS_TO_CRYSTALS_TRANSITION_PATH": (
        "chemanimate.demos.cactus",
        "CACTUS_TO_CRYSTALS_TRANSITION_PATH",
    ),
    "cactus_to_citrate_network": (
        "chemanimate.demos.cactus",
        "cactus_to_citrate_network",
    ),
    "cactus_to_citrate_pathway": (
        "chemanimate.demos.cactus",
        "cactus_to_citrate_pathway",
    ),
    "MESCALINE_CITRATE_FORMULA": (
        "chemanimate.demos.mescaline",
        "MESCALINE_CITRATE_FORMULA",
    ),
    "MESCALINE_SMILES": ("chemanimate.demos.mescaline", "MESCALINE_SMILES"),
    "MESCALINIUM_SMILES": ("chemanimate.demos.mescaline", "MESCALINIUM_SMILES"),
    "mescaline_citrate_pathway": (
        "chemanimate.demos.mescaline",
        "mescaline_citrate_pathway",
    ),
    "mescaline_citrate_network": (
        "chemanimate.demos.mescaline",
        "mescaline_citrate_network",
    ),
    "CieloFromWater": (
        "chemanimate.demos.cielo_from_water",
        "CieloFromWater",
    ),
    "MoleculeStylesScene": (
        "chemanimate.demos.molecule_styles",
        "MoleculeStylesScene",
    ),
    "MescalineReactionNetwork": (
        "chemanimate.demos.state_diagram",
        "MescalineReactionNetwork",
    ),
    "SesquihydrateLattice": (
        "chemanimate.demos.sesquihydrate_lattice",
        "SesquihydrateLattice",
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
    "CACTUS_TO_CRYSTALS_ACTS",
    "CACTUS_TO_CRYSTALS_TRANSITION_PATH",
    "CieloFromWater",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_SMILES",
    "MESCALINIUM_SMILES",
    "MescalineReactionNetwork",
    "MoleculeStylesScene",
    "SesquihydrateLattice",
    "cactus_to_citrate_pathway",
    "cactus_to_citrate_network",
    "mescaline_citrate_pathway",
    "mescaline_citrate_network",
]
