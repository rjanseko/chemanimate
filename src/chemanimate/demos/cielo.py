"""One demo: molecule styles, the basing network, then water-to-crystals.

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
    ReplacementTransform,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    Circle,
    DashedLine,
    Dot,
    Arrow,
    Polygon,
)

from chemanimate.demos.cielo_chemistry import (
    CITRIC_ACID,
    CRYSTAL_STEP,
    DEPROTONATE_STEP,
    DIHYDROGEN_CITRATE,
    LIME_STEP,
    MESCALINE,
    MESCALINE_SMILES,
    MESCALINE_STEP,
    MESCALINIUM,
    OIL_OUT_STEP,
    SALT_STEP,
    WATER,
    mescaline_citrate_network,
    mescaline_citrate_pathway,
)
from chemanimate.drawing import (
    ChemicalEquation,
    Molecule,
    ReactionNetworkMobject,
    chemistry_label,
    step_animations,
)
from chemanimate.models import Step, ensure_2d_coords, mol_from_smiles
from chemanimate.styles import (
    PRESENTATION_PALETTE as PALETTE,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)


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
    """Styles, basing network, then water-on-crumbs through citrate crystals."""

    def construct(self) -> None:
        self.camera.background_color = PALETTE.canvas
        self.stage = VGroup()
        self.caption = Text("", font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)
        self.add(self.caption)

        self._act_styles()
        self._wipe()
        self._act_network()
        self._wipe()
        self._act_path()

    def _wipe(self) -> None:
        leftovers = [mob for mob in list(self.mobjects) if mob is not self.caption]
        if leftovers:
            self.play(*[FadeOut(mob) for mob in leftovers], run_time=0.3)
        self.stage = VGroup()

    def _say(self, text: str) -> None:
        target = Text(text, font_size=20, color=PALETTE.ink).to_edge(DOWN, buff=0.22)
        if target.width > 12.4:
            target.scale_to_fit_width(12.4)
        self.play(Transform(self.caption, target), run_time=0.28)

    def _equation(self, step: Step, **kwargs) -> ChemicalEquation:
        equation = ChemicalEquation.from_step(step, **kwargs)
        if equation.width > 12.4:
            equation.scale_to_fit_width(12.4)
        return equation

    def _act_styles(self) -> None:
        geometry = ensure_2d_coords(mol_from_smiles(MESCALINE_SMILES))
        heading = VGroup(
            Text("One geometry, four render styles", font_size=32, color=PALETTE.ink),
            Text("mescaline  ·  C₁₁H₁₇NO₃", font_size=18, color=PALETTE.muted),
        ).arrange(DOWN, buff=0.05).to_edge(UP, buff=0.16)
        panels = VGroup()
        for name in list_molecule_render_styles():
            style = resolve_molecule_render_style(name)
            frame = RoundedRectangle(
                width=6.35,
                height=2.75,
                corner_radius=0.14,
                stroke_color=PALETTE.frame,
                stroke_width=1.3,
                fill_color=PALETTE.panel,
                fill_opacity=0.92,
            )
            title = Text(style.display_name, font_size=19, color=PALETTE.active)
            molecule = Molecule(
                mol=geometry,
                render_style=style,
                target_span=4.4,
                show_charges=True,
            ).scale(0.57)
            title.next_to(frame.get_top(), DOWN, buff=0.16)
            molecule.move_to(frame.get_center() + DOWN * 0.22)
            panels.add(VGroup(frame, title, molecule))
        panels.arrange_in_grid(rows=2, cols=2, buff=(0.28, 0.22))
        panels.next_to(heading, DOWN, buff=0.14)
        self.play(FadeIn(heading), FadeIn(panels), run_time=0.7)
        self._say("The same RDKit coordinates; only the Manim drawing changes")
        self.wait(0.5)

    def _act_network(self) -> None:
        heading = Text("Basing reaction network", font_size=28, color=PALETTE.ink).to_edge(
            UP, buff=0.16
        )
        network = ReactionNetworkMobject(mescaline_citrate_network())
        pathway = mescaline_citrate_pathway()
        self.play(FadeIn(heading), FadeIn(network), run_time=0.7)
        self._say("One pathway through the full graph: acidic salt to freebase oil")
        for index, state in enumerate(pathway.states):
            self.play(*network.focus_state(state.key), run_time=0.35)
            if index < len(pathway.transitions):
                self.play(
                    network.animate_transition(
                        pathway.transitions[index].key,
                        run_time=0.45,
                    )
                )
        self.play(*network.unfocus(), run_time=0.35)
        self.wait(0.3)

    def _act_path(self) -> None:
        title = Text("Water on wet crumbs → citrate crystals", font_size=28, color=PALETTE.ink)
        subtitle = Text(
            "Conceptual chemistry visualization — not an operating procedure.",
            font_size=16,
            color=PALETTE.muted,
        )
        heading = VGroup(title, subtitle).arrange(DOWN, buff=0.08).to_edge(UP, buff=0.18)
        self.steps = self._roadmap()
        self.play(FadeIn(heading), FadeIn(self.steps), run_time=0.45)

        self._mark(0)
        self._show_crumbs()
        self.wait(0.35)
        self._mark(1)
        self._add_water()
        self.wait(0.35)
        self._mark(2)
        self._lime()
        self.wait(0.35)
        self._mark(3)
        self._deprotonate()
        self.wait(0.35)
        self._mark(4)
        self._partition()
        self.wait(0.35)
        self._mark(5)
        self._citrate()
        self.wait(0.35)
        self._mark(6)
        self._crystals()
        self.wait(1.0)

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
            width=5.2,
            height=2.4,
            corner_radius=0.45,
            color=PALETTE.matrix if wet else PALETTE.dry_stroke,
            fill_color=PALETTE.wet if wet else PALETTE.dry,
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
        note = Text(
            "schematic plant matrix + lime  ·  already in the vessel",
            font_size=16,
            color=PALETTE.matrix,
        )
        note.next_to(bowl, DOWN, buff=0.16)
        self._swap(
            VGroup(bowl, crumbs, note),
            "Start: wet crumbs wait in the vessel; water has not been added yet",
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
        wet = self._bowl(wet=True)
        meniscus = Line(
            wet.get_left() + RIGHT * 0.2,
            wet.get_right() + LEFT * 0.2,
            color=PALETTE.aqua,
            stroke_width=3,
        )
        meniscus.shift(UP * 0.35)
        note = Text("water wets and swells the crumb matrix (schematic)", font_size=16, color=PALETTE.contact)
        note.next_to(wet, DOWN, buff=0.16)
        water_mol = Molecule(WATER, target_span=1.1).next_to(wet, RIGHT, buff=0.45)
        water_tag = chemistry_label("H2O", font_size=28).next_to(water_mol, DOWN, buff=0.12)
        self.play(FadeOut(drops), FadeOut(self.stage), FadeIn(wet), FadeIn(meniscus), run_time=0.55)
        self.play(FadeIn(note), FadeIn(water_mol), FadeIn(water_tag), run_time=0.4)
        self.stage = VGroup(wet, meniscus, note, water_mol, water_tag)
        self._say("Water is added: aqueous microregions form around the crumbs")

    def _lime(self) -> None:
        equation = self._equation(LIME_STEP, include_phase=True, font_size=36)
        equation.move_to([0, 0.35, 0])
        note = Text(
            "dissolution equilibrium  ·  Ca(OH)2 reservoir",
            font_size=16,
            color=PALETTE.active,
        ).next_to(equation, DOWN, buff=0.32)
        self._swap(
            VGroup(equation, note),
            "Available lime supplies a reversible Ca²⁺ / OH⁻ reservoir",
        )
        self.play(*equation.pulse(*equation.reactant_keys, *equation.product_keys), run_time=0.45)

    def _deprotonate(self) -> None:
        matrix = RoundedRectangle(
            width=2.15,
            height=3.0,
            corner_radius=0.18,
            color=PALETTE.matrix,
            fill_color=PALETTE.matrix,
            fill_opacity=0.22,
            stroke_width=2,
        ).move_to([-4.4, 0.05, 0])
        matrix_label = Text("plant matrix\n(schematic)", font_size=16, color=PALETTE.matrix).move_to(matrix)
        cation = Molecule(MESCALINIUM, target_span=2.35).move_to([-1.15, 0.15, 0])
        oh = _ion("OH⁻", PALETTE.aqua, 0.32).move_to([1.25, 0.15, 0])
        arrow = Arrow([1.85, 0.15, 0], [2.55, 0.15, 0], color=PALETTE.active, buff=0)
        freebase = Molecule(MESCALINE, target_span=2.35).move_to([4.35, 0.15, 0])
        equation = self._equation(DEPROTONATE_STEP, font_size=32).to_edge_equation()
        self._swap(
            VGroup(matrix, matrix_label, cation, oh, arrow, equation),
            "OH⁻ deprotonates mescalinium at the primary ammonium",
        )
        self.play(
            *step_animations(cation, MESCALINE_STEP),
            *equation.pulse("mescalinium", "hydroxide"),
            run_time=0.55,
        )
        water = chemistry_label("H2O", font_size=30).move_to([1.25, -1.35, 0])
        self.play(
            ReplacementTransform(cation, freebase),
            ReplacementTransform(oh, water),
            *equation.pulse("mescaline", "water"),
            run_time=0.85,
        )
        self.stage = VGroup(matrix, matrix_label, freebase, water, arrow, equation)

    def _partition(self) -> None:
        jar = RoundedRectangle(
            width=6.4,
            height=3.35,
            corner_radius=0.12,
            color=PALETTE.ink,
            stroke_width=3,
        ).move_to([0, 0.05, 0])
        organic = RoundedRectangle(
            width=6.28,
            height=1.45,
            corner_radius=0.04,
            color=PALETTE.organic,
            fill_color=PALETTE.organic,
            fill_opacity=0.55,
            stroke_width=0,
        ).move_to(jar.get_center() + UP * 0.72)
        aqueous = RoundedRectangle(
            width=6.28,
            height=1.7,
            corner_radius=0.04,
            color=PALETTE.aqua,
            fill_color=PALETTE.wet,
            fill_opacity=0.7,
            stroke_width=0,
        ).move_to(jar.get_center() + DOWN * 0.68)
        org_label = Text("organic region (schematic)", font_size=15, color=PALETTE.active)
        org_label.move_to(organic.get_top() + DOWN * 0.22 + LEFT * 1.35)
        aq_label = Text("wetted matrix / aqueous", font_size=15, color=PALETTE.contact)
        aq_label.move_to(aqueous.get_bottom() + UP * 0.22 + LEFT * 1.25)
        actors = [Molecule(MESCALINE, target_span=1.15).scale(0.85) for _ in range(3)]
        for actor, dx in zip(actors, (-1.5, 0.0, 1.5)):
            actor.move_to(aqueous.get_center() + RIGHT * dx)
        equation = self._equation(OIL_OUT_STEP, include_phase=True, font_size=28)
        equation.next_to(jar, DOWN, buff=0.12)
        badge = Text("physical partition  ·  not a covalent reaction", font_size=16, color=PALETTE.active)
        badge.next_to(jar, UP, buff=0.12)
        self._swap(
            VGroup(jar, organic, aqueous, org_label, aq_label, equation, *actors),
            "Two schematic regions: aqueous matrix and organic solvent",
        )
        self.play(FadeIn(badge), run_time=0.25)
        self.play(
            *equation.pulse(*equation.reactant_keys, *equation.product_keys),
            *[actor.animate.move_to(organic.get_center() + RIGHT * dx) for actor, dx in zip(actors, (-1.5, 0.0, 1.5))],
            run_time=0.85,
        )
        self.stage.add(badge)
        self._say("Neutral mescaline redistributes into the organic region")

    def _citrate(self) -> None:
        mes = Molecule(MESCALINE, target_span=2.4)
        plus = Text("+", font_size=36, color=PALETTE.muted)
        citric = Molecule(CITRIC_ACID, target_span=2.5)
        arrow = Arrow(LEFT * 0.4, RIGHT * 0.4, color=PALETTE.active, buff=0)
        salt_left = Molecule(MESCALINIUM, target_span=2.15)
        salt_right = Molecule(DIHYDROGEN_CITRATE, target_span=2.15)
        left = VGroup(mes, plus, citric).arrange(RIGHT, buff=0.28).move_to([-2.4, 0.15, 0])
        products = VGroup(salt_left, salt_right).arrange(DOWN, buff=0.22).move_to([3.35, 0.1, 0])
        row = VGroup(left, arrow, products).arrange(RIGHT, buff=0.35)
        equation = self._equation(SALT_STEP, font_size=30).next_to(row, DOWN, buff=0.22)
        flag = Text("ionic salt formation  ·  not a new covalent skeleton", font_size=16, color=PALETTE.active)
        flag.next_to(equation, DOWN, buff=0.12)
        self._swap(
            VGroup(row, equation, flag),
            "Citric acid protonates the freebase; the ions associate",
        )
        self.play(
            *step_animations(mes, SALT_STEP),
            *equation.pulse("mescaline", "citric_acid"),
            run_time=0.55,
        )

    def _crystals(self) -> None:
        cells = VGroup()
        for x, y in ((-2.35, 0.42), (2.35, 0.42), (-2.35, -1.18), (2.35, -1.18)):
            cell = repeat_cell().scale(0.44).move_to([x, y, 0])
            cells.add(cell)
        frames = VGroup(*[cell_outline(cell, shear=0.10) for cell in cells])
        equation = self._equation(CRYSTAL_STEP, include_phase=True, font_size=28)
        equation.next_to(cells, DOWN, buff=0.16)
        self._swap(VGroup(cells, frames), "Nuclei grow into a schematic sesquihydrate lattice")
        self.play(FadeIn(equation), run_time=0.4)
        self.play(*equation.pulse(*equation.product_keys), run_time=0.4)
        self.stage.add(equation)
        self._say("End state: mescalinium, hydrogen citrate, and water in a 1 : 1 : 1.5 lattice")


__all__ = ["CieloFromWater"]
