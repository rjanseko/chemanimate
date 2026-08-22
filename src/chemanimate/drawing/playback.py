"""Walk a compiled pathway with synchronized graph, equation, and molecule tracks.

The Scene owns camera and optional scenery. This player owns anything keyed
off a :class:`~chemanimate.models.chemistry.Step`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import DOWN, FadeIn, FadeOut, LEFT, RIGHT, Text, UP, VGroup

from chemanimate.drawing.equation import ChemicalEquation
from chemanimate.drawing.molecule import Molecule
from chemanimate.drawing.network import ReactionNetworkMobject
from chemanimate.drawing.step import mapped_morph, step_animations
from chemanimate.models.chemistry import Step, Term
from chemanimate.models.state import (
    ChemicalPathway,
    ChemicalState,
    ReactionNetwork,
    StateTransition,
)
from chemanimate.styles import PALETTE, Palette


@dataclass(frozen=True)
class PathwayBeat:
    """One hop on a compiled pathway: source state, transition, target state."""

    index: int
    source: ChemicalState
    target: ChemicalState
    transition: StateTransition
    reversed: bool

    @property
    def step(self) -> Step:
        return self.transition.step

    @property
    def substrate(self) -> Term:
        return self.step.substrate

    @property
    def product(self) -> Term:
        return self.step.product

    @property
    def mapped(self) -> bool:
        return bool(self.step.mapping)


def compile_pathway_beats(pathway: ChemicalPathway) -> tuple[PathwayBeat, ...]:
    """Turn a linear pathway into indexable hops."""
    return tuple(
        PathwayBeat(
            index=index,
            source=source,
            target=target,
            transition=transition,
            reversed=reversed_edge,
        )
        for index, (source, target, transition, reversed_edge) in enumerate(
            zip(
                pathway.states,
                pathway.states[1:],
                pathway.transitions,
                pathway.reversed_transitions,
            )
        )
    )


def _same_graph(drawn: Term | None, term: Term) -> bool:
    return drawn is not None and drawn.structure_smiles == term.structure_smiles


def reactant_track(equation: ChemicalEquation, molecule: Molecule, step: Step) -> list:
    """Equation reactant pulse plus mapped chemistry on the substrate molecule."""
    return [
        *equation.pulse(*equation.reactant_keys),
        *step_animations(molecule, step),
    ]


def product_track(
    equation: ChemicalEquation,
    molecule: Molecule,
    product: Molecule,
    step: Step,
    extra: list | None = None,
) -> list:
    """Equation product pulse plus a mapped substrate-to-product morph."""
    return [
        *equation.pulse(*equation.product_keys),
        *mapped_morph(molecule, product, step),
        *(extra or []),
    ]


def _count_badge(term: Term) -> Text | None:
    if abs(term.count - 1.0) < 1e-6:
        return None
    return Text(f"{term.count:g}", font_size=20, color=PALETTE.ink)


def _species_item(molecule: Molecule, term: Term) -> VGroup:
    badge = _count_badge(term)
    if badge is None:
        return VGroup(molecule)
    badge.next_to(molecule, LEFT, buff=0.08)
    return VGroup(badge, molecule)


class PathwayOverlay:
    """Scene-owned scenery that rides :class:`PathwayPlayer` clocks.

    Override any hook. Chemistry (equation, molecule, ``step_animations``,
    morph) stays on the player. Return extra animations to merge into a
    shared ``scene.play()``; use :meth:`present` when scenery needs its own
    clock (chip highlights, jar swaps).
    """

    def intro(self, scene, player: PathwayPlayer) -> list:
        return []

    def present(self, scene, player: PathwayPlayer, beat: PathwayBeat) -> None:
        """Called after equation/molecule staging, before the reactant clock."""

    def reactants(self, player: PathwayPlayer, beat: PathwayBeat) -> list:
        return []

    def products(self, player: PathwayPlayer, beat: PathwayBeat) -> list:
        return []


class PathwayPlayer:
    """Play one :class:`ChemicalPathway` as synchronized graph / equation / molecule beats.

    Target call::

        PathwayPlayer(network, pathway).play(scene)

    Each :class:`StateTransition` is one hop. The reactant clock and the
    product clock are each a single ``scene.play()`` shared by all tracks.
    Pass ``overlay=`` so scenery rides those clocks without authoring
    chemistry Indicates. ``show_graph=False`` hides the network mobject
    when the Scene is scenery-first. The graph draws only the compiled
    walk. When an equation is staged, every reactant and product is also
    drawn as a :class:`~chemanimate.drawing.molecule.Molecule`.
    """

    def __init__(
        self,
        network: ReactionNetwork,
        pathway: ChemicalPathway,
        *,
        palette: Palette | None = None,
        layout=None,
        include_phase: bool = False,
        molecule_span: float = 3.2,
        molecule_center=None,
        gallery_span: float = 1.55,
        equation_font_size: int = 32,
    ) -> None:
        for state in pathway.states:
            network.state(state.key)
        for transition in pathway.transitions:
            network.transition(transition.key)
        self.network = network
        self.pathway = pathway
        self.palette = palette or PALETTE
        self.include_phase = include_phase
        self.molecule_span = molecule_span
        self.gallery_span = gallery_span
        self.equation_font_size = equation_font_size
        self.beats = compile_pathway_beats(pathway)
        self._layout = layout
        self._graph: ReactionNetworkMobject | None = None
        self.equation: ChemicalEquation | None = None
        self.molecule: Molecule | None = None
        self.gallery: VGroup | None = None
        self._product_items: list = []
        self._step_key: str | None = None
        self._molecule_center = (
            np.array(molecule_center, dtype=float)
            if molecule_center is not None
            else np.array([4.35, 0.35, 0.0])
        )

    @property
    def graph(self) -> ReactionNetworkMobject:
        return self.prepare()

    def prepare(self) -> ReactionNetworkMobject:
        """Build the network graph on the left stage slot."""
        if self._graph is None:
            graph = ReactionNetworkMobject(
                self.network,
                palette=self.palette,
                node_width=2.35,
                spacing=(3.15, 2.2),
                layout=self._layout,
                transitions=tuple(hop.key for hop in self.pathway.transitions),
                fit=(7.6, 5.0),
            )
            graph.to_edge(LEFT, buff=0.18)
            graph.shift(DOWN * 0.12)
            self._graph = graph
        return self._graph

    def play(
        self,
        scene,
        *,
        overlay: PathwayOverlay | None = None,
        show_graph: bool = True,
        run_time: float = 0.7,
        stage_time: float = 0.28,
        intro_time: float = 0.6,
        outro: bool = True,
    ) -> None:
        """Walk every hop on ``scene``. Timing stays here; chemistry stays on the Step."""
        hooks = overlay or PathwayOverlay()
        if show_graph:
            self.prepare()
        self._intro(scene, hooks, show_graph=show_graph, intro_time=intro_time)
        for beat in self.beats:
            self._present(scene, beat, stage_time=stage_time)
            if self.equation is None or self.molecule is None:
                raise RuntimeError("PathwayPlayer hop is missing an equation or molecule")
            hooks.present(scene, self, beat)
            reactant_clock = [
                *reactant_track(self.equation, self.molecule, beat.step),
                *hooks.reactants(self, beat),
            ]
            if show_graph:
                reactant_clock = [
                    *self.graph.focus_state(beat.target.key),
                    self.graph.animate_transition(
                        beat.transition.key, run_time=run_time
                    ),
                    *reactant_clock,
                ]
            scene.play(*reactant_clock, run_time=run_time)
            product = self._make_species_molecule(beat.product)
            product.move_to(self.molecule.get_center())
            extras = [
                FadeIn(item)
                for item, term in zip(self._product_items, beat.step.products)
                if term.key != beat.product.key
            ]
            scene.play(
                *product_track(
                    self.equation,
                    self.molecule,
                    product,
                    beat.step,
                    extra=extras,
                ),
                *hooks.products(self, beat),
                run_time=run_time,
            )
            self.molecule = product
        if outro and self._graph is not None:
            scene.play(*self.graph.unfocus(), run_time=0.35)

    def _intro(
        self,
        scene,
        overlay: PathwayOverlay,
        *,
        show_graph: bool,
        intro_time: float,
    ) -> None:
        shown = []
        if show_graph:
            shown.append(FadeIn(self.graph))
        if self.beats:
            first = self.beats[0]
            self._stage_step(first.step)
            shown.extend((FadeIn(self.equation), FadeIn(self.gallery)))
        shown.extend(overlay.intro(scene, self))
        if shown:
            scene.play(*shown, run_time=intro_time)
        if show_graph and self.pathway.states:
            scene.play(
                *self.graph.focus_state(self.pathway.states[0].key),
                run_time=0.35,
            )

    def _present(self, scene, beat: PathwayBeat, *, stage_time: float) -> None:
        outgoing = []
        incoming = []
        if self._step_key != beat.step.key:
            if self.equation is not None:
                outgoing.append(self.equation)
            if self.gallery is not None:
                outgoing.append(self.gallery)
            self._stage_step(beat.step)
            incoming.extend((self.equation, self.gallery))
        elif not _same_graph(
            self.molecule.term if self.molecule is not None else None,
            beat.substrate,
        ):
            if self.gallery is not None:
                outgoing.append(self.gallery)
            self._stage_step(beat.step)
            incoming.append(self.gallery)
        if outgoing or incoming:
            scene.play(
                *[FadeOut(mob) for mob in outgoing],
                *[FadeIn(mob) for mob in incoming],
                run_time=stage_time,
            )

    def _stage_step(self, step: Step) -> None:
        self.equation = self._make_equation(step)
        self.gallery, self.molecule, self._product_items = self._make_gallery(step)
        self._step_key = step.key

    def _make_equation(self, step: Step) -> ChemicalEquation:
        equation = ChemicalEquation.from_step(
            step,
            include_phase=self.include_phase,
            font_size=self.equation_font_size,
        )
        if equation.width > 12.4:
            equation.scale_to_fit_width(12.4)
        return equation.to_edge_equation()

    def _make_species_molecule(self, term: Term) -> Molecule:
        molecule = Molecule(term, target_span=self.gallery_span)
        max_height = 2.15
        if molecule.height > max_height:
            molecule.scale(max_height / molecule.height)
        return molecule

    def _make_gallery(self, step: Step) -> tuple[VGroup, Molecule, list]:
        reactant_mols = [self._make_species_molecule(term) for term in step.reactants]
        product_mols = [self._make_species_molecule(term) for term in step.products]
        reactant_items = [
            _species_item(molecule, term)
            for molecule, term in zip(reactant_mols, step.reactants)
        ]
        product_items = [
            _species_item(molecule, term)
            for molecule, term in zip(product_mols, step.products)
        ]
        for item in product_items:
            item.set_opacity(0)
        arrow = Text("→", font_size=28, color=self.palette.ink)
        gallery = VGroup(*reactant_items, arrow, *product_items).arrange(RIGHT, buff=0.28)
        gallery.next_to(self.equation, UP, buff=0.32)
        if gallery.width > 12.6:
            gallery.scale_to_fit_width(12.6)
            gallery.next_to(self.equation, UP, buff=0.32)
        substrate = next(
            molecule
            for molecule, term in zip(reactant_mols, step.reactants)
            if term.key == step.substrate.key
        )
        return gallery, substrate, product_items

    def _make_molecule(self, term: Term) -> Molecule:
        molecule = Molecule(term, target_span=self.molecule_span)
        max_height = 4.0
        if molecule.height > max_height:
            molecule.scale(max_height / molecule.height)
        return molecule.move_to(self._molecule_center)


__all__ = [
    "PathwayBeat",
    "PathwayOverlay",
    "PathwayPlayer",
    "compile_pathway_beats",
    "product_track",
    "reactant_track",
]
