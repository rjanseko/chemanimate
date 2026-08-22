"""Walk a compiled pathway with synchronized graph, equation, and molecule tracks.

The Scene owns camera and optional scenery. This player owns anything keyed
off a :class:`~chemanimate.models.chemistry.Step`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import DOWN, FadeIn, FadeOut, Indicate, LEFT, Restore, RIGHT, Text, UP, VGroup

from chemanimate.drawing.equation import ChemicalEquation
from chemanimate.drawing.molecule import Molecule
from chemanimate.drawing.network import ReactionNetworkMobject
from chemanimate.drawing.step import (
    _fade_child,
    align_mapped,
    mapped_morph,
    step_animations,
)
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


def reactant_track(
    equation: ChemicalEquation,
    molecule: Molecule,
    step: Step,
    *,
    mutate: bool = True,
    partners: tuple[Molecule, ...] = (),
) -> list:
    """Equation reactant pulse plus mapped chemistry on the substrate molecule."""
    stroke = PALETTE.active
    return [
        *equation.pulse(*equation.reactant_keys),
        *step_animations(molecule, step, mutate=mutate),
        *(
            Indicate(partner, color=stroke, scale_factor=1.08)
            for partner in partners
            if partner is not molecule
        ),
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
    drawn as a :class:`~chemanimate.drawing.molecule.Molecule`. Chemistry
    lives in one ``stage`` group; hops fade that group, never its children.
    Mapped hops Restore a product already parented in the substrate slot;
    phase hops only fade the right-hand products.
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
        self._reactant_mobs: list = []
        self._reactant_molecules: list = []
        self.stage: VGroup | None = None
        self._slot_product: Molecule | None = None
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
            mapped = beat.mapped
            partners = (
                tuple(
                    mob
                    for mob in self._reactant_molecules
                    if mob is not self.molecule
                )
                if mapped
                else ()
            )
            reactant_clock = [
                *reactant_track(
                    self.equation,
                    self.molecule,
                    beat.step,
                    mutate=mapped,
                    partners=partners,
                ),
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
            products = [
                *self.equation.pulse(*self.equation.product_keys),
                *[Restore(item) for item in self._product_items],
            ]
            if self._slot_product is not None:
                products.append(Restore(self._slot_product))
                products.append(_fade_child(self.molecule))
            scene.play(
                *products,
                *hooks.products(self, beat),
                run_time=run_time,
            )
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
            shown.append(FadeIn(self.stage))
        shown.extend(overlay.intro(scene, self))
        if shown:
            scene.play(*shown, run_time=intro_time)
        if show_graph and self.pathway.states:
            scene.play(
                *self.graph.focus_state(self.pathway.states[0].key),
                run_time=0.35,
            )

    def _present(self, scene, beat: PathwayBeat, *, stage_time: float) -> None:
        restage = self._step_key != beat.step.key or not _same_graph(
            self.molecule.term if self.molecule is not None else None,
            beat.substrate,
        )
        if not restage:
            return
        outgoing = self.stage
        self._stage_step(beat.step)
        if outgoing is None:
            scene.play(FadeIn(self.stage), run_time=stage_time)
            return
        scene.play(FadeOut(outgoing), FadeIn(self.stage), run_time=stage_time)
        remove = getattr(scene, "remove", None)
        roots = getattr(scene, "mobjects", None)
        if callable(remove) and roots is not None and outgoing in roots:
            remove(outgoing)

    def _stage_step(self, step: Step) -> None:
        self.equation = self._make_equation(step)
        self.gallery, self.molecule, self._reactant_mobs, self._product_items = (
            self._make_gallery(step)
        )
        packed = VGroup(self.gallery, self.equation).arrange(DOWN, buff=0.38)
        if packed.width > 12.6:
            packed.scale_to_fit_width(12.6)
        if packed.height > 6.4:
            packed.scale_to_fit_height(6.4)
        packed.move_to([0.0, 0.7, 0.0])
        self.stage = packed
        self._install_slot_product(step)
        for item in self._product_items:
            item.save_state()
            item.fade(1)
        if self._slot_product is not None:
            self._slot_product.save_state()
            self._slot_product.fade(1)
        self._step_key = step.key

    def _host_of(self, molecule: Molecule) -> VGroup:
        if self.gallery is None:
            raise RuntimeError("PathwayPlayer gallery is missing")
        for group in self.gallery.get_family():
            children = getattr(group, "submobjects", None)
            if children and molecule in children:
                return group
        raise RuntimeError("substrate is not in the gallery")

    def _install_slot_product(self, step: Step) -> None:
        """Parent the mapped product in the substrate slot before any ``play()``."""
        self._slot_product = None
        if not step.mapping or self.molecule is None:
            return
        overlay = self._make_species_molecule(step.product)
        source = self.molecule
        if overlay.width > 1e-6 and source.width > 1e-6:
            overlay.scale(source.width / overlay.width)
        align_mapped(overlay, source, step.mapping)
        self._host_of(source).add(overlay)
        self._slot_product = overlay

    def _make_equation(self, step: Step) -> ChemicalEquation:
        equation = ChemicalEquation.from_step(
            step,
            include_phase=self.include_phase,
            font_size=self.equation_font_size,
        )
        if equation.width > 12.4:
            equation.scale_to_fit_width(12.4)
        return equation

    def _make_species_molecule(self, term: Term) -> Molecule:
        molecule = Molecule(
            term, target_span=self.gallery_span, min_source_span=2.2
        )
        max_height = 2.45
        if molecule.height > max_height:
            molecule.scale(max_height / molecule.height)
        return molecule

    def _make_gallery(self, step: Step) -> tuple[VGroup, Molecule, list, list]:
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
        reactant_row, _ = self._plus_row(reactant_items)
        product_row, product_pluses = self._plus_row(product_items)
        arrow = Text("→", font_size=32, color=self.palette.ink)
        row = VGroup(*reactant_row, arrow, *product_row).arrange(RIGHT, buff=0.28)
        max_width = 12.6 if self._graph is None else 6.6
        if row.width > max_width:
            row.scale_to_fit_width(max_width)
        if row.height > 4.6:
            row.scale_to_fit_height(4.6)
        self._reactant_molecules = reactant_mols
        substrate = next(
            molecule
            for molecule, term in zip(reactant_mols, step.reactants)
            if term.key == step.substrate.key
        )
        return row, substrate, [*reactant_row, arrow], [*product_pluses, *product_items]

    def _plus_row(self, items: list, *, hidden: bool = False) -> tuple[list, list]:
        row: list = []
        pluses: list = []
        for index, item in enumerate(items):
            if index:
                plus = Text("+", font_size=28, color=self.palette.ink)
                if hidden:
                    plus.set_opacity(0)
                row.append(plus)
                pluses.append(plus)
            row.append(item)
        return row, pluses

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
