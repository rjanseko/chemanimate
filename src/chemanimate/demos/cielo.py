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
    DashedLine,
    Dot,
    Arrow,
    Polygon,
)

from chemanimate.models import (
    ChemicalPathway,
    ChemicalState,
    Conditions,
    Molecule,
    ReactionNetwork,
    ReactionNetworkMobject,
    StateTransition,
    Step,
    Term,
    chemistry_label,
    compile_chemical_pathway,
    ensure_2d_coords,
    mol_from_smiles,
    transform,
)
from chemanimate.styles import (
    PRESENTATION_PALETTE as PALETTE,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)

MESCALINE_SMILES = "COc1cc(CCN)cc(OC)c1OC"
MESCALINIUM_SMILES = "COc1cc(CC[NH3+])cc(OC)c1OC"
DIHYDROGEN_CITRATE_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)[O-]"
CALCIUM_ION_SMILES = "[Ca+2]"
MESCALINE_CITRATE_FORMULA = "(MesH)H₂Cit·1.5H₂O"
MESCALINIUM_PKA = 9.5
CITRIC_PKA = (3.13, 4.76, 6.40)
AMMONIUM_DEPROTONATION = "[NX4+;H3:1]>>[NX3+0;H2:1]"
CARBOXYL_DEPROTONATION = "[CX3:1](=[OX1:2])[OX2H1:3]>>[CX3:1](=[OX1:2])[O-:3]"
PKA2, PKA3 = CITRIC_PKA[1], CITRIC_PKA[2]

WATER = Term("water", "O", tex="H2O", phase="l")
HYDROXIDE = Term("hydroxide", "[OH-]", tex="OH-")
CALCIUM = Term("calcium", CALCIUM_ION_SMILES, tex="Ca^2+")
LIME = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
MESCALINIUM = Term("mescalinium", MESCALINIUM_SMILES, tex="MesH+")
DIHYDROGEN_CITRATE = Term(
    "dihydrogen_citrate", DIHYDROGEN_CITRATE_SMILES, tex="H2Cit-"
)
_HYDROGEN_CITRATE = transform(
    DIHYDROGEN_CITRATE, CARBOXYL_DEPROTONATION, key="hydrogen_citrate", tex="HCit^2-"
)
HYDROGEN_CITRATE = _HYDROGEN_CITRATE.product
_CITRATE = transform(
    HYDROGEN_CITRATE, CARBOXYL_DEPROTONATION, key="citrate", tex="Cit^3-"
)
CITRATE = _CITRATE.product
_MESCALINE = transform(
    MESCALINIUM, AMMONIUM_DEPROTONATION, key="mescaline", tex="Mes"
)
MESCALINE = _MESCALINE.product
MESCALINE_OIL = Term(
    "mescaline_oil", MESCALINE.canonical_smiles, tex="Mes", phase="l"
)
CALCIUM_CITRATE = Term(
    "calcium_citrate",
    ".".join([CALCIUM_ION_SMILES] * 3 + [CITRATE.canonical_smiles] * 2),
    tex="Ca3(Cit)2 * 4 H2O",
    phase="s",
    hydrate=4.0,
    graph=CITRATE.canonical_smiles,
)
HYDRONIUM = Term("hydronium", "[OH3+]", tex="H3O+", phase="aq")

MESCALINE_CITRATE_TRANSITION_PATH = (
    "citrate_a2",
    "citrate_a3",
    "precipitate",
    "deprotonate",
    "oil_out",
)


def mescaline_citrate_network() -> ReactionNetwork:
    """Acid/base populations, precipitation and phase exchange during basing."""
    states = (
        ChemicalState(
            "acidic",
            "Acidic salt solution",
            (MESCALINIUM, DIHYDROGEN_CITRATE),
            ph=3.9,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a2",
            "Citrate buffer a2",
            (MESCALINIUM, HYDROGEN_CITRATE),
            ph=PKA2,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a3",
            "Citrate buffer a3",
            (MESCALINIUM, CITRATE, CALCIUM),
            ph=PKA3,
            phase="aq",
        ),
        ChemicalState(
            "buffer_removed",
            "Citrate precipitated",
            (MESCALINIUM, CALCIUM_CITRATE),
            ph=(PKA3, MESCALINIUM_PKA),
            phase="aq + s",
        ),
        ChemicalState(
            "freebase_aq",
            "Neutral freebase",
            (MESCALINE,),
            ph=(MESCALINIUM_PKA, 12.4),
            phase="aq",
        ),
        ChemicalState(
            "oil",
            "Separated freebase",
            (MESCALINE_OIL,),
            ph=(11.0, 12.4),
            phase="l + aq",
        ),
    )
    transitions = (
        StateTransition(
            "citrate_a2",
            "acidic",
            "buffer_a2",
            _HYDROGEN_CITRATE.around(
                key="citrate_a2",
                reagents=(HYDROXIDE.as_role("reagent"),),
                coproducts=(WATER,),
                reversible=True,
                conditions=Conditions(note="OH-"),
            ),
        ),
        StateTransition(
            "lime_reservoir",
            "buffer_a2",
            "buffer_a2",
            Step(
                key="lime_reservoir",
                reactants=(LIME.as_role("substrate"),),
                products=(CALCIUM, HYDROXIDE * 2),
                kind="dissolution",
                reversible=True,
            ),
        ),
        StateTransition(
            "citrate_a3",
            "buffer_a2",
            "buffer_a3",
            _CITRATE.around(
                key="citrate_a3",
                reagents=(HYDROXIDE.as_role("reagent"),),
                coproducts=(WATER,),
                reversible=True,
                conditions=Conditions(note="OH-"),
            ),
        ),
        StateTransition(
            "precipitate",
            "buffer_a3",
            "buffer_removed",
            Step(
                key="precipitate",
                reactants=(CALCIUM * 3, CITRATE * 2, WATER * 4),
                products=(CALCIUM_CITRATE.marked("v"),),
                kind="association",
            ),
        ),
        StateTransition(
            "deprotonate",
            "buffer_removed",
            "freebase_aq",
            _MESCALINE.around(
                key="deprotonate",
                reagents=(HYDROXIDE.as_role("reagent"),),
                coproducts=(WATER,),
                reversible=True,
                conditions=Conditions(note="OH-"),
            ),
        ),
        StateTransition(
            "oil_out",
            "freebase_aq",
            "oil",
            Step(
                key="oil_out",
                reactants=(MESCALINE.as_role("substrate"),),
                products=(MESCALINE_OIL,),
                kind="phase",
            ),
        ),
        StateTransition(
            "redissolve",
            "oil",
            "freebase_aq",
            Step(
                key="redissolve",
                reactants=(MESCALINE_OIL.as_role("substrate"),),
                products=(MESCALINE,),
                kind="phase",
            ),
        ),
        StateTransition(
            "acid_reset",
            "oil",
            "acidic",
            Step(
                key="acid_reset",
                reactants=(MESCALINE_OIL.as_role("substrate"), HYDRONIUM.as_role("reagent")),
                products=(MESCALINIUM, WATER),
                conditions=Conditions(note="H3O+"),
            ),
        ),
    )
    return ReactionNetwork(
        title="Mescaline citrate basing — reaction network",
        states=states,
        transitions=transitions,
    )


