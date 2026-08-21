"""Dial-in: Mes(aq) ⇌ Mes(EA) and MesH⁺ contrast."""

from __future__ import annotations

from manim import FadeIn, FadeOut, Scene

from chemanimate.blocks.partition import mesh_stays_aqueous, partition_freebase
from chemanimate.solution import BiphasicLayers


class PartitionDemo(Scene):
    """Freebase partitions; protonated form does not."""

    def construct(self) -> None:
        jar = BiphasicLayers(width=3.4, height=3.5, organic_fraction=0.48)
        self.play(FadeIn(jar), run_time=0.7)
        partition_freebase(self, jar, n=5, clear_equation=True)
        mesh_stays_aqueous(self, jar, clear_equation=True)
        self.play(FadeOut(jar), run_time=0.5)
        self.wait(0.3)
