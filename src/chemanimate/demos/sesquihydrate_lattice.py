"""Mescalinium and hydrogen citrate pack with 1.5 water into a schematic lattice.

The scene is stoichiometry, not a solved crystal structure: one ``MesH+`` and
one ``H2Cit-`` crystallize with 1.5 water per formula unit, so two salt pairs
share three lattice waters.

Render::

    manim -pql src/chemanimate/scenes.py SesquihydrateLattice
    manim -pqh src/chemanimate/scenes.py SesquihydrateLattice
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    DashedLine,
    FadeIn,
    FadeOut,
    Indicate,
    Create,
    LaggedStart,
    Polygon,
    RIGHT,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    Circle,
    Line,
    YELLOW,
)

from chemanimate.stage.canvas import ACTIVE, ANION, CANVAS, CATION, CONTACT, FRAME, INK, MUTED, WATER
from chemanimate.molecule.labels import chemistry_label
from chemanimate.molecule import Molecule
from chemanimate.demos.mescaline import DIHYDROGEN_CITRATE_SMILES, MESCALINIUM_SMILES


class WaterGlyph(VGroup):
    """Compact H–O–H cartoon used as lattice water of crystallization."""

    def __init__(self, *, scale: float = 0.32, opacity: float = 1.0, **kwargs) -> None:
        super().__init__(**kwargs)
        oxygen = Circle(
            radius=0.22,
            color="#FF3030",
            fill_color="#FF3030",
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        hydrogen = Circle(
            radius=0.12,
            color="#F6F3E8",
            fill_color="#F6F3E8",
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        theta = np.deg2rad(52.25)
        bond = 0.38
        h1 = hydrogen.copy().move_to([-bond * np.sin(theta), bond * np.cos(theta), 0])
        h2 = hydrogen.copy().move_to([bond * np.sin(theta), bond * np.cos(theta), 0])
        body = VGroup(
            Line(oxygen.get_center(), h1.get_center(), color="#F6F3E8", stroke_width=2.0),
            Line(oxygen.get_center(), h2.get_center(), color="#F6F3E8", stroke_width=2.0),
            h1,
            h2,
            oxygen,
        )
        body.scale(scale / 0.35)
        self.oxygen = oxygen
        self.add(body)
        self.set_opacity(opacity)


def _contact(left, right, color: str = CONTACT) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=2.0,
        dash_length=0.12,
    )


def _hbond(left, right, color: str = WATER) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=1.8,
        dash_length=0.08,
    )


def ion_pair(*, mes_span: float, cit_span: float, separation: float) -> VGroup:
    cation = Molecule(MESCALINIUM_SMILES, target_span=mes_span)
    anion = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=cit_span)
    cation.move_to([-separation / 2, 0, 0])
    anion.move_to([separation / 2, 0, 0])
    pair = VGroup(cation, anion, _contact(cation, anion))
    pair.cation = cation
    pair.anion = anion
    return pair


def cell_outline(mobject, *, shear: float = 0.16) -> Polygon:
    width = mobject.width + 0.28
    height = mobject.height + 0.22
    outline = Polygon(
        [-width / 2 + shear, height / 2, 0],
        [width / 2 + shear, height / 2, 0],
        [width / 2 - shear, -height / 2, 0],
        [-width / 2 - shear, -height / 2, 0],
        color=FRAME,
        stroke_width=1.6,
    )
    outline.move_to(mobject.get_center())
    return outline


def repeat_cell(*, mes_span: float = 1.55, cit_span: float = 1.45, water_scale: float = 0.26) -> VGroup:
    """Two salt pairs sharing three waters: 2 × 1.5 H2O = 3 H2O."""

    left = ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
    right = ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
    left.move_to([-2.85, -0.15, 0])
    right.move_to([2.85, -0.15, 0])
    waters = VGroup(WaterGlyph(scale=water_scale), WaterGlyph(scale=water_scale), WaterGlyph(scale=water_scale))
    waters[0].move_to([0.0, 1.05, 0])
    waters[1].move_to([-0.85, 0.72, 0])
    waters[2].move_to([0.85, 0.72, 0])
    bonds = VGroup(
        _hbond(waters[0], left.cation),
        _hbond(waters[0], right.anion),
        _hbond(waters[1], left.anion),
        _hbond(waters[2], right.cation),
    )
    cell = VGroup(left, right, bonds, waters)
    cell.left = left
    cell.right = right
    cell.waters = waters
    return cell


class SesquihydrateLattice(Scene):
    """MesH+ and H2Cit- combine with 1.5 H2O per salt and pack into a lattice."""

    def construct(self) -> None:
        self.camera.background_color = CANVAS
        self.caption = Text("", font_size=20, color=INK).to_edge(DOWN, buff=0.2)

        title = Text("Monomescaline citrate sesquihydrate", font_size=28, color=INK)
        subtitle = Text(
            "Schematic packing  ·  not a solved crystal structure",
            font_size=16,
            color=MUTED,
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
        target = Text(text, font_size=20, color=INK).to_edge(DOWN, buff=0.2)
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
            Indicate(carboxylate if len(carboxylate) else self.anion, color=ANION),
            run_time=0.55,
        )
        self.ion_tags = VGroup(cat_tag, an_tag)

    def _bring_water(self) -> None:
        full = WaterGlyph(scale=0.34)
        half = WaterGlyph(scale=0.34, opacity=0.45)
        full.move_to([-0.35, 2.55, 0])
        half.move_to([0.85, 2.45, 0])
        half_mark = Text("½", font_size=22, color=WATER).next_to(half, RIGHT, buff=0.08)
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
        sesqui = Text("1½ H₂O", font_size=22, color=WATER)
        sesqui.next_to(self.waters, UP, buff=0.12)
        self.play(FadeIn(self.hbonds), FadeIn(sesqui), run_time=0.4)
        self.play(Indicate(self.waters, color=WATER, scale_factor=1.08), run_time=0.55)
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
        self.play(Indicate(self.waters, color=WATER, scale_factor=1.08), run_time=0.55)
        self.unit = VGroup(
            self.cation,
            self.anion,
            left_contact,
            partner,
            self.waters,
            self.hbonds,
        )
        outline = cell_outline(self.unit)
        cell_label = Text("repeat unit", font_size=16, color=ACTIVE)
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
            Text("MesH⁺", font_size=16, color=CATION),
            Text("H₂Cit⁻", font_size=16, color=ANION),
            Text("H₂O", font_size=16, color=WATER),
        ).arrange(RIGHT, buff=0.45)
        legend.next_to(formula, DOWN, buff=0.10)
        self.play(
            LaggedStart(*[Create(frame) for frame in frames], lag_ratio=0.08),
            FadeIn(formula),
            FadeIn(legend),
            run_time=0.7,
        )
        self.play(Indicate(VGroup(*(cell.waters for cell in cells)), color=WATER), run_time=0.7)
        self._say("End state: mescalinium, hydrogen citrate, and water in a 1 : 1 : 1.5 lattice")


class CitrateHydrateDemo(SesquihydrateLattice):
    """Sesquihydrate crystallize beat — 1.5 water per salt, then a schematic lattice."""


__all__ = [
    "CitrateHydrateDemo",
    "SesquihydrateLattice",
    "WaterGlyph",
    "ion_pair",
    "repeat_cell",
    "cell_outline",
]