def mescaline_citrate_pathway() -> ChemicalPathway:
    """Compile the canonical acidic-to-oil traversal from this state model."""
    return compile_chemical_pathway(
        mescaline_citrate_network(),
        transition_ids=MESCALINE_CITRATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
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
        water_mol = Molecule("O", target_span=1.1).next_to(wet, RIGHT, buff=0.45)
        water_tag = chemistry_label("H2O", font_size=28).next_to(water_mol, DOWN, buff=0.12)
        self.play(FadeOut(drops), FadeOut(self.stage), FadeIn(wet), FadeIn(meniscus), run_time=0.55)
        self.play(FadeIn(note), FadeIn(water_mol), FadeIn(water_tag), run_time=0.4)
        self.stage = VGroup(wet, meniscus, note, water_mol, water_tag)
        self._say("Water is added: aqueous microregions form around the crumbs")

    def _lime(self) -> None:
        eq = chemistry_label("Ca(OH)2 (s) <=> Ca^2+ (aq) + 2 OH- (aq)", font_size=32)
        solid = chemistry_label("Ca(OH)2", font_size=36)
        ca = _ion("Ca²⁺", PALETTE.anion, 0.34)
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
            color=PALETTE.matrix,
            fill_color=PALETTE.matrix,
            fill_opacity=0.22,
            stroke_width=2,
        ).move_to([-4.4, 0.05, 0])
        matrix_label = Text("plant matrix\n(schematic)", font_size=16, color=PALETTE.matrix).move_to(matrix)
        cation = Molecule(MESCALINIUM_SMILES, target_span=2.35).move_to([-1.15, 0.15, 0])
        oh = _ion("OH⁻", PALETTE.aqua, 0.32).move_to([1.25, 0.15, 0])
        arrow = Arrow([1.85, 0.15, 0], [2.55, 0.15, 0], color=PALETTE.active, buff=0)
        freebase = Molecule(MESCALINE_SMILES, target_span=2.35).move_to([4.35, 0.15, 0])
        nitrogen = cation.atoms_by_symbol("N")
        self._swap(
            VGroup(matrix, matrix_label, cation, oh, arrow),
            "OH⁻ deprotonates mescalinium at the primary ammonium",
        )
        self.play(
            Indicate(
                nitrogen if len(nitrogen) else cation,
                color=PALETTE.active,
            ),
            run_time=0.55,
        )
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
        actors = [Molecule(MESCALINE_SMILES, target_span=1.15).scale(0.85) for _ in range(3)]
        for actor, dx in zip(actors, (-1.5, 0.0, 1.5)):
            actor.move_to(aqueous.get_center() + RIGHT * dx)
        badge = Text("physical partition  ·  not a covalent reaction", font_size=16, color=PALETTE.active)
        badge.next_to(jar, UP, buff=0.12)
        self._swap(
            VGroup(jar, organic, aqueous, org_label, aq_label, *actors),
            "Two schematic regions: aqueous matrix and organic solvent",
        )
        self.play(FadeIn(badge), run_time=0.25)
        self.play(
            *[actor.animate.move_to(organic.get_center() + RIGHT * dx) for actor, dx in zip(actors, (-1.5, 0.0, 1.5))],
            run_time=0.85,
        )
        self.stage.add(badge)
        self._say("Neutral mescaline redistributes into the organic region")

    def _citrate(self) -> None:
        mes = Molecule(MESCALINE_SMILES, target_span=2.4)
        plus = Text("+", font_size=36, color=PALETTE.muted)
        citric = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=2.5)
        arrow = Arrow(LEFT * 0.4, RIGHT * 0.4, color=PALETTE.active, buff=0)
        salt_left = Molecule(MESCALINIUM_SMILES, target_span=2.15)
        salt_right = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=2.15)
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


__all__ = [
    "CieloFromWater",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_SMILES",
    "MESCALINIUM_SMILES",
    "mescaline_citrate_network",
    "mescaline_citrate_pathway",
]
