"""Dial-in demos, mescaline process models, and narrative scenes."""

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
    "cactus_to_citrate_state_diagram": (
        "chemanimate.demos.cactus",
        "cactus_to_citrate_state_diagram",
    ),
    "cactus_to_citrate_video_plan": (
        "chemanimate.demos.cactus",
        "cactus_to_citrate_video_plan",
    ),
    "MESCALINE_CITRATE_FORMULA": (
        "chemanimate.demos.mescaline",
        "MESCALINE_CITRATE_FORMULA",
    ),
    "MESCALINE_SMILES": ("chemanimate.demos.mescaline", "MESCALINE_SMILES"),
    "MESCALINIUM_SMILES": ("chemanimate.demos.mescaline", "MESCALINIUM_SMILES"),
    "mescaline_citrate_basing": (
        "chemanimate.demos.mescaline",
        "mescaline_citrate_basing",
    ),
    "mescaline_citrate_state_diagram": (
        "chemanimate.demos.mescaline",
        "mescaline_citrate_state_diagram",
    ),
    "mescaline_citrate_video_plan": (
        "chemanimate.demos.mescaline",
        "mescaline_citrate_video_plan",
    ),
    "MixingBowlMagnifyDemo": (
        "chemanimate.demos.bowl_magnify",
        "MixingBowlMagnifyDemo",
    ),
    "CactusToCitrateCrystals": (
        "chemanimate.demos.cactus_to_citrate",
        "CactusToCitrateCrystals",
    ),
    "CieloFromWater": (
        "chemanimate.demos.cielo_from_water",
        "CieloFromWater",
    ),
    "CIELOMolecules": ("chemanimate.demos.cielo_new", "CIELOMolecules"),
    "CIELONew": ("chemanimate.demos.cielo_new", "CIELONew"),
    "CIELO_molecules": ("chemanimate.demos.cielo_new", "CIELO_molecules"),
    "CIELO_new": ("chemanimate.demos.cielo_new", "CIELO_new"),
    "CitrateSaltDemo": ("chemanimate.demos.citrate_salt", "CitrateSaltDemo"),
    "FreebaseDeprotonationDemo": (
        "chemanimate.demos.deprotonation",
        "FreebaseDeprotonationDemo",
    ),
    "CalciumHydroxideInWater": (
        "chemanimate.demos.dissolution",
        "CalciumHydroxideInWater",
    ),
    "LimeDissolutionDemo": (
        "chemanimate.demos.dissolution",
        "LimeDissolutionDemo",
    ),
    "PHMeterDemo": ("chemanimate.demos.meter", "PHMeterDemo"),
    "MescalineMoleculeStylesDemo": (
        "chemanimate.demos.molecule_styles",
        "MescalineMoleculeStylesDemo",
    ),
    "PartitionDemo": ("chemanimate.demos.partition", "PartitionDemo"),
    "MescalineCitrateBasingFlowchart": (
        "chemanimate.demos.process_graph",
        "MescalineCitrateBasingFlowchart",
    ),
    "ProcessStepCardDemo": (
        "chemanimate.demos.process_graph",
        "ProcessStepCardDemo",
    ),
    "ReclaimDemo": ("chemanimate.demos.reclaim", "ReclaimDemo"),
    "CitrateHydrateDemo": (
        "chemanimate.demos.sesquihydrate_lattice",
        "CitrateHydrateDemo",
    ),
    "SesquihydrateLattice": (
        "chemanimate.demos.sesquihydrate_lattice",
        "SesquihydrateLattice",
    ),
    "SlideLayoutDemo": ("chemanimate.demos.slide_layouts", "SlideLayoutDemo"),
    "SolubilityChartDemo": (
        "chemanimate.demos.solubility",
        "SolubilityChartDemo",
    ),
    "MescalineCitrateStateDiagram": (
        "chemanimate.demos.state_diagram",
        "MescalineCitrateStateDiagram",
    ),
    "VesselTransferDemo": ("chemanimate.demos.vessel", "VesselTransferDemo"),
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
    "CIELOMolecules",
    "CIELONew",
    "CIELO_molecules",
    "CIELO_new",
    "CactusToCitrateCrystals",
    "CalciumHydroxideInWater",
    "CieloFromWater",
    "CitrateHydrateDemo",
    "CitrateSaltDemo",
    "FreebaseDeprotonationDemo",
    "LimeDissolutionDemo",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_SMILES",
    "MESCALINIUM_SMILES",
    "MescalineCitrateBasingFlowchart",
    "MescalineCitrateStateDiagram",
    "MescalineMoleculeStylesDemo",
    "MixingBowlMagnifyDemo",
    "PHMeterDemo",
    "PartitionDemo",
    "ProcessStepCardDemo",
    "ReclaimDemo",
    "SesquihydrateLattice",
    "SlideLayoutDemo",
    "SolubilityChartDemo",
    "VesselTransferDemo",
    "cactus_to_citrate_state_diagram",
    "cactus_to_citrate_video_plan",
    "mescaline_citrate_basing",
    "mescaline_citrate_state_diagram",
    "mescaline_citrate_video_plan",
]
