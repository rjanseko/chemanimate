"""Composable videos (VideoScene subclasses)."""

from chemanimate.videos.cielo import CieloVideo
from chemanimate.videos.cielo_from_water import CieloFromWater
from chemanimate.videos.cielo_molecules import CIELOMolecules, CIELO_molecules
from chemanimate.videos.cielo_new import CIELONew, CIELO_new
from chemanimate.videos.example import ExampleVideo

# Legacy aliases
CieloProgram = CieloVideo
ExampleProgram = ExampleVideo

__all__ = [
    "ExampleVideo",
    "CieloVideo",
    "CieloFromWater",
    "CIELOMolecules",
    "CIELO_molecules",
    "CIELONew",
    "CIELO_new",
    "ExampleProgram",
    "CieloProgram",
]
