"""Manim runtime for molecular views compiled from state-video roadmaps."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
from manim import (
    BLUE,
    DOWN,
    FadeIn,
    FadeOut,
    Indicate,
    LEFT,
    MathTex,
    Rectangle,
    ReplacementTransform,
    RIGHT,
    RoundedRectangle,
    Text,
    UP,
    VGroup,
    WHITE,
    YELLOW,
)

from chemanimate.molecule import Molecule
from chemanimate.molecule.styles import (
    MoleculeRenderStyle,
    resolve_molecule_render_style,
)
from chemanimate.process.chemtex import ChemTex, chem_tex_template
from chemanimate.process.state_diagram import StateDiagramMobject
from chemanimate.process.state_molecules import (
    MolecularVideoSpec,
    MoleculeActorSpec,
    StateMoleculeSpec,
    TransitionMoleculeSpec,
    compile_molecular_video,
    segment_for_spec,
)
from chemanimate.process.state_video import StateVideoPlan
from chemanimate.stage.solution import ion_glyph
from chemanimate.molecule.atom_style import style_from_theme


class StateMoleculePresenter:
    """Execute a ``StateVideoPlan`` as molecular panels beside its minimap.

    The headless :class:`MolecularVideoSpec` remains the source of every actor
    choice.  RDKit structures are rebuilt with stable panel placement and
    transformed scaffold-to-scaffold; changed functional groups are highlighted
    before the transform.
    """

    def __init__(
        self,
        plan: StateVideoPlan,
        *,
        selection_overrides: Mapping[str, Sequence[str]] | None = None,
        render_style: str | MoleculeRenderStyle | None = None,
    ) -> None:
        self.plan = plan
        self.diagram = plan.diagram
        self.spec: MolecularVideoSpec = compile_molecular_video(
            plan, selection_overrides=selection_overrides
        )
        self.style = style_from_theme(
            "wombat256",
            font_size=15,
            bond_stroke_width=2.5,
            show_carbons=False,
            show_hydrogens=False,
        )
        self.render_style = resolve_molecule_render_style(render_style)
        self._molecule_style_kwargs = {"render_style": self.render_style}
        self.tex = ChemTex()
        self.template = chem_tex_template()
        self.graph = StateDiagramMobject(
            self.diagram,
            style=self.style,
            fit=(13.35, 5.7),
        ).shift(DOWN * 0.35)
        self.heading = VGroup(
            Text(self.diagram.title, font_size=29, color="#ECEFF1"),
            Text(
                "The state graph is the roadmap; molecules are its live payload.",
                font_size=17,
                color="#90A4AE",
            ),
        ).arrange(DOWN, buff=0.06).to_edge(UP, buff=0.23)
        self.map_label = Text("ROADMAP", font_size=14, color="#EAE788")
        self.stage = RoundedRectangle(
            width=8.75,
            height=5.85,
            corner_radius=0.16,
            stroke_color="#455A64",
            stroke_width=2,
            fill_color="#102027",
            fill_opacity=0.32,
        ).move_to([-2.25, -0.25, 0])
        self.stage_label = Text(
            "MOLECULAR STATE", font_size=14, color="#EAE788"
        ).next_to(self.stage, UP, buff=0.08).align_to(self.stage, LEFT)
        self.header = None
        self.actor_group = VGroup()
        self.actors: dict[str, VGroup] = {}
        self.phase_regions = None

    def show_overview(self, scene) -> None:
        scene.play(FadeIn(self.heading), run_time=0.35)
        self.graph.reveal(scene, run_time=0.8)
        self.graph.animate_path(scene, *self.plan.state_ids, run_time=0.28, hold=0.02)
        scene.play(*self.graph.unfocus(), run_time=0.25)
        scene.wait(0.25)

    def enter_molecular_mode(self, scene) -> None:
        target = self.graph.copy()
        target.scale_to_fit_width(3.9)
        target.to_corner(UP + RIGHT, buff=0.16).shift(DOWN * 0.3)
        self.map_label.next_to(target, UP, buff=0.03)
        scene.play(
            FadeOut(self.heading),
            ReplacementTransform(self.graph, target),
            FadeIn(self.stage),
            FadeIn(self.stage_label),
            run_time=0.7,
        )
        self.graph = target
        scene.play(FadeIn(self.map_label), run_time=0.2)

    def present(self, scene) -> None:
        for segment in self.plan.segments:
            if segment.kind == "state":
                assert segment.state is not None
                spec = self.spec.state(segment.state.key)
                segment_for_spec(self.plan, spec)
                scene.play(*self.graph.focus_state(spec.state_id), run_time=0.2)
                self._present_state(scene, spec)
            else:
                assert segment.transition is not None
                spec = self.spec.transition(segment.transition.key)
                segment_for_spec(self.plan, spec)
                scene.play(
                    self.graph.animate_transition(spec.transition_id, run_time=0.42),
                    run_time=0.42,
                )
                self._present_transition(scene, spec)
            scene.wait(0.18)

    def finish(self, scene) -> None:
        items = [
            self.actor_group,
            self.header,
            self.phase_regions,
            self.stage,
            self.stage_label,
            self.map_label,
            self.graph,
        ]
        scene.play(
            *(FadeOut(item) for item in items if item is not None),
            run_time=0.45,
        )

    def _present_state(self, scene, spec: StateMoleculeSpec) -> None:
        state = self.diagram.state(spec.state_id)
        header = self._state_header(state)
        if self.header is None:
            self.header = header
            scene.play(FadeIn(header), run_time=0.3)
        else:
            old = self.header
            self.header = header
            scene.play(ReplacementTransform(old, header), run_time=0.3)

        if not len(self.actor_group):
            group, actors = self._state_actors(spec)
            self.actor_group = group
            self.actors = actors
            scene.play(FadeIn(group, shift=UP * 0.08), run_time=0.55)

    def _present_transition(self, scene, spec: TransitionMoleculeSpec) -> None:
        transition = self.diagram.transition(spec.transition_id)
        header = self._transition_header(transition, spec)
        if self.header is None:
            self.header = header
            scene.play(FadeIn(header), run_time=0.3)
        else:
            old_header = self.header
            self.header = header
            scene.play(ReplacementTransform(old_header, header), run_time=0.3)

        target_spec = self.spec.state(spec.target_state_id)
        target_group, target_actors = self._state_actors(target_spec)
        if spec.transition_id == "oil_out":
            regions = self._phase_separation_regions()
            self.phase_regions = regions
            scene.play(FadeIn(regions), run_time=0.35)

        continuity = {
            pair.source_reagent_id: pair for pair in spec.continuity
        }
        focus_anims = []
        for source_id, pair in continuity.items():
            actor = self.actors.get(source_id)
            if actor is None or pair.focus in ("none", "phase"):
                continue
            target = getattr(actor, "focus_group", actor)
            focus_anims.append(Indicate(target, color=YELLOW, scale_factor=1.16))
        if focus_anims:
            scene.play(*focus_anims, run_time=0.55)

        animations = []
        consumed_targets: set[str] = set()
        consumed_sources: set[str] = set()
        for source_id, pair in continuity.items():
            old_actor = self.actors.get(source_id)
            new_actor = target_actors.get(pair.target_reagent_id)
            if old_actor is None or new_actor is None:
                continue
            consumed_sources.add(source_id)
            consumed_targets.add(pair.target_reagent_id)
            animations.append(ReplacementTransform(old_actor, new_actor))
        for source_id, old_actor in self.actors.items():
            if source_id not in consumed_sources:
                animations.append(FadeOut(old_actor, shift=DOWN * 0.08))
        for target_id, new_actor in target_actors.items():
            if target_id not in consumed_targets:
                animations.append(FadeIn(new_actor, shift=UP * 0.08))

        scene.play(*animations, run_time=0.85)
        self.actor_group = target_group
        self.actors = target_actors

        note = self._transition_note(spec)
        scene.play(FadeIn(note), run_time=0.25)
        scene.wait(0.25)
        scene.play(FadeOut(note), run_time=0.2)

    def _state_header(self, state) -> VGroup:
        title = Text(state.title, font_size=28, color="#ECEFF1")
        formula = " + ".join(
            self.tex.formula(
                term.reagent.tex,
                count=term.count,
                phase=term.phase or term.reagent.phase,
                marker=term.marker,
            )
            for term in state.composition
        )
        equation = MathTex(
            self.tex.wrap(formula),
            tex_template=self.template,
            font_size=27,
            color="#CFD8DC",
        )
        if equation.width > 7.7:
            equation.scale_to_fit_width(7.7)
        group = VGroup(title, equation).arrange(DOWN, buff=0.1)
        group.move_to([-2.25, 2.15, 0])
        return group

    def _transition_header(
        self, transition, spec: TransitionMoleculeSpec
    ) -> VGroup:
        title = Text(transition.title, font_size=27, color="#ECEFF1")
        equation = MathTex(
            self.tex.equation(transition.as_step()),
            tex_template=self.template,
            font_size=29,
            color="#EAE788",
        )
        if equation.width > 7.8:
            equation.scale_to_fit_width(7.8)
        ids = Text(
            f"{spec.source_state_id}  ·  {spec.transition_id}  ·  {spec.target_state_id}",
            font_size=13,
            color="#78909C",
        )
        group = VGroup(title, equation, ids).arrange(DOWN, buff=0.08)
        group.move_to([-2.25, 2.05, 0])
        return group

    def _state_actors(
        self, spec: StateMoleculeSpec
    ) -> tuple[VGroup, dict[str, VGroup]]:
        groups = [self._build_actor(actor) for actor in spec.actors]
        all_actors = VGroup(*groups)
        if len(groups) == 1:
            all_actors.move_to([-2.25, -0.35, 0])
        else:
            all_actors.arrange(RIGHT, buff=0.45)
            if all_actors.width > 7.8:
                all_actors.scale_to_fit_width(7.8)
            all_actors.move_to([-2.25, -0.35, 0])
        if spec.state_id == "oil":
            all_actors.scale(0.76)
            all_actors.move_to([-2.25, 0.28, 0])
        for group, actor in zip(groups, spec.actors):
            group.segment_index = spec.segment_index
            group.state_id = spec.state_id
            group.reagent_id = actor.reagent_id
        return all_actors, {
            actor.reagent_id: group for actor, group in zip(spec.actors, groups)
        }

    def _build_actor(self, actor: MoleculeActorSpec) -> VGroup:
        if actor.kind == "ion":
            body = ion_glyph(
                self._unicode_formula(actor.reagent_id),
                color=BLUE if actor.reagent.charge < 0 else "#FFB74D",
                radius=0.38,
                font_size=18,
            )
            focus = body
        elif actor.kind == "association":
            body = self._calcium_citrate_association(actor)
            focus = body
        elif actor.reagent_id == "mescaline_oil":
            structures = VGroup(
                *[
                    Molecule(
                        actor.reagent.structure_smiles,
                        **self._molecule_style_kwargs,
                        target_span=2.15,
                        show_charges=True,
                    ).scale(0.58)
                    for _ in range(3)
                ]
            ).arrange(RIGHT, buff=0.12)
            body = structures
            focus = structures
        else:
            body = Molecule(
                actor.reagent.structure_smiles,
                **self._molecule_style_kwargs,
                target_span=2.75,
                show_charges=True,
            )
            if actor.reagent_id in ("mescalinium", "mescaline"):
                focus = body.atoms_by_symbol("N")
            elif actor.reagent_id in (
                "dihydrogen_citrate",
                "hydrogen_citrate",
                "citrate",
            ):
                focus = VGroup(body.atoms_by_symbol("O"), body.charged_atoms())
            else:
                focus = body

        label = MathTex(
            self.tex.wrap(
                self.tex.formula(actor.label, phase=actor.phase)
            ),
            tex_template=self.template,
            font_size=23,
            color=WHITE,
        )
        label.next_to(body, DOWN, buff=0.18)
        group = VGroup(body, label)
        group.focus_group = focus
        group.actor_spec = actor
        return group

    def _calcium_citrate_association(self, actor: MoleculeActorSpec) -> VGroup:
        citrate = Molecule(
            actor.reagent.structure_smiles,
            **self._molecule_style_kwargs,
            target_span=2.45,
            show_charges=True,
        )
        calcium = VGroup(
            *[
                ion_glyph("Ca²⁺", color="#FFB74D", radius=0.25, font_size=13)
                for _ in range(3)
            ]
        )
        positions = (UP * 1.0, DOWN * 0.78 + LEFT * 1.05, DOWN * 0.78 + RIGHT * 1.05)
        for ion, offset in zip(calcium, positions):
            ion.move_to(citrate.get_center() + offset)
        from manim import DashedLine

        contacts = VGroup(
            *[
                DashedLine(
                    ion.get_center(),
                    citrate.get_center(),
                    color="#FFE082",
                    stroke_width=1.8,
                    dash_length=0.08,
                )
                for ion in calcium
            ]
        )
        schematic = Text(
            "schematic ionic association", font_size=12, color="#90A4AE"
        ).next_to(VGroup(citrate, calcium), UP, buff=0.08)
        return VGroup(contacts, citrate, calcium, schematic)

    def _phase_separation_regions(self) -> VGroup:
        aq = Rectangle(
            width=7.9,
            height=1.6,
            fill_color="#1565C0",
            fill_opacity=0.18,
            stroke_color="#42A5F5",
            stroke_width=1.5,
        ).move_to([-2.25, -1.22, 0])
        oil = RoundedRectangle(
            width=7.9,
            height=1.25,
            corner_radius=0.12,
            fill_color="#C4A35A",
            fill_opacity=0.2,
            stroke_color="#FFE082",
            stroke_width=1.5,
        ).next_to(aq, UP, buff=0.08)
        aq_label = Text("aqueous region", font_size=14, color="#90CAF9").move_to(
            aq.get_corner(DOWN + LEFT) + np.array([0.75, 0.18, 0])
        )
        oil_label = Text("separate freebase oil", font_size=14, color="#FFE082").move_to(
            oil.get_corner(UP + LEFT) + np.array([1.05, -0.18, 0])
        )
        return VGroup(aq, oil, aq_label, oil_label)

    def _transition_note(self, spec: TransitionMoleculeSpec) -> Text:
        pair = next(
            (item for item in spec.continuity if item.focus != "none"), None
        )
        if pair is None:
            text = "The roadmap advances; unchanged principal actors remain visible."
        elif pair.method == "association":
            text = "Ca²⁺ association is schematic—not a claimed coordination geometry."
        elif pair.method == "phase_move":
            text = "Neutral freebase moves into a distinct liquid region."
        else:
            site = "amine nitrogen" if pair.focus == "amine" else "carboxyl groups"
            text = f"Shared scaffold retained; proton/charge change highlighted at the {site}."
        note = Text(text, font_size=16, color="#B0BEC5")
        note.next_to(self.stage, DOWN, buff=0.09)
        if note.width > 8.7:
            note.scale_to_fit_width(8.7)
        return note

    @staticmethod
    def _unicode_formula(reagent_id: str) -> str:
        return {
            "calcium": "Ca²⁺",
            "hydroxide": "OH⁻",
            "hydronium": "H₃O⁺",
            "lime": "Ca(OH)₂",
        }.get(reagent_id, reagent_id)


__all__ = ["StateMoleculePresenter"]
