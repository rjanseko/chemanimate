"""Conceptual, roadmap-driven video from water addition to citrate crystals."""

from __future__ import annotations

import numpy as np
from manim import (
    BLUE,
    DOWN,
    FadeIn,
    FadeOut,
    Indicate,
    LEFT,
    Line,
    MovingCameraScene,
    ORANGE,
    Polygon,
    ReplacementTransform,
    RIGHT,
    RoundedRectangle,
    Text,
    Transform,
    UP,
    VGroup,
    WHITE,
    YELLOW,
    Circle,
    Dot,
    Arrow,
)

from chemanimate.molecule.ionic import IonicContact
from chemanimate.molecule import Molecule
from chemanimate.demos.cactus import (
    CACTUS_TO_CRYSTALS_ACTS,
    cactus_to_citrate_video_plan,
)
from chemanimate.demos.mescaline import (
    CITRIC_ACID_SMILES,
    DIHYDROGEN_CITRATE_SMILES,
    MESCALINE_CITRATE_FORMULA,
    MESCALINE_SMILES,
    MESCALINIUM_SMILES,
)
from chemanimate.stage.solution import BiphasicLayers, MixingBowl, ion_glyph


_INK = "#ECEFF1"
_MUTED = "#90A4AE"
_ACTIVE = "#EAE788"
_WATER = "#4FC3F7"
_MATRIX = "#7A8F4E"


class _RoadmapStrip(VGroup):
    """Compact state indicator whose keys come from a compiled plan."""

    def __init__(self, plan) -> None:
        super().__init__()
        self.plan = plan
        self.nodes: dict[str, VGroup] = {}
        self.edges: dict[str, Line] = {}
        xs = np.linspace(-5.9, 5.9, len(plan.states))
        for index, (x, state) in enumerate(zip(xs, plan.states)):
            disc = Circle(
                radius=0.17,
                color="#607D8B",
                fill_color="#263238",
                fill_opacity=1,
                stroke_width=2,
            ).move_to([x, 2.65, 0])
            number = Text(str(index + 1), font_size=11, color=_INK).move_to(disc)
            self.nodes[state.key] = VGroup(disc, number)
            self.add(self.nodes[state.key])
            if index:
                transition = plan.transitions[index - 1]
                edge = Line(
                    [xs[index - 1] + 0.18, 2.65, 0],
                    [x - 0.18, 2.65, 0],
                    color="#455A64",
                    stroke_width=2,
                )
                self.edges[transition.key] = edge
                self.add_to_back(edge)
        self.current = Text("", font_size=16, color=_ACTIVE).move_to([0, 2.27, 0])
        self.add(self.current)

    def focus_state(self, state_id: str):
        state = self.plan.diagram.state(state_id)
        target = Text(
            state.title.replace(" ", "  "), font_size=15, color=_ACTIVE
        ).move_to([0, 2.27, 0])
        if target.width > 8.2:
            target.scale_to_fit_width(8.2)
        self.current.become(target)
        animations = []
        for key, node in self.nodes.items():
            animations.append(
                node[0].animate.set_stroke(
                    color=_ACTIVE if key == state_id else "#607D8B",
                    width=4 if key == state_id else 2,
                ).set_fill(
                    color="#556B2F" if key == state_id else "#263238",
                    opacity=1,
                )
            )
        return animations

    def pulse_transition(self, transition_id: str):
        return Indicate(self.edges[transition_id], color=_ACTIVE, scale_factor=1.02)


