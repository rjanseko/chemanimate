"""Vessel regions — tracked occupancy with redistribute + resize.

A container abstraction is useful whenever molecules accumulate in a phase
(aqueous layer, EtOAc extract, beaker). Without tracking, later admits overlap
earlier ones. :class:`VesselRegion` owns the packing math so scenes stay thin.

Replaces the former ``saturation.SaturationContainer``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
from manim import Animation, AnimationGroup, VGroup

from chemanimate.stage.anim import RegionName, _region_mobject, pack_points_in_region


def region_cell_height(
    region_mob,
    n: int,
    *,
    margin: float = 0.22,
    fill: float = 0.7,
) -> float:
    """Absolute molecule height that fits ``n`` items in ``region_mob``."""
    if n <= 0:
        return 0.5
    width = max(float(region_mob.width) - 2 * margin, 0.15)
    height = max(float(region_mob.height) - 2 * margin, 0.08)
    cols = max(1, int(np.ceil(np.sqrt(n * width / max(height, 0.1)))))
    rows = int(np.ceil(n / cols))
    cell_w = width / cols
    cell_h = height / rows
    return float(min(cell_w, cell_h) * fill)


class VesselRegion:
    """One named phase inside a vessel (water / organic / custom rect).

    Example::

        aq = VesselRegion(jar, "water")
        org = VesselRegion(jar, "organic")
        batch, anim = aq.admit_from(hero, factory, n=6)
        scene.add(batch)
        scene.play(anim)
        scene.play(aq.transfer_to(org))
    """

    def __init__(
        self,
        vessel,
        region: RegionName = "water",
        *,
        margin: float = 0.2,
        fill: float = 0.68,
        seed: int | None = 7,
    ) -> None:
        self.vessel = vessel
        self.region_name = region
        self.margin = margin
        self.fill = fill
        self.seed = seed
        self.occupants: list = []

    @property
    def region(self):
        return _region_mobject(self.vessel, self.region_name)

    def __len__(self) -> int:
        return len(self.occupants)

    def as_group(self) -> VGroup:
        return VGroup(*self.occupants) if self.occupants else VGroup()

    def layout(self, n: int | None = None) -> tuple[list[np.ndarray], float]:
        count = len(self.occupants) if n is None else n
        points = pack_points_in_region(
            self.region, count, margin=self.margin, seed=self.seed
        )
        height = region_cell_height(
            self.region, count, margin=self.margin, fill=self.fill
        )
        return points, height

    def release(self, molecules: Sequence | VGroup | None = None) -> list:
        if molecules is None:
            removed = list(self.occupants)
            self.occupants.clear()
            return removed
        removed = []
        for m in list(molecules):
            if m in self.occupants:
                self.occupants.remove(m)
                removed.append(m)
        return removed

    def redistribute(
        self, *, path_arc: float = 0.0, run_time: float = 1.0
    ) -> Animation:
        if not self.occupants:
            return AnimationGroup()
        points, height = self.layout()
        anims = []
        for mol, target in zip(self.occupants, points):
            mover = mol.animate(path_arc=path_arc) if path_arc else mol.animate
            anims.append(mover.set_height(height).move_to(target))
        return AnimationGroup(*anims, run_time=run_time)

    def receive(
        self,
        newcomers: Sequence | VGroup,
        *,
        path_arc: float = 0.3,
        run_time: float = 1.4,
    ) -> Animation:
        for m in newcomers:
            if m not in self.occupants:
                self.occupants.append(m)
        return self.redistribute(path_arc=path_arc, run_time=run_time)

    def transfer_to(
        self,
        other: VesselRegion,
        molecules: Sequence | VGroup | None = None,
        *,
        path_arc: float = 0.35,
        run_time: float = 1.6,
    ) -> Animation:
        moving = self.release(molecules)
        return other.receive(moving, path_arc=path_arc, run_time=run_time)

    def admit_from(
        self,
        source,
        factory: Callable[[], object],
        n: int,
        *,
        spawn_scale: float = 0.4,
        path_arc: float = 0.25,
        run_time: float = 1.4,
    ) -> tuple[VGroup, Animation]:
        origin = np.array(source.get_center(), dtype=float)
        newcomers = VGroup()
        for _ in range(n):
            mol = factory()
            mol.scale(spawn_scale)
            mol.move_to(origin)
            newcomers.add(mol)
            self.occupants.append(mol)
        return newcomers, self.redistribute(path_arc=path_arc, run_time=run_time)
