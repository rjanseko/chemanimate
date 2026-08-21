"""Reusable animation helpers inspired by 3blue1brown Manim patterns.

Patterns adapted from https://github.com/3b1b/manim ``example_scenes.py``
(and the 3b1b/videos workflow) for Manim Community:

- **LaggedStart maps** — staggered FadeIn / moves instead of simultaneous dumps.
- **Camera focus** — save/restore the MovingCamera frame to zoom on a detail.
- **Matching transforms** — prefer ``ReplacementTransform`` for rearrangements.
- **Region packing** — :func:`pack_points_in_region` used by ``VesselRegion``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

import numpy as np
from manim import (
    AnimationGroup,
    Circumscribe,
    FadeIn,
    FadeOut,
    Flash,
    Indicate,
    LaggedStart,
    MovingCameraScene,
    ReplacementTransform,
    Restore,
    VGroup,
)

RegionName = Literal["water", "aqueous", "organic", "etoac"]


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


def sync_blink(
    equation,
    *keys: str,
    target=None,
    color=None,
    scale: float = 1.2,
):
    """Blink equation fragments in lockstep with an optional molecule target."""
    from manim import YELLOW

    c = YELLOW if color is None else color
    anims = list(equation.flash_anims(*keys, color=c))
    if target is not None:
        anims.append(Indicate(target, color=c, scale_factor=scale))
    return anims


def sync_unblink(equation, *keys: str):
    """Restore equation keys after :func:`sync_blink`."""
    return list(equation.unflash_anims(*keys))


def transform_pair(a_from, a_to, b_from, b_to):
    return [
        ReplacementTransform(a_from, a_to),
        ReplacementTransform(b_from, b_to),
    ]


def clear_group(*mobjects, shift=None, run_time: float = 0.7):
    group = VGroup(*mobjects)
    if shift is not None:
        return FadeOut(group, shift=shift, run_time=run_time)
    return FadeOut(group, run_time=run_time)


# ---------------------------------------------------------------------------
# Region packing (VesselRegion)
# ---------------------------------------------------------------------------


def _region_mobject(container, region: RegionName):
    key = region.lower()
    if key in ("water", "aqueous"):
        return container.water
    if key in ("organic", "etoac"):
        return getattr(container, "organic", None) or container.etoac
    raise ValueError(f"Unknown region {region!r}; use water/aqueous or organic/etoac")


def pack_points_in_region(
    region_mob,
    n: int,
    *,
    margin: float = 0.22,
    seed: int | None = 7,
) -> list[np.ndarray]:
    """Return ``n`` points packed inside a rectangular region (row-major grid)."""
    if n <= 0:
        return []
    rng = np.random.default_rng(seed)
    width = max(float(region_mob.width) - 2 * margin, 0.15)
    height = max(float(region_mob.height) - 2 * margin, 0.08)
    center = np.array(region_mob.get_center(), dtype=float)

    cols = max(1, int(np.ceil(np.sqrt(n * width / max(height, 0.1)))))
    rows = int(np.ceil(n / cols))
    jitter_amp = 0.04 * max(0.0, 1.0 - (n - 1) / 12.0)
    points: list[np.ndarray] = []
    for i in range(n):
        r, c = divmod(i, cols)
        row_count = min(cols, n - r * cols)
        x = ((c + 0.5) / row_count - 0.5) * width if row_count else 0.0
        y = (0.5 - (r + 0.5) / rows) * height
        if seed is not None and jitter_amp > 0:
            jitter = rng.uniform(-jitter_amp, jitter_amp, size=2)
        else:
            jitter = np.zeros(2)
        points.append(center + np.array([x + jitter[0], y + jitter[1], 0.0]))
    return points


# ---------------------------------------------------------------------------
# Camera focus (MovingCameraScene)
# ---------------------------------------------------------------------------


def play_focus(scene: MovingCameraScene, target, *, scale: float = 0.4, run_time: float = 1.2):
    """Zoom the camera onto ``target``. Prefers a prior ``frame.save_state()``."""
    frame = scene.camera.frame
    scene.play(frame.animate.scale(scale).move_to(target), run_time=run_time)


def play_restore_focus(scene: MovingCameraScene, *, run_time: float = 1.0):
    scene.play(Restore(scene.camera.frame), run_time=run_time)


# ---------------------------------------------------------------------------
# Ionic dissociation
# ---------------------------------------------------------------------------


def dissociate_to_ions(solid, *ions, lag_ratio: float = 0.2, run_time: float = 1.4):
    """Fade the solid out while ions bloom into place (schematic dissolution)."""
    ion_group = VGroup(*ions)
    return AnimationGroup(
        FadeOut(solid, scale=0.6),
        LaggedStart(
            *[FadeIn(ion, scale=0.75) for ion in ion_group],
            lag_ratio=lag_ratio,
        ),
        run_time=run_time,
    )