class CactusToCitrateCrystals(MovingCameraScene):
    """High-level chemistry visualization, not an extraction procedure."""

    def construct(self) -> None:
        self.plan = cactus_to_citrate_video_plan()
        self.roadmap = _RoadmapStrip(self.plan)
        self.visuals = VGroup()
        self.caption = Text("", font_size=22, color=_INK)
        self.caption.move_to([0, -3.12, 0])
        self.phase_actors: list[Molecule] = []

        title = Text(
            "Water addition → mescaline citrate crystals",
            font_size=30,
            color=_INK,
        ).to_edge(UP, buff=0.16)
        footer = Text(
            "Conceptual chemistry visualization — not an operating procedure.",
            font_size=13,
            color=_MUTED,
        ).to_edge(DOWN, buff=0.12)
        act_labels = VGroup(
            *[
                Text(act.label, font_size=11, color="#78909C")
                for act in CACTUS_TO_CRYSTALS_ACTS
            ]
        ).arrange(RIGHT, buff=0.55).move_to([0, 3.02, 0])
        self.add(title, footer, self.roadmap, act_labels, self.caption)

        dry = self._dry_mixture()
        self._replace_visuals(dry, "Dry cactus powder + lime are already in the vessel")

        presenters = {
            "add_water": self._add_water,
            "lime_dissociation": self._lime_dissociation,
            "deprotonate_mescalinium": self._deprotonate,
            "establish_two_phases": self._establish_phases,
            "partition_freebase": self._partition,
            "conceptual_transfer": self._transfer,
            "form_citrate_ion_pair": self._form_citrate,
            "reach_supersaturation": self._supersaturate,
            "nucleate_citrate": self._nucleate,
            "grow_crystals": self._grow_crystals,
        }
        for segment in self.plan.segments:
            if segment.kind == "state":
                self.play(*self.roadmap.focus_state(segment.key), run_time=0.22)
            else:
                self.play(self.roadmap.pulse_transition(segment.key), run_time=0.25)
                self.play(
                    *self.roadmap.focus_state(segment.target.key),
                    run_time=0.16,
                )
                presenters[segment.key]()
            self.wait(0.12)
        self.wait(0.8)

    def _molecule(self, smiles: str, caption: str, span: float = 2.2) -> Molecule:
        return Molecule(
            smiles,
            target_span=span,
            show_charges=True,
            caption=caption,
            caption_font_size=17,
        )

    def _set_caption(self, text: str) -> None:
        target = Text(text, font_size=22, color=_INK).move_to([0, -3.12, 0])
        if target.width > 12.2:
            target.scale_to_fit_width(12.2)
        self.play(Transform(self.caption, target), run_time=0.25)

    def _replace_visuals(self, group: VGroup, caption: str) -> None:
        if len(self.visuals):
            self.play(*(FadeOut(item) for item in self.visuals), run_time=0.3)
        self.visuals = group
        self.play(FadeIn(group), run_time=0.45)
        self._set_caption(caption)

    def _dry_mixture(self) -> VGroup:
        vessel = RoundedRectangle(
            width=5.0,
            height=2.35,
            corner_radius=0.5,
            color="#A8B88A",
            fill_color="#2B3526",
            fill_opacity=0.45,
            stroke_width=3,
        ).move_to([0, -0.25, 0])
        rng = np.random.default_rng(23)
        powder = VGroup()
        for index in range(54):
            color = "#9EAD66" if index % 3 else "#D1B56F"
            powder.add(
                Dot(
                    [
                        float(rng.uniform(-2.05, 2.05)),
                        float(rng.uniform(-1.0, 0.62)),
                        0,
                    ],
                    radius=float(rng.uniform(0.035, 0.075)),
                    color=color,
                )
            )
        lime = VGroup(
            *[
                Dot(
                    [
                        float(rng.uniform(-1.7, 1.7)),
                        float(rng.uniform(-0.85, 0.45)),
                        0,
                    ],
                    radius=0.045,
                    color=WHITE,
                )
                for _ in range(16)
            ]
        )
        labels = VGroup(
            Text("schematic plant matrix", font_size=17, color="#C5E1A5"),
            Text("+ dispersed Ca(OH)₂", font_size=17, color="#E0E0E0"),
        ).arrange(DOWN, buff=0.08).next_to(vessel, DOWN, buff=0.14)
        return VGroup(vessel, powder, lime, labels)

    def _add_water(self) -> None:
        droplets = VGroup(
            *[
                Dot(
                    [-1.25 + 0.35 * i, 1.62 + 0.12 * (i % 2), 0],
                    radius=0.09,
                    color=_WATER,
                )
                for i in range(8)
            ]
        )
        self.add(droplets)
        self.play(
            *[
                drop.animate.shift(DOWN * (1.3 + 0.08 * i))
                for i, drop in enumerate(droplets)
            ],
            run_time=0.9,
        )
        wet = MixingBowl(width=5.0, height=2.35).move_to([0, -0.25, 0])
        wet[-1].become(
            Text("wetted / swollen matrix (schematic)", font_size=16, color="#C5E1A5")
            .next_to(wet.rim, DOWN, buff=0.12)
        )
        self.play(
            FadeOut(droplets),
            *(FadeOut(item) for item in self.visuals),
            FadeIn(wet),
            run_time=0.65,
        )
        self.visuals = VGroup(wet)
        self._set_caption("Water enters: particles wet, swell, and form aqueous microregions")

    def _lime_dissociation(self) -> None:
        bowl = self.visuals[0]
        lens = Circle(
            radius=1.25,
            color="#90CAF9",
            fill_color="#12344A",
            fill_opacity=0.92,
            stroke_width=3,
        ).move_to([3.75, -0.2, 0])
        bowl_target = bowl.copy().scale(0.72).move_to([-2.3, -0.35, 0])
        chip = Text("Ca(OH)₂", font_size=24, color=WHITE).move_to(lens)
        ca = ion_glyph("Ca²⁺", color=ORANGE, radius=0.25, font_size=14).move_to(
            lens.get_center() + LEFT * 0.55
        )
        oh1 = ion_glyph("OH⁻", color=_WATER, radius=0.23, font_size=13).move_to(
            lens.get_center() + RIGHT * 0.25 + UP * 0.38
        )
        oh2 = ion_glyph("OH⁻", color=_WATER, radius=0.23, font_size=13).move_to(
            lens.get_center() + RIGHT * 0.45 + DOWN * 0.42
        )
        eq = Text("Ca(OH)₂(s) ⇌ Ca²⁺ + 2 OH⁻", font_size=22, color=_ACTIVE)
        eq.next_to(lens, DOWN, buff=0.18)
        self.play(Transform(bowl, bowl_target), FadeIn(lens), FadeIn(chip), run_time=0.55)
        self.play(FadeOut(chip), FadeIn(ca), FadeIn(oh1), FadeIn(oh2), run_time=0.7)
        self.play(FadeIn(eq), run_time=0.25)
        self.visuals = VGroup(bowl, lens, ca, oh1, oh2, eq)
        self._set_caption("Available lime establishes a reversible ion reservoir")

    def _deprotonate(self) -> None:
        matrix = RoundedRectangle(
            width=2.2,
            height=3.1,
            corner_radius=0.2,
            color="#9EAD66",
            fill_color=_MATRIX,
            fill_opacity=0.22,
        ).move_to([-4.35, -0.25, 0])
        matrix_label = Text("plant matrix\n(schematic)", font_size=18, color="#C5E1A5")
        matrix_label.move_to(matrix)
        mesh = self._molecule(MESCALINIUM_SMILES, "MesH⁺", 2.25).move_to([-1.25, -0.15, 0])
        oh = ion_glyph("OH⁻", color=_WATER, radius=0.3, font_size=16).move_to([1.35, -0.15, 0])
        arrow = Arrow([2.0, -0.15, 0], [2.85, -0.15, 0], color=_ACTIVE, buff=0)
        mes = self._molecule(MESCALINE_SMILES, "Mes (neutral)", 2.25).move_to([4.25, -0.15, 0])
        water = ion_glyph("H₂O", color=_WATER, radius=0.3, font_size=15).move_to([2.4, -1.5, 0])
        group = VGroup(matrix, matrix_label, mesh, oh, arrow)
        self._replace_visuals(group, "Acid–base equilibrium shifts MesH⁺ toward neutral mescaline")
        focus = mesh.atoms_by_symbol("N")
        self.play(Indicate(focus if len(focus) else mesh, color=YELLOW), run_time=0.55)
        self.play(ReplacementTransform(mesh, mes), ReplacementTransform(oh, water), run_time=0.8)
        self.visuals = VGroup(matrix, matrix_label, mes, water, arrow)

    def _establish_phases(self) -> None:
        jar = BiphasicLayers(
            width=6.2,
            height=3.7,
            organic_fraction=0.46,
            organic_label="EtOAc (organic)",
            aqueous_label="wet matrix / aqueous",
            vessel="jar",
        ).move_to([0, -0.2, 0])
        actors = [
            self._molecule(MESCALINE_SMILES, "", 1.0).scale(0.72)
            for _ in range(3)
        ]
        for actor, offset in zip(actors, (-1.4, 0.0, 1.4)):
            actor.move_to(jar.water.get_center() + RIGHT * offset)
        self.phase_actors = actors
        self._replace_visuals(
            VGroup(jar, *actors),
            "Two regions are shown schematically before partitioning",
        )

    def _partition(self) -> None:
        jar = self.visuals[0]
        for index, actor in enumerate(self.phase_actors):
            target = jar.etoac.get_center() + RIGHT * (-1.4 + 1.4 * index)
            self.play(actor.animate.move_to(target), run_time=0.35)
        badge = Text("PHYSICAL PARTITION  ⇌  not a reaction", font_size=19, color=_ACTIVE)
        badge.next_to(jar, UP, buff=0.16)
        self.play(FadeIn(badge), run_time=0.3)
        self.visuals.add(badge)
        self._set_caption("Neutral mescaline redistributes into the EtOAc region")

    def _transfer(self) -> None:
        old = self.visuals
        fraction = RoundedRectangle(
            width=5.2,
            height=2.8,
            corner_radius=0.18,
            color="#FFE082",
            fill_color="#C4A35A",
            fill_opacity=0.22,
            stroke_width=2.5,
        ).move_to([2.1, -0.25, 0])
        label = Text("organic fraction\n(conceptual continuation)", font_size=19, color="#FFE082")
        label.move_to(fraction)
        source = RoundedRectangle(
            width=3.1,
            height=2.8,
            corner_radius=0.18,
            color="#90A4AE",
            fill_opacity=0.05,
        ).move_to([-3.8, -0.25, 0])
        arrow = Arrow(source.get_right(), fraction.get_left(), color=_ACTIVE, buff=0.15)
        group = VGroup(source, fraction, label, arrow)
        self.play(
            *(FadeOut(item) for item in old),
            FadeIn(source),
            FadeIn(arrow),
            FadeIn(fraction),
            run_time=0.55,
        )
        self.play(FadeIn(label), run_time=0.25)
        self.visuals = group
        self._set_caption("The organic phase continues as a distinct fraction; handling is not depicted")

    def _form_citrate(self) -> None:
        mes = self._molecule(MESCALINE_SMILES, "Mes", 2.1).move_to([-3.6, -0.15, 0])
        acid = self._molecule(CITRIC_ACID_SMILES, "H₃Cit", 2.0).move_to([0, -0.15, 0])
        arrow = Arrow([1.15, -0.15, 0], [2.05, -0.15, 0], color=_ACTIVE, buff=0)
        mesh = self._molecule(MESCALINIUM_SMILES, "MesH⁺", 1.9).move_to([3.0, -0.15, 0])
        anion = self._molecule(DIHYDROGEN_CITRATE_SMILES, "H₂Cit⁻", 1.7).move_to(
            [5.1, -0.15, 0]
        )
        initial = VGroup(mes, acid, arrow)
        self._replace_visuals(initial, "Citric acid protonates Mes; oppositely charged ions associate")
        self.play(Indicate(mes.atoms_by_symbol("N"), color=YELLOW), run_time=0.45)
        self.play(ReplacementTransform(mes, mesh), ReplacementTransform(acid, anion), run_time=0.8)
        contact = IonicContact(mesh, anion, color="#81D4FA")
        ionic = Text("ionic pairing — no new covalent bond", font_size=18, color=_ACTIVE)
        ionic.move_to([4.05, 1.55, 0])
        self.play(FadeIn(contact), FadeIn(ionic), run_time=0.35)
        self.visuals = VGroup(mesh, anion, arrow, contact, ionic)

    def _supersaturate(self) -> None:
        cloud = VGroup(
            *[
                Dot(
                    [
                        -2.5 + 0.5 * (i % 11),
                        -1.15 + 0.48 * (i // 11),
                        0,
                    ],
                    radius=0.065,
                    color="#B3E5FC",
                )
                for i in range(33)
            ]
        )
        label = Text("supersaturated ion-pair population", font_size=21, color="#B3E5FC")
        label.move_to([0, 1.4, 0])
        self._replace_visuals(
            VGroup(cloud, label),
            "Supersaturation changes the solution state; the ions remain ions",
        )

    def _nucleate(self) -> None:
        cloud = self.visuals[0]
        seeds = VGroup(
            *[
                Polygon(
                    [-0.18, 0, 0],
                    [0, 0.3, 0],
                    [0.18, 0, 0],
                    [0, -0.3, 0],
                    color=WHITE,
                    fill_color="#E1F5FE",
                    fill_opacity=0.85,
                ).move_to(point)
                for point in ([-1.8, -0.6, 0], [0, 0.15, 0], [1.9, -0.75, 0])
            ]
        )
        self.play(FadeOut(cloud, run_time=0.35), FadeIn(seeds, scale=0.2), run_time=0.65)
        schematic = Text("schematic nuclei", font_size=17, color=_MUTED).move_to([0, 1.35, 0])
        self.play(Transform(self.visuals[1], schematic), run_time=0.25)
        self.visuals = VGroup(seeds, self.visuals[1])
        self._set_caption("Small ordered clusters become citrate hydrate nuclei")

    def _grow_crystals(self) -> None:
        seeds = self.visuals[0]
        old_label = self.visuals[1]
        crystals = VGroup()
        for seed, scale, shift in zip(
            seeds,
            (3.0, 4.0, 3.4),
            (LEFT * 0.25, UP * 0.2, RIGHT * 0.3),
        ):
            crystal = seed.copy().scale(scale).shift(shift + DOWN * 0.78)
            crystals.add(crystal)
        self.play(
            FadeOut(old_label),
            *[
                ReplacementTransform(seed, crystal)
                for seed, crystal in zip(seeds, crystals)
            ],
            run_time=1.1,
        )
        formula = Text(MESCALINE_CITRATE_FORMULA, font_size=28, color=_ACTIVE)
        formula.move_to([0, 1.5, 0])
        identity = Text(
            "mescaline citrate sesquihydrate — not calcium citrate",
            font_size=18,
            color=_MUTED,
        ).next_to(formula, DOWN, buff=0.1)
        self.play(FadeIn(formula), FadeIn(identity), Indicate(crystals, color=WHITE), run_time=0.6)
        self.visuals = VGroup(crystals, formula, identity)
        self._set_caption("Nuclei grow visibly without changing the covalent molecular scaffolds")


__all__ = ["CactusToCitrateCrystals"]
