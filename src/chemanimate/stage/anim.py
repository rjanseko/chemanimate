"""Reusable animation helpers inspired by 3blue1brown Manim patterns.

Patterns adapted from https://github.com/3b1b/manim ``example_scenes.py``
(and the 3b1b/videos workflow) for Manim Community:

- **LaggedStart maps** — staggered FadeIn / moves instead of simultaneous dumps.
- **Camera focus** — save/restore the MovingCamera frame to zoom on a detail.
"""

from __future__ import annotations

from collections.abc import Callable

from manim import (
    Circumscribe,
    FadeIn,
    FadeOut,
    Flash,
    Indicate,
    LaggedStart,
    MovingCameraScene,
    Restore,
)


def fade_swap(old, new, *, run_time: float = 1.0, shift=None):
    """Cross-fade ``old`` out while ``new`` fades in (optionally shifted)."""
    if shift is not None:
        return (
            FadeOut(old, shift=shift, run_time=run_time),
            FadeIn(new, shift=-shift, run_time=run_time),
        )
    return FadeOut(old, run_time=run_time), FadeIn(new, run_time=run_time)


def lagged_fade_in(*mobjects, lag: float = 0.2, run_time: float = 0.8):
    return LaggedStart(
        *[FadeIn(m, scale=0.92) for m in mobjects],
        lag_ratio=lag,
        run_time=run_time,
    )


def lagged_map(anim_factory: Callable, mobjects, *, lag_ratio: float = 0.15, run_time: float = 1.0):
    """3b1b-style ``LaggedStartMap``: apply ``anim_factory(m)`` to each mobject."""
    return LaggedStart(
        *[anim_factory(m) for m in mobjects],
        lag_ratio=lag_ratio,
        run_time=run_time,
    )


def emphasize(target, *, color=None, scale: float = 1.25, flash: bool = False):
    """Attention animations for a mobject / VGroup."""
    anims = [
        Circumscribe(target, color=color, fade_out=True),
        Indicate(target, color=color, scale_factor=scale),
    ]
    if flash:
        anims.append(Flash(target, color=color, line_length=0.25, num_lines=12))
    return anims


def play_focus(scene: MovingCameraScene, target, *, scale: float = 0.4, run_time: float = 1.2):
    """Zoom the camera onto ``target``. Prefers a prior ``frame.save_state()``."""
    frame = scene.camera.frame
    scene.play(frame.animate.scale(scale).move_to(target), run_time=run_time)


def play_restore_focus(scene: MovingCameraScene, *, run_time: float = 1.0):
    scene.play(Restore(scene.camera.frame), run_time=run_time)
