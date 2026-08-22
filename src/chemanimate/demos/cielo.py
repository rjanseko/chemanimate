"""One demo: Cielo from water — powder and lime through citrate crystals.

Conceptual chemistry visualization — not an operating procedure. No amounts,
times, temperatures, or extraction steps.

Render::

    manim -pql src/chemanimate/demos/cielo.py CieloFromWater
    manim -pqh src/chemanimate/demos/cielo.py CieloFromWater
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    LEFT,
    Line,
    RIGHT,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    Circle,
    DashedLine,
    Dot,
    Polygon,
)

from chemanimate.demos.cielo_chemistry import (
    DIHYDROGEN_CITRATE,
    MESCALINE,
    MESCALINIUM,
    cielo_from_water_network,
    cielo_from_water_pathway,
)
from chemanimate.drawing import Molecule, PathwayOverlay, PathwayPlayer, ReactionNetworkMobject
from chemanimate.styles import PALETTE


class WaterGlyph(VGroup):
    """Compact H–O–H cartoon used as lattice water of crystallization."""

    def __init__(self, *, scale: float = 0.32, opacity: float = 1.0, **kwargs) -> None:
        super().__init__(**kwargs)
        oxygen = Circle(
            radius=0.22,
            color=PALETTE.anion,
            fill_color=PALETTE.anion,
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        hydrogen = Circle(
            radius=0.12,
            color=PALETTE.ink,
            fill_color=PALETTE.ink,
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        theta = np.deg2rad(52.25)
        bond = 0.38
        h1 = hydrogen.copy().move_to([-bond * np.sin(theta), bond * np.cos(theta), 0])
        h2 = hydrogen.copy().move_to([bond * np.sin(theta), bond * np.cos(theta), 0])
        body = VGroup(
            Line(oxygen.get_center(), h1.get_center(), color=PALETTE.ink, stroke_width=2.0),
            Line(oxygen.get_center(), h2.get_center(), color=PALETTE.ink, stroke_width=2.0),
            h1,
            h2,
            oxygen,
        )
        body.scale(scale / 0.35)
        self.oxygen = oxygen
        self.add(body)
        self.set_opacity(opacity)


def _contact(left, right, color: str = PALETTE.contact) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=2.0,
        dash_length=0.12,
    )


def _hbond(left, right, color: str = PALETTE.aqua) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=1.8,
        dash_length=0.08,
    )


def _ion_pair(*, mes_span: float, cit_span: float, separation: float) -> VGroup:
    cation = Molecule(MESCALINIUM, target_span=mes_span)
    anion = Molecule(DIHYDROGEN_CITRATE, target_span=cit_span)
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
        color=PALETTE.frame,
        stroke_width=1.6,
    )
    outline.move_to(mobject.get_center())
    return outline


def repeat_cell(*, mes_span: float = 1.55, cit_span: float = 1.45, water_scale: float = 0.26) -> VGroup:
    """Two salt pairs sharing three waters: 2 × 1.5 H2O = 3 H2O."""
    left = _ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
    right = _ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
    left.move_to([-2.85, -0.15, 0])
    right.move_to([2.85, -0.15, 0])
    waters = VGroup(
        WaterGlyph(scale=water_scale),
        WaterGlyph(scale=water_scale),
        WaterGlyph(scale=water_scale),
    )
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


class _CieloPathOverlay(PathwayOverlay):
    """Bowls, jar, and lattice for the water-to-crystals walk. No chemistry Indicates."""

    _PROLOGUE = 2

    def __init__(self, scene: CieloFromWater) -> None:
        self.scene = scene
        self.actors: list = []
        self.organic_center = None

    def present(self, scene, player, beat) -> None:
        self.scene._mark(beat.index + self._PROLOGUE)
        key = beat.transition.key
        if key == "lime_reservoir":
            self._lime()
        elif key == "deprotonate":
            self._matrix()
        elif key == "oil_out":
            self._jar()
        elif key == "citrate_salt":
            self._salt_note()
        elif key == "crystallize":
            self._lattice()

    def products(self, player, beat) -> list:
        if beat.transition.key != "oil_out" or not self.actors:
            return []
        center = self.organic_center
        return [
            actor.animate.move_to(center + RIGHT * dx)
            for actor, dx in zip(self.actors, (-1.15, 0.0, 1.15))
        ]

    def _lime(self) -> None:
        vessel = self.scene._wet_vessel()
        note = Text(
            "Ca(OH)2 (s)  →  Ca²⁺  +  2 OH⁻",
            font_size=16,
            color=PALETTE.active,
        )
        note.next_to(vessel[0], DOWN, buff=0.16)
        self.scene._swap(
            VGroup(vessel, note),
            "Lime dissociates: a Ca²⁺ / OH⁻ reservoir in the wetted powder",
        )

    def _matrix(self) -> None:
        vessel = self.scene._wet_vessel()
        label = Text(
            "cactus matrix\n(schematic)",
            font_size=16,
            color=PALETTE.matrix,
        ).next_to(vessel[0], LEFT, buff=0.2)
        self.scene._swap(
            VGroup(vessel, label),
            "OH⁻ deprotonates mescalinium salts in the cactus powder",
        )

    def _jar(self) -> None:
        jar = RoundedRectangle(
            width=5.0,
            height=2.35,
            corner_radius=0.12,
            color=PALETTE.ink,
            stroke_width=3,
        ).move_to([-1.15, 1.25, 0])
        organic = RoundedRectangle(
            width=4.88,
            height=1.0,
            corner_radius=0.04,
            color=PALETTE.organic,
            fill_color=PALETTE.organic,
            fill_opacity=0.55,
            stroke_width=0,
        ).move_to(jar.get_center() + UP * 0.68)
        aqueous = RoundedRectangle(
            width=4.88,
            height=1.15,
            corner_radius=0.04,
            color=PALETTE.aqua,
            fill_color=PALETTE.wet,
            fill_opacity=0.7,
            stroke_width=0,
        ).move_to(jar.get_center() + DOWN * 0.62)
        org_label = Text("organic region (schematic)", font_size=14, color=PALETTE.active)
        org_label.move_to(organic.get_top() + DOWN * 0.22 + LEFT * 0.85)
        aq_label = Text("wetted matrix / aqueous", font_size=14, color=PALETTE.contact)
        aq_label.move_to(aqueous.get_bottom() + UP * 0.22 + LEFT * 0.85)
        badge = Text(
            "physical partition  ·  not a covalent reaction",
            font_size=16,
            color=PALETTE.active,
        )
        badge.next_to(jar, UP, buff=0.08)
        self.actors = [Molecule(MESCALINE, target_span=1.05).scale(0.85) for _ in range(3)]
        for actor, dx in zip(self.actors, (-1.15, 0.0, 1.15)):
            actor.move_to(aqueous.get_center() + RIGHT * dx)
        self.organic_center = organic.get_center()
        self.scene._swap(
            VGroup(jar, organic, aqueous, org_label, aq_label, badge, *self.actors),
            "Two schematic regions: aqueous matrix and organic solvent",
        )

    def _salt_note(self) -> None:
        flag = Text(
            "ionic salt formation  ·  not a new covalent skeleton",
            font_size=16,
            color=PALETTE.active,
        ).move_to([-2.2, 1.35, 0])
        self.scene._swap(
            VGroup(flag),
            "Citric acid protonates the freebase; the ions associate",
        )

    def _lattice(self) -> None:
        cells = VGroup()
        for x, y in ((-3.15, 1.35), (-0.35, 1.35), (-3.15, -0.15), (-0.35, -0.15)):
            cell = repeat_cell().scale(0.36).move_to([x, y, 0])
            cells.add(cell)
        frames = VGroup(*[cell_outline(cell, shear=0.10) for cell in cells])
        self.scene._swap(
            VGroup(cells, frames),
            "End state: mescalinium, hydrogen citrate, and water in a 1 : 1 : 1.5 lattice",
        )


class CieloFromWater(Scene):
    """Water mixed into lime and cactus powder, through citrate crystals."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        self.stage = VGroup()
        self.caption = Text("", font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)
        self.add(self.caption)
        self._intro_pathway()
        self._act_path()

    def _say(self, text: str) -> None:
        target = Text(text, font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)
        if target.width > 12.4:
            target.scale_to_fit_width(12.4)
        self.play(Transform(self.caption, target), run_time=0.28)

    def _intro_pathway(self) -> None:
        network = cielo_from_water_network()
        pathway = cielo_from_water_pathway()
        graph = ReactionNetworkMobject(
            network,
            transitions=tuple(hop.key for hop in pathway.transitions),
            node_width=2.45,
            spacing=(3.2, 2.25),
            fit=(12.6, 6.4),
        )
        self.play(FadeIn(graph), run_time=0.7)
        self._say("From water addition to crystallization")
        self.play(*graph.focus_state(pathway.states[0].key), run_time=0.35)
        for hop in pathway.transitions:
            self.play(
                *graph.focus_state(hop.target),
                graph.animate_transition(hop.key, run_time=0.5),
                run_time=0.5,
            )
        self.play(*graph.unfocus(), FadeOut(graph), run_time=0.45)

    def _act_path(self) -> None:
        self.steps = self._roadmap()
        self.play(FadeIn(self.steps), run_time=0.35)

        self._mark(0)
        self._show_crumbs()
        self.wait(0.35)
        self._mark(1)
        self._add_water()
        self.wait(0.35)
        PathwayPlayer(
            cielo_from_water_network(),
            cielo_from_water_pathway(),
            include_phase=True,
            molecule_span=2.2,
            molecule_center=np.array([5.15, 0.2, 0.0]),
            equation_font_size=28,
        ).play(
            self,
            overlay=_CieloPathOverlay(self),
            show_graph=False,
            outro=False,
        )
        self.wait(1.0)

    def _roadmap(self) -> VGroup:
        labels = (
            "powder",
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
        chips.arrange(RIGHT, buff=0.12).to_edge(UP, buff=0.16)
        self.chips = chips
        return chips

    def _mark(self, index: int) -> None:
        animations = []
        for i, group in enumerate(self.chips):
            chip, text = group
            active = i == index
            animations.append(
                chip.animate.set_stroke(
                    color=PALETTE.active if active else PALETTE.frame,
                    width=2.4 if active else 1.4,
                )
            )
            animations.append(
                text.animate.set_color(PALETTE.active if active else PALETTE.muted)
            )
        self.play(*animations, run_time=0.22)

    def _swap(self, group: VGroup, caption: str) -> None:
        if len(self.stage):
            self.play(FadeOut(self.stage), run_time=0.28)
        self.stage = group
        self.play(FadeIn(group), run_time=0.4)
        self._say(caption)

    def _bowl(self, wet: bool = False) -> RoundedRectangle:
        return RoundedRectangle(
            width=4.8,
            height=1.85,
            corner_radius=0.45,
            color=PALETTE.matrix if wet else PALETTE.dry_stroke,
            fill_color=PALETTE.wet if wet else PALETTE.dry,
            fill_opacity=0.55,
            stroke_width=3,
        ).move_to([0, 1.35, 0])

    def _wet_vessel(self) -> VGroup:
        wet = self._bowl(wet=True)
        crumbs = self._crumbs()
        crumbs.shift(wet.get_center())
        meniscus = Line(
            wet.get_left() + RIGHT * 0.2,
            wet.get_right() + LEFT * 0.2,
            color=PALETTE.aqua,
            stroke_width=3,
        )
        meniscus.shift(UP * 0.35)
        return VGroup(wet, crumbs, meniscus)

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
                    color=PALETTE.matrix if i % 3 else PALETTE.organic,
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
        crumbs.shift(bowl.get_center())
        note = Text(
            "schematic cactus powder + lime  ·  already in the vessel",
            font_size=16,
            color=PALETTE.matrix,
        )
        note.next_to(bowl, DOWN, buff=0.16)
        self._swap(
            VGroup(bowl, crumbs, note),
            "Start: cactus powder and lime, already in the vessel",
        )

    def _add_water(self) -> None:
        drops = VGroup(
            *[
                Dot([-1.4 + 0.4 * i, 1.55 + 0.1 * (i % 2), 0], radius=0.09, color=PALETTE.aqua)
                for i in range(8)
            ]
        )
        self.add(drops)
        self.play(
            *[drop.animate.shift(DOWN * (1.25 + 0.06 * i)) for i, drop in enumerate(drops)],
            run_time=0.9,
        )
        vessel = self._wet_vessel()
        note = Text(
            "water mixed into lime / cactus powder (schematic)",
            font_size=16,
            color=PALETTE.contact,
        )
        note.next_to(vessel[0], DOWN, buff=0.16)
        self.play(FadeOut(drops), FadeOut(self.stage), FadeIn(vessel), run_time=0.55)
        self.play(FadeIn(note), run_time=0.4)
        self.stage = VGroup(vessel, note)
        self._say("Water is mixed with the lime and cactus powder")


__all__ = ["CieloFromWater"]
