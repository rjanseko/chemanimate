"""Mixing bowl + magnify callout dial-in."""

from __future__ import annotations

from manim import DOWN, FadeIn, LEFT, RIGHT, UP, MovingCameraScene, VGroup

from chemanimate.anim import dissociate_to_ions, sync_blink, sync_unblink
from chemanimate.solution import MagnifyCallout, MixingBowl, ion_glyph
from chemanimate.demos.species import calcium_hydroxide_chip
from chemanimate.textui import ChemEquation


class MixingBowlMagnifyDemo(MovingCameraScene):
    """Bowl far right + magnify on the right; lime dissoc in the lens."""

    def construct(self) -> None:
        bowl = MixingBowl(width=2.4, height=1.7)
        bowl.to_edge(RIGHT, buff=0.25).shift(DOWN * 0.35)

        lens = MagnifyCallout(radius=1.45)
        lens.next_to(bowl, LEFT, buff=0.55).shift(UP * 0.35)
        lens.link_to(bowl.water.get_center() + UP * 0.15)

        chip = calcium_hydroxide_chip(font_size=22)
        chip.move_to(lens.center_point)
        lens.set_content(chip)

        eq = ChemEquation(
            ("solid", r"\mathrm{Ca(OH)_2(s)}"),
            ("arrow", r"\xrightarrow{\mathrm{H_2O}}"),
            ("ca", r"\mathrm{Ca}^{2+}"),
            ("plus", r"+"),
            ("oh", r"2\,\mathrm{OH}^-"),
            font_size=32,
        )
        eq.to_edge(DOWN, buff=0.95)

        self.play(FadeIn(bowl), FadeIn(lens), run_time=0.9)
        eq.snap_on(self)
        self.play(*sync_blink(eq, "solid", target=chip, color="#FFB74D"), run_time=0.7)
        self.play(*sync_unblink(eq, "solid"), run_time=0.3)

        ca = ion_glyph("Ca²⁺", color="#FFB74D", radius=0.28, font_size=14, caption="Ca²⁺")
        oh1 = ion_glyph("OH⁻", color="#4FC3F7", radius=0.24, font_size=12, caption="OH⁻")
        oh2 = ion_glyph("OH⁻", color="#4FC3F7", radius=0.24, font_size=12, caption="OH⁻")
        ca.move_to(lens.center_point + LEFT * 0.55)
        oh1.move_to(lens.center_point + RIGHT * 0.15 + UP * 0.35)
        oh2.move_to(lens.center_point + RIGHT * 0.55 + DOWN * 0.2)
        ions = VGroup(ca, oh1, oh2)

        self.play(dissociate_to_ions(chip, *ions, run_time=1.2), run_time=1.25)
        lens.set_content(*ions)
        self.play(*sync_blink(eq, "ca", "oh", target=ions, color="#4FC3F7"), run_time=0.7)
        self.play(*sync_unblink(eq, "ca", "oh"), run_time=0.3)
        self.wait(0.7)
