"""Backward-compatible aliases for the Video / Scene model.

Prefer ``chemanimate.video`` (``Video``, ``Scene``, ``VideoScene``).
"""

from __future__ import annotations

from chemanimate.video import Scene as Scene
from chemanimate.video import SceneResult as SceneResult
from chemanimate.video import Video as Video
from chemanimate.video import VideoScene as VideoScene

# Legacy names
Section = Scene
SectionResult = SceneResult
Program = Video
ProgramScene = VideoScene

__all__ = [
    "Video",
    "Scene",
    "SceneResult",
    "VideoScene",
    "Program",
    "Section",
    "SectionResult",
    "ProgramScene",
]
