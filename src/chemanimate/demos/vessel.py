"""VesselRegion admit / transfer dial-in."""

from __future__ import annotations

from manim import DOWN, FadeIn, FadeOut, Scene, UP

from chemanimate.stage.container import VesselRegion
from chemanimate.stage.solution import BiphasicLayers
from chemanimate.demos.mescaline import mescaline
from chemanimate.molecule.themes import style_from_theme


class VesselTransferDemo(Scene):
    """Biphasic jar: admit into aqueous, then transfer to organic."""

    def construct(self) -> None:
        jar = BiphasicLayers(width=3.2, height=3.4, organic_fraction=0.45)
        jar.shift(DOWN * 0.15)
        style = style_from_theme("wombat256", font_size=14)

        def factory():
            return mescaline(target_span=1.1, caption=None, style=style)

        aq = VesselRegion(jar, "water", margin=0.18)
        org = VesselRegion(jar, "organic", margin=0.18)

        hero = factory()
        hero.move_to(jar.get_top() + UP * 0.55)
        self.play(FadeIn(jar), FadeIn(hero), run_time=0.8)

        batch, anim = aq.admit_from(hero, factory, n=5, spawn_scale=0.35, run_time=1.5)
        self.add(batch)
        self.play(FadeOut(hero), anim, run_time=1.5)
        self.wait(0.35)

        self.play(aq.transfer_to(org, path_arc=0.4, run_time=1.8), run_time=1.8)
        self.wait(0.7)
