"""Citrate hydrate lattice dial-in."""

from __future__ import annotations

from manim import DOWN, FadeIn, FadeOut, Indicate, ORANGE, Scene, Text, UP, VGroup

from chemanimate.ionic import HydrogenBond, IonicContact, WaterMolecule
from chemanimate.species import (
    MESCALINE_CITRATE_FORMULA,
    SesquihydratePair,
    dihydrogen_citrate,
    mescalinium,
)
from chemanimate.themes import style_from_theme


class CitrateHydrateDemo(Scene):
    """Sesquihydrate crystallize beat — lattice waters enter the ion pair."""

    def construct(self) -> None:
        title = Text("Mescaline citrate is hydrated", font_size=30)
        title.to_edge(UP)
        formula = Text(MESCALINE_CITRATE_FORMULA, font_size=26, color="#4FC3F7")
        formula.next_to(title, DOWN, buff=0.12)

        self.play(FadeIn(title), FadeIn(formula))

        style = style_from_theme("jmol", font_size=16)
        cat = mescalinium(target_span=2.3, caption="[MesH]⁺", style=style)
        an = dihydrogen_citrate(target_span=2.0, caption="H₂Cit⁻", style=style)
        cat.move_to([-2.4, 0.2, 0.0])
        an.move_to([2.2, 0.2, 0.0])
        contact = IonicContact(cat, an, color="#81D4FA")
        anhyd = Text("anhydrous ion pair", font_size=16, color=ORANGE)
        anhyd.next_to(formula, DOWN, buff=0.25)

        self.play(FadeIn(cat), FadeIn(an), FadeIn(contact), FadeIn(anhyd))
        self.wait(0.35)

        self.play(FadeOut(anhyd))
        waters = VGroup(WaterMolecule(scale=0.32), WaterMolecule(scale=0.32))
        waters[1].set_opacity(0.5)
        waters[0].move_to([0.0, 2.4, 0.0])
        waters[1].move_to([1.0, 2.3, 0.0])

        self.play(FadeIn(waters))
        self.play(
            waters[0].animate.move_to([0.0, 1.45, 0.0]),
            waters[1].animate.move_to([0.75, 1.25, 0.0]),
            run_time=1.2,
        )
        bonds = VGroup(
            HydrogenBond(waters[0], cat),
            HydrogenBond(waters[0], an),
            HydrogenBond(waters[1], an),
        )
        self.play(FadeIn(bonds))
        tag = Text("· 1½ H₂O", font_size=18, color="#4FC3F7")
        tag.next_to(waters, UP, buff=0.15)
        self.play(FadeIn(tag), Indicate(waters, color="#4FC3F7"))
        self.wait(0.45)

        self.play(
            FadeOut(cat),
            FadeOut(an),
            FadeOut(contact),
            FadeOut(waters),
            FadeOut(bonds),
            FadeOut(tag),
        )
        pair = SesquihydratePair(style=style)
        pair.scale(0.72).move_to([0.0, -0.35, 0.0])
        exact = Text(
            "2 formula units share 3 lattice waters",
            font_size=18,
            color="#4FC3F7",
        )
        exact.next_to(formula, DOWN, buff=0.2)
        self.play(FadeIn(exact), FadeIn(pair))
        self.play(Indicate(pair.waters, color="#4FC3F7", scale_factor=1.1))
        self.wait(1.0)
