"""Composable videos (VideoScene subclasses)."""

from chemanimate.videos.cielo import CieloVideo
from chemanimate.videos.example import ExampleVideo

# Legacy aliases
CieloProgram = CieloVideo
ExampleProgram = ExampleVideo

__all__ = [
    "ExampleVideo",
    "CieloVideo",
    "ExampleProgram",
    "CieloProgram",
]
