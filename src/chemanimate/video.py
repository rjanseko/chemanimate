"""Video / Scene composition — outline-driven multi-scene videos.

Three layers: Props → Blocks → Video.

A :class:`VideoScene` (Manim) runs a :class:`Video`: for each :class:`Scene`,
call ``OutlineGuide.begin`` → ``scene.play`` → ``OutlineGuide.end`` with
returned debris.

Naming note: Manim’s base class is also called ``Scene``. Here ``Scene`` means
one chapter in a ``Video``; Manim’s runtime is imported as ``ManimScene``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from manim import MovingCameraScene, Mobject
from manim import Scene as ManimScene

from chemanimate.outline import Outline, OutlineGuide

PlayFn = Callable[[ManimScene, dict[str, Any]], "SceneResult"]


@dataclass
class SceneResult:
    """Debris cleared by ``OutlineGuide.end`` plus optional context updates."""

    debris: list = field(default_factory=list)
    ctx: dict[str, Any] = field(default_factory=dict)


@dataclass
class Scene:
    """One titled chapter in a :class:`Video`."""

    title: str
    play: PlayFn
    text_heavy: bool = False
    update_focus: bool = False  # last-frame thumbnails off by default


@dataclass
class Video:
    """Ordered scenes plus outline chrome."""

    title: str
    scenes: list[Scene]
    focus_factory: Callable[[], Mobject] | None = None
    capture_focus: bool = False


class VideoScene(MovingCameraScene):
    """Subclass sets ``video = Video(...)``; ``construct`` runs the outline loop."""

    video: Video

    def construct(self) -> None:
        video = self.video
        focus = video.focus_factory() if video.focus_factory is not None else None
        outline = Outline(
            *[s.title for s in video.scenes],
            title=video.title,
            focus=focus,
            layout="split" if focus is not None else "center",
        )
        guide = OutlineGuide(
            self,
            outline,
            focus_from_last=video.capture_focus,
        )
        ctx: dict[str, Any] = {}

        guide.introduce()
        for i, chapter in enumerate(video.scenes):
            guide.begin(i)
            result = chapter.play(self, ctx)
            if result.ctx:
                ctx.update(result.ctx)
            do_focus = chapter.update_focus and video.capture_focus
            guide.end(
                i,
                *result.debris,
                text_heavy=chapter.text_heavy,
                update_focus=do_focus,
            )
        guide.finish()
