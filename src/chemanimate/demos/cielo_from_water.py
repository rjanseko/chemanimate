"""Conceptual CIELO chemistry from water-on-crumbs through citrate crystals.

This is not an operating procedure: no amounts, times, temperatures, or
extraction steps. The crystal ending uses the same 1:1:1.5 schematic packing
as :class:`~chemanimate.demos.sesquihydrate_lattice.SesquihydrateLattice`.

Render::

    manim -pql src/chemanimate/demos/cielo_from_water.py CieloFromWater
    manim -pqh src/chemanimate/demos/cielo_from_water.py CieloFromWater
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    Indicate,
    LEFT,
    Line,
    RIGHT,
    ReplacementTransform,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    Circle,
    Dot,
    Arrow,
    YELLOW,
)

from chemanimate.demos.util import cell_outline, repeat_cell
from chemanimate.models import Molecule, chemistry_label
from chemanimate.styles import PRESENTATION_PALETTE as PALETTE
from chemanimate.demos.mescaline import (
    DIHYDROGEN_CITRATE_SMILES,
    MESCALINE_SMILES,
    MESCALINIUM_SMILES,
)


def _ion(text: str, color: str, radius: float = 0.28) -> VGroup:
    disc = Circle(
        radius=radius,
        color=color,
        fill_color=PALETTE.panel,
        fill_opacity=0.95,
        stroke_width=2.2,
    )
    label = Text(text, font_size=16, color=color)
    if label.width > radius * 1.6:
        label.scale_to_fit_width(radius * 1.6)
    return VGroup(disc, label)


class CieloFromWater(Scene):
    """Water hits lime-cactus crumbs; conceptual path to citrate crystals."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        self.stage = VGroup()
        self.caption = Text("", font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)

        title = Text("Water on wet crumbs → citrate crystals", font_size=28, color=PALETTE.ink)
        subtitle = Text(
            "Conceptual chemistry visualization — not an operating procedure.",
            font_size=16,
            color=PALETTE.muted,
        )
        heading = VGroup(title, subtitle).arrange(DOWN, buff=0.08).to_edge(UP, buff=0.18)
        self.steps = self._roadmap()
        self.add(heading, self.steps, self.caption)

        self._mark(0)
        self._show_crumbs()
        self.wait(0.4)
        self._mark(1)
        self._add_water()
        self.wait(0.4)
        self._mark(2)
        self._lime()
        self.wait(0.4)
        self._mark(3)
        self._deprotonate()
        self.wait(0.4)
        self._mark(4)
        self._partition()
        self.wait(0.4)
        self._mark(5)
        self._citrate()
        self.wait(0.4)
        self._mark(6)
        self._crystals()
        self.wait(1.2)

    def _roadmap(self) -> VGroup:
        labels = (
            "crumbs",
            "water",
            "lime",
            "freebase",
            "partition",
            "citrate",
            "crystals",
        )
        chips = VGroup()
        for index, name in enumerate(labels):
            chip = RoundedRectangle(
                width=1.72,
                height=0.38,
                corner_radius=0.08,
                color=PALETTE.frame,
                fill_color=PALETTE.panel,
                fill_opacity=0.95,
                stroke_width=1.4,
            )
            text = Text(f"{index + 1} {name}", font_size=12, color=PALETTE.muted)
            chips.add(VGroup(chip, text))
        chips.arrange(RIGHT, buff=0.12).move_to([0, 2.55, 0])
        self.chips = chips
        return chips

    def _mark(self, index: int) -> None:
        animations = []
        for i, group in enumerate(self.chips):
            chip, text = group
            active = i == index
            animations.append(
                chip.animate.set_stroke(color=PALETTE.active if active else "#46515D", width=2.4 if active else 1.4)
            )
            animations.append(text.animate.set_color(PALETTE.active if active else PALETTE.muted))
        self.play(*animations, run_time=0.22)

    def _say(self, text: str) -> None:
        target = Text(text, font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)
        if target.width > 12.4:
            target.scale_to_fit_width(12.4)
        self.play(Transform(self.caption, target), run_time=0.28)

    def _swap(self, group: VGroup, caption: str) -> None:
        if len(self.stage):
            self.play(FadeOut(self.stage), run_time=0.28)
        self.stage = group
        self.play(FadeIn(group), run_time=0.4)
        self._say(caption)

    def _bowl(self, wet: bool = False) -> RoundedRectangle:
        return RoundedRectangle(
            width=5.2,
            height=2.4,
            corner_radius=0.45,
            color="#A8B88A" if wet else "#8A9A78",
            fill_color="#1C3A48" if wet else "#2B3526",
            fill_opacity=0.55,
            stroke_width=3,
        ).move_to([0, -0.15, 0])

    def _crumbs(self, seed: int = 7) -> VGroup:
        rng = np.random.default_rng(seed)
        crumbs = VGroup()
        for i in range(48):
            crumbs.add(
                Dot(
                    [
                        float(rng.uniform(-2.05, 2.05)),
                        float(rng.uniform(-0.95, 0.55)),
                        0,
                    ],
                    radius=float(rng.uniform(0.04, 0.08)),
                    color="#9EAD66" if i % 3 else "#D1B56F",
                )
            )
        lime = VGroup(
            *[
                Dot(
                    [
                        float(rng.uniform(-1.7, 1.7)),
                        float(rng.uniform(-0.8, 0.4)),
                        0,
                    ],
                    radius=0.045,
                    color=PALETTE.ink,
                )
                for _ in range(14)
            ]
        )
        return VGroup(crumbs, lime)

    def _show_crumbs(self) -> None:
        bowl = self._bowl()
        crumbs = self._crumbs()
        note = Text("schematic plant matrix + lime  ·  already in the vessel", font_size=16, color="#C5E1A5")
        note.next_to(bowl, DOWN, buff=0.16)
        self._swap(VGroup(bowl, crumbs, note), "Start: wet crumbs wait in the vessel; water has not been added yet")

    def _add_water(self) -> None:
        drops = VGroup(
            *[
                Dot([-1.4 + 0.4 * i, 1.55 + 0.1 * (i % 2), 0], radius=0.09, color=PALETTE.aqua)
                for i in range(8)
            ]
        )
        self.add(drops)
        self.play(*[drop.animate.shift(DOWN * (1.25 + 0.06 * i)) for i, drop in enumerate(drops)], run_time=0.9)
        wet = self._bowl(wet=True)
        meniscus = Line(wet.get_left() + RIGHT * 0.2, wet.get_right() + LEFT * 0.2, color=PALETTE.aqua, stroke_width=3)
        meniscus.shift(UP * 0.35)
        note = Text("water wets and swells the crumb matrix (schematic)", font_size=16, color="#B3E5FC")
        note.next_to(wet, DOWN, buff=0.16)
        water_mol = Molecule("O", target_span=1.1).next_to(wet, RIGHT, buff=0.45)
        water_tag = chemistry_label("H2O", font_size=28).next_to(water_mol, DOWN, buff=0.12)
        self.play(FadeOut(drops), FadeOut(self.stage), FadeIn(wet), FadeIn(meniscus), run_time=0.55)
        self.play(FadeIn(note), FadeIn(water_mol), FadeIn(water_tag), run_time=0.4)
        self.stage = VGroup(wet, meniscus, note, water_mol, water_tag)
        self._say("Water is added: aqueous microregions form around the crumbs")

    def _lime(self) -> None:
        eq = chemistry_label("Ca(OH)2 (s) <=> Ca^2+ (aq) + 2 OH- (aq)", font_size=32)
        solid = chemistry_label("Ca(OH)2", font_size=36)
        ca = _ion("Ca²⁺", "#E5786D", 0.34)
        oh1 = _ion("OH⁻", PALETTE.aqua, 0.3)
        oh2 = _ion("OH⁻", PALETTE.aqua, 0.3)
        ions = VGroup(ca, oh1, oh2).arrange(RIGHT, buff=0.28)
        arrow = Arrow(LEFT * 0.35, RIGHT * 0.35, color=PALETTE.active, buff=0)
        row = VGroup(solid, arrow, ions).arrange(RIGHT, buff=0.35).move_to([0, 0.15, 0])
        eq.next_to(row, DOWN, buff=0.45)
        self._swap(VGroup(row, eq), "Available lime supplies a reversible Ca²⁺ / OH⁻ reservoir")

    def _deprotonate(self) -> None:
        matrix = RoundedRectangle(
            width=2.15,
            height=3.0,
            corner_radius=0.18,
            color="#9EAD66",
            fill_color=PALETTE.matrix,
            fill_opacity=0.22,
            stroke_width=2,
        ).move_to([-4.4, 0.05, 0])
        matrix_label = Text("plant matrix\n(schematic)", font_size=16, color="#C5E1A5").move_to(matrix)
        cation = Molecule(MESCALINIUM_SMILES, target_span=2.35).move_to([-1.15, 0.15, 0])
        oh = _ion("OH⁻", PALETTE.aqua, 0.32).move_to([1.25, 0.15, 0])
        arrow = Arrow([1.85, 0.15, 0], [2.55, 0.15, 0], color=PALETTE.active, buff=0)
        freebase = Molecule(MESCALINE_SMILES, target_span=2.35).move_to([4.35, 0.15, 0])
        nitrogen = cation.atoms_by_symbol("N")
        self._swap(
            VGroup(matrix, matrix_label, cation, oh, arrow),
            "OH⁻ deprotonates mescalinium at the primary ammonium",
        )
        self.play(Indicate(nitrogen if len(nitrogen) else cation, color=YELLOW), run_time=0.55)
        water = chemistry_label("H2O", font_size=30).move_to([1.25, -1.35, 0])
        self.play(
            ReplacementTransform(cation, freebase),
            ReplacementTransform(oh, water),
            run_time=0.85,
        )
        self.stage = VGroup(matrix, matrix_label, freebase, water, arrow)

    def _partition(self) -> None:
        jar = RoundedRectangle(
            width=6.4,
            height=3.35,
            corner_radius=0.12,
            color="#CFD8DC",
            stroke_width=3,
        ).move_to([0, 0.05, 0])
        organic = RoundedRectangle(
            width=6.28,
            height=1.45,
            corner_radius=0.04,
            color=PALETTE.organic,
            fill_color="#8A6A2F",
            fill_opacity=0.55,
            stroke_width=0,
        ).move_to(jar.get_center() + UP * 0.72)
        aqueous = RoundedRectangle(
            width=6.28,
            height=1.7,
            corner_radius=0.04,
            color=PALETTE.aqua,
            fill_color="#1C3A48",
            fill_opacity=0.7,
            stroke_width=0,
        ).move_to(jar.get_center() + DOWN * 0.68)
        org_label = Text("organic region (schematic)", font_size=15, color=PALETTE.active)
        org_label.move_to(organic.get_top() + DOWN * 0.22 + LEFT * 1.35)
        aq_label = Text("wetted matrix / aqueous", font_size=15, color=PALETTE.contact)
        aq_label.move_to(aqueous.get_bottom() + UP * 0.22 + LEFT * 1.25)
        actors = [Molecule(MESCALINE_SMILES, target_span=1.15).scale(0.85) for _ in range(3)]
        for actor, dx in zip(actors, (-1.5, 0.0, 1.5)):
            actor.move_to(aqueous.get_center() + RIGHT * dx)
        badge = Text("physical partition  ·  not a covalent reaction", font_size=16, color=PALETTE.active)
        badge.next_to(jar, UP, buff=0.12)
        self._swap(VGroup(jar, organic, aqueous, org_label, aq_label, *actors), "Two schematic regions: aqueous matrix and organic solvent")
        self.play(FadeIn(badge), run_time=0.25)
        self.play(*[actor.animate.move_to(organic.get_center() + RIGHT * dx) for actor, dx in zip(actors, (-1.5, 0.0, 1.5))], run_time=0.85)
        self.stage.add(badge)
        self._say("Neutral mescaline redistributes into the organic region")

    def _citrate(self) -> None:
        mes = Molecule(MESCALINE_SMILES, target_span=2.4).move_to([-3.35, 0.25, 0])
        plus = Text("+", font_size=36, color=PALETTE.muted)
        citric = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=2.5).move_to([0.15, 0.25, 0])
        arrow = Arrow(LEFT * 0.4, RIGHT * 0.4, color=PALETTE.active, buff=0)
        salt_left = Molecule(MESCALINIUM_SMILES, target_span=2.15).move_to([3.15, 0.85, 0])
        salt_right = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=2.15).move_to([3.15, -0.85, 0])
        left = VGroup(mes, plus, citric).arrange(RIGHT, buff=0.28).move_to([-2.4, 0.15, 0])
        products = VGroup(salt_left, salt_right).arrange(DOWN, buff=0.22).move_to([3.35, 0.1, 0])
        row = VGroup(left, arrow, products).arrange(RIGHT, buff=0.35)
        note = chemistry_label("MesH+ H2Cit-", font_size=30).next_to(row, DOWN, buff=0.28)
        flag = Text("ionic salt formation  ·  not a new covalent skeleton", font_size=16, color=PALETTE.active)
        flag.next_to(note, DOWN, buff=0.12)
        self._swap(VGroup(row, note, flag), "Citric acid protonates the freebase; the ions associate")

    def _crystals(self) -> None:
        cells = VGroup()
        for x, y in ((-2.35, 0.42), (2.35, 0.42), (-2.35, -1.18), (2.35, -1.18)):
            cell = repeat_cell().scale(0.44).move_to([x, y, 0])
            cells.add(cell)
        frames = VGroup(*[cell_outline(cell, shear=0.10) for cell in cells])
        formula = chemistry_label("(MesH)H2Cit * 1.5 H2O", font_size=32)
        formula.next_to(cells, DOWN, buff=0.16)
        self._swap(VGroup(cells, frames), "Nuclei grow into a schematic sesquihydrate lattice")
        self.play(FadeIn(formula), run_time=0.4)
        self.stage.add(formula)
        self._say("End state: mescalinium, hydrogen citrate, and water in a 1 : 1 : 1.5 lattice")


__all__ = ["CieloFromWater"]
