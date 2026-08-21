"""Composable videos (VideoScene subclasses)."""

from chemanimate.videos.cielo import CieloVideo
from chemanimate.videos.cielo_new import CIELONew, CIELO_new
from chemanimate.videos.example import ExampleVideo

# Legacy aliases
CieloProgram = CieloVideo
ExampleProgram = ExampleVideo

__all__ = [
    "ExampleVideo",
    "CieloVideo",
    "CIELONew",
    "CIELO_new",
    "ExampleProgram",
    "CieloProgram",
]
