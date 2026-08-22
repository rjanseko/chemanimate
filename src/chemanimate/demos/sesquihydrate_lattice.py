"""Mescalinium and hydrogen citrate pack with 1.5 water into a schematic lattice.

The scene is stoichiometry, not a solved crystal structure: one ``MesH+`` and
one ``H2Cit-`` crystallize with 1.5 water per formula unit, so two salt pairs
share three lattice waters.

Render::

    manim -pql src/chemanimate/demos/sesquihydrate_lattice.py SesquihydrateLattice
    manim -pqh src/chemanimate/demos/sesquihydrate_lattice.py SesquihydrateLattice
"""

from __future__ import annotations

from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    Indicate,
    Create,
    LaggedStart,
    RIGHT,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    YELLOW,
)

from chemanimate.models import Molecule, chemistry_label
from chemanimate.styles import PRESENTATION_PALETTE as PALETTE
from chemanimate.demos.mescaline import DIHYDROGEN_CITRATE_SMILES, MESCALINIUM_SMILES
from chemanimate.demos.util import (
    WaterGlyph,
    cell_outline,
    contact as _contact,
    hbond as _hbond,
    ion_pair,
    repeat_cell,
)


class SesquihydrateLattice(Scene):
    """MesH+ and H2Cit- combine with 1.5 H2O per salt and pack into a lattice."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        self.caption = Text("", font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.2)

        title = Text("Monomescaline citrate sesquihydrate", font_size=28, color=PALETTE.ink)
        subtitle = Text(
            "Schematic packing  ·  not a solved crystal structure",
            font_size=16,
            color=PALETTE.muted,
        )
        self.heading = VGroup(title, subtitle).arrange(DOWN, buff=0.08).to_edge(UP, buff=0.16)
        self.ratio = chemistry_label("MesH+ + H2Cit- + 1.5 H2O", font_size=30)
        self.ratio.next_to(self.heading, DOWN, buff=0.18)
        self.add(self.caption)

        self._introduce_ions()
        self.wait(0.35)
        self._bring_water()
        self.wait(0.35)
        self._integer_repeat()
        self.wait(0.35)
        self._grow_lattice()
        self.wait(1.2)

    def _say(self, text: str) -> None:
        target = Text(text, font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.2)
        if target.width > 12.4:
            target.scale_to_fit_width(12.4)
        self.play(Transform(self.caption, target), run_time=0.28)

    def _set_ratio(self, formula: str) -> None:
        target = chemistry_label(formula, font_size=30)
        target.next_to(self.heading, DOWN, buff=0.18)
        self.play(Transform(self.ratio, target), run_time=0.4)

    def _introduce_ions(self) -> None:
        self.cation = Molecule(MESCALINIUM_SMILES, target_span=2.35)
        self.anion = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=2.2)
        self.cation.move_to([-5.6, 0.05, 0])
        self.anion.move_to([5.6, 0.05, 0])
        self.play(FadeIn(self.heading), FadeIn(self.ratio), run_time=0.4)
        self._say("One mescalinium cation and one hydrogen-citrate anion")
        self.play(
            self.cation.animate.move_to([-2.35, 0.2, 0]),
            self.anion.animate.move_to([2.15, 0.2, 0]),
            run_time=1.05,
        )
        cat_tag = chemistry_label("MesH+", font_size=32).next_to(self.cation, DOWN, buff=0.18)
        an_tag = chemistry_label("H2Cit-", font_size=32).next_to(self.anion, DOWN, buff=0.18)
        self.contact = _contact(self.cation, self.anion)
        nitrogen = self.cation.atoms_by_symbol("N")
        carboxylate = self.anion.charged_atoms()
        self.play(FadeIn(cat_tag), FadeIn(an_tag), FadeIn(self.contact), run_time=0.4)
        self.play(
            Indicate(nitrogen if len(nitrogen) else self.cation, color=YELLOW),
            Indicate(carboxylate if len(carboxylate) else self.anion, color=PALETTE.anion),
            run_time=0.55,
        )
        self.ion_tags = VGroup(cat_tag, an_tag)

    def _bring_water(self) -> None:
        full = WaterGlyph(scale=0.34)
        half = WaterGlyph(scale=0.34, opacity=0.45)
        full.move_to([-0.35, 2.55, 0])
        half.move_to([0.85, 2.45, 0])
        half_mark = Text("½", font_size=22, color=PALETTE.aqua).next_to(half, RIGHT, buff=0.08)
        self.play(FadeOut(self.ion_tags), run_time=0.25)
        self._say("Sesquihydrate means one-and-a-half waters per formula unit")
        self.play(FadeIn(full), FadeIn(half), FadeIn(half_mark), run_time=0.4)
        self.play(
            full.animate.move_to([0.0, 1.42, 0]),
            half.animate.move_to([0.78, 1.18, 0]),
            half_mark.animate.move_to([1.35, 1.18, 0]),
            run_time=1.05,
        )
        self.waters = VGroup(full, half)
        self.half_mark = half_mark
        self.hbonds = VGroup(
            _hbond(full, self.cation),
            _hbond(full, self.anion),
            _hbond(half, self.anion),
        )
        sesqui = Text("1½ H₂O", font_size=22, color=PALETTE.aqua)
        sesqui.next_to(self.waters, UP, buff=0.12)
        self.play(FadeIn(self.hbonds), FadeIn(sesqui), run_time=0.4)
        self.play(Indicate(self.waters, color=PALETTE.aqua, scale_factor=1.08), run_time=0.55)
        self.sesqui_tag = sesqui

    def _integer_repeat(self) -> None:
        self._say("A lattice repeat needs integer occupancy: 2 × 1.5 = 3 waters")
        self._set_ratio("2 MesH+ + 2 H2Cit- + 3 H2O")
        partner = ion_pair(mes_span=2.05, cit_span=1.95, separation=3.35)
        partner.move_to([8.6, -0.2, 0])
        third = WaterGlyph(scale=0.34)
        third.move_to([0.88, 2.35, 0])
        self.add(partner)
        self.play(
            FadeOut(self.hbonds),
            FadeOut(self.contact),
            FadeOut(self.sesqui_tag),
            FadeOut(self.half_mark),
            self.cation.animate.move_to([-4.55, -0.2, 0]).scale(0.82),
            self.anion.animate.move_to([-2.05, -0.2, 0]).scale(0.82),
            partner.animate.move_to([3.35, -0.2, 0]).scale(0.82),
            run_time=0.95,
        )
        left_contact = _contact(self.cation, self.anion)
        self.play(FadeIn(left_contact), run_time=0.3)
        self.add(third)
        self.play(
            self.waters[0].animate.move_to([0.0, 1.12, 0]),
            self.waters[1].animate.move_to([-0.88, 0.78, 0]).set_opacity(1.0),
            third.animate.move_to([0.88, 0.78, 0]),
            run_time=0.9,
        )
        self.waters.add(third)
        self.hbonds = VGroup(
            _hbond(self.waters[0], self.cation),
            _hbond(self.waters[0], partner.anion),
            _hbond(self.waters[1], self.anion),
            _hbond(self.waters[2], partner.cation),
        )
        self.play(FadeIn(self.hbonds), run_time=0.35)
        self.play(Indicate(self.waters, color=PALETTE.aqua, scale_factor=1.08), run_time=0.55)
        self.unit = VGroup(
            self.cation,
            self.anion,
            left_contact,
            partner,
            self.waters,
            self.hbonds,
        )
        outline = cell_outline(self.unit)
        cell_label = Text("repeat unit", font_size=16, color=PALETTE.active)
        cell_label.next_to(outline, DOWN, buff=0.08)
        self.play(FadeIn(outline), FadeIn(cell_label), run_time=0.4)
        self.outline = outline
        self.cell_label = cell_label

    def _grow_lattice(self) -> None:
        self.play(
            FadeOut(self.cell_label),
            FadeOut(self.outline),
            FadeOut(self.ratio),
            run_time=0.3,
        )
        self._say("Repeat units tile into a schematic sesquihydrate lattice")
        seed = repeat_cell()
        seed.move_to(self.unit.get_center())
        self.play(FadeOut(self.unit), FadeIn(seed), run_time=0.45)
        self.play(seed.animate.scale(0.44).move_to([-2.35, 0.42, 0]), run_time=0.7)

        slots = ((-2.35, 0.42), (2.35, 0.42), (-2.35, -1.18), (2.35, -1.18))
        cells = VGroup(seed)
        newcomers = VGroup()
        for x, y in slots[1:]:
            copy = repeat_cell().scale(0.44).move_to([x, y, 0])
            newcomers.add(copy)
            cells.add(copy)
        self.play(LaggedStart(*[FadeIn(cell, shift=DOWN * 0.18) for cell in newcomers], lag_ratio=0.16), run_time=1.05)
        frames = VGroup(*[cell_outline(cell, shear=0.10) for cell in cells])
        formula = chemistry_label("(MesH)H2Cit * 1.5 H2O", font_size=34)
        formula.next_to(cells, DOWN, buff=0.18)
        legend = VGroup(
            Text("MesH⁺", font_size=16, color=PALETTE.cation),
            Text("H₂Cit⁻", font_size=16, color=PALETTE.anion),
            Text("H₂O", font_size=16, color=PALETTE.aqua),
        ).arrange(RIGHT, buff=0.45)
        legend.next_to(formula, DOWN, buff=0.10)
        self.play(
            LaggedStart(*[Create(frame) for frame in frames], lag_ratio=0.08),
            FadeIn(formula),
            FadeIn(legend),
            run_time=0.7,
        )
        self.play(Indicate(VGroup(*(cell.waters for cell in cells)), color=PALETTE.aqua), run_time=0.7)
        self._say("End state: mescalinium, hydrogen citrate, and water in a 1 : 1 : 1.5 lattice")


__all__ = [
    "SesquihydrateLattice",
]
