"""Walk a compiled pathway with synchronized graph, equation, and molecule tracks.

The Scene owns camera and optional scenery. This player owns anything keyed
off a :class:`~chemanimate.models.chemistry.Step`.
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    LEFT,
    Restore,
    RIGHT,
    Text,
    Transform,
    VGroup,
    VMobject,
)

from chemanimate.drawing.equation import ChemicalEquation
from chemanimate.drawing.molecule import Molecule, draw_ionic_contact, orient_ions_in_row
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
    PathwayBeat,
    ReactionNetwork,
    compile_pathway_beats,
)
from chemanimate.drawing.styles import PALETTE, Palette


def _same_graph(drawn: Term | None, term: Term) -> bool:
    return drawn is not None and drawn.structure_smiles == term.structure_smiles


def _fade_ionic_contacts(molecule: Molecule) -> list:
    """Fade dotted ion contacts in place. Do not FadeOut the parent VGroup."""
    anims = []
    for begin, end in molecule._ionic_pairs:
        if not molecule.has_ionic_contact(begin, end):
            continue
        contact = molecule.ionic_contact(begin, end)
        dots = [
            mob
            for mob in contact.get_family()
            if mob is not contact
        ] or [contact]
        anims.extend(_fade_child(mob) for mob in dots)
    return anims


def _separate_ion_fragments(molecule: Molecule, *, distance: float = 0.85) -> list:
    """Move anion pieces away from the cation. Do not wrap them in a new VGroup."""
    from rdkit import Chem

    by_index = {atom.index: atom for atom in molecule._atom_records}
    anims = []
    cations: list[list[int]] = []
    anions: list[list[int]] = []
    for members in Chem.GetMolFrags(molecule.rdkit_mol):
        net = sum(by_index[index].formal_charge for index in members)
        if net > 0:
            cations.append(list(members))
        elif net < 0:
            anions.append(list(members))
    if not cations:
        return anims
    cation_center = np.mean([by_index[index].position for index in cations[0]], axis=0)
    member_sets = [set(members) for members in anions]
    for members, member_set in zip(anions, member_sets):
        anion_center = np.mean([by_index[index].position for index in members], axis=0)
        direction = anion_center - cation_center
        direction[2] = 0.0
        norm = float(np.linalg.norm(direction))
        if norm < 1e-6:
            direction = np.array([1.0, 0.0, 0.0])
            norm = 1.0
        delta = direction / norm * distance
        shifted = set()
        for index in members:
            if not molecule.has_atom(index):
                continue
            mob = molecule.atom(index)
            if id(mob) in shifted:
                continue
            shifted.add(id(mob))
            anims.append(Transform(mob, mob.copy().shift(delta)))
        for bond in molecule._bond_records:
            if bond.begin not in member_set or bond.end not in member_set:
                continue
            if not molecule.has_bond(bond.begin, bond.end):
                continue
            mob = molecule.bond(bond.begin, bond.end)
            if id(mob) in shifted:
                continue
            shifted.add(id(mob))
            anims.append(Transform(mob, mob.copy().shift(delta)))
    return anims


def reactant_track(
    equation: ChemicalEquation,
    molecule: Molecule,
    step: Step,
    *,
    mutate: bool = True,
    partners: tuple[Molecule, ...] = (),
) -> list:
    """Mapped chemistry or dissolution on the substrate molecule."""
    if step.kind == "dissolution":
        return [
            *_fade_ionic_contacts(molecule),
            *_separate_ion_fragments(molecule),
        ]
    return list(step_animations(molecule, step, mutate=mutate))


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


def _opposite_charge_centers(
    cation: Molecule, anion: Molecule
) -> tuple[np.ndarray, np.ndarray] | None:
    """Closest charged-atom anchors on two already-placed gallery species."""
    best: tuple[np.ndarray, np.ndarray] | None = None
    best_span = float("inf")
    for plus in cation._atom_records:
        if plus.formal_charge <= 0 or not cation.has_atom(plus.index):
            continue
        start = cation.atom(plus.index).get_center()
        for minus in anion._atom_records:
            if minus.formal_charge >= 0 or not anion.has_atom(minus.index):
                continue
            end = anion.atom(minus.index).get_center()
            span = float(np.linalg.norm(start - end))
            if span < best_span:
                best_span = span
                best = (start, end)
    return best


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
    walk.     When an equation is staged, every reactant and product is also
    drawn as a :class:`~chemanimate.drawing.molecule.Molecule`. Chemistry
    lives in one ``stage`` group; hops fade that group, never its children.
    Mapped hops Restore a product already parented in the substrate slot;
    phase hops only fade the right-hand products. Dissolution fades ionic
    contacts on the solid, then Restores the free ions. Opposite-charge
    product ions get a dotted contact that Restores with those products.
    Pass ``depict="rdkit"`` to swap the gallery for one RDKit reaction
    SVG per hop (static scheme, no per-atom morph or dock).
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
        depict: str = "manim",
    ) -> None:
        for state in pathway.states:
            network.state(state.key)
        for transition in pathway.transitions:
            network.transition(transition.key)
        if depict not in ("manim", "rdkit"):
            raise ValueError(f"depict must be 'manim' or 'rdkit', got {depict!r}")
        self.network = network
        self.pathway = pathway
        self.palette = palette or PALETTE
        self.include_phase = include_phase
        self.molecule_span = molecule_span
        self.gallery_span = gallery_span
        self.equation_font_size = equation_font_size
        self.depict = depict
        self.beats = compile_pathway_beats(pathway)
        self._layout = layout
        self._graph: ReactionNetworkMobject | None = None
        self.equation: ChemicalEquation | None = None
        self.molecule: Molecule | None = None
        self.gallery: VMobject | None = None
        self._product_items: list = []
        self._reactant_mobs: list = []
        self._reactant_molecules: list = []
        self._product_molecules: list = []
        self.stage: VGroup | None = None
        self._slot_product: Molecule | None = None
        self._ionic_items: list = []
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
        run_time: float = 1.8,
        stage_time: float = 0.7,
        intro_time: float = 1.2,
        hold_time: float = 0.0,
        outro: bool = True,
    ) -> None:
        """Walk every hop on ``scene``. Timing stays here; chemistry stays on the Step."""
        hooks = overlay or PathwayOverlay()
        if show_graph:
            self.prepare()
        self._intro(scene, hooks, show_graph=show_graph, intro_time=intro_time)
        for beat in self.beats:
            self._present(scene, beat, stage_time=stage_time)
            if self.stage is None:
                raise RuntimeError("PathwayPlayer hop is missing a stage")
            hooks.present(scene, self, beat)
            if self.depict == "rdkit":
                self._play_rdkit_hop(
                    scene,
                    beat,
                    hooks,
                    show_graph=show_graph,
                    run_time=run_time,
                    hold_time=hold_time,
                )
                continue
            if self.equation is None or self.molecule is None:
                raise RuntimeError("PathwayPlayer hop is missing an equation or molecule")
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
            if reactant_clock:
                scene.play(*reactant_clock, run_time=run_time)
            products = [
                *[Restore(item) for item in self._product_items],
                *[Restore(item) for item in self._ionic_items],
            ]
            if self._slot_product is not None:
                products.append(Restore(self._slot_product))
                products.append(_fade_child(self.molecule))
            elif beat.step.kind == "dissolution":
                products.append(_fade_child(self.molecule))
            scene.play(
                *products,
                *hooks.products(self, beat),
                run_time=run_time,
            )
            wait = getattr(scene, "wait", None)
            if hold_time and callable(wait):
                wait(hold_time)
        if outro and self._graph is not None:
            scene.play(*self.graph.unfocus(), run_time=0.35)

    def _play_rdkit_hop(
        self,
        scene,
        beat: PathwayBeat,
        overlay: PathwayOverlay,
        *,
        show_graph: bool,
        run_time: float,
        hold_time: float,
    ) -> None:
        """Fade already swapped the scheme. Ride overlay/graph clocks only."""
        clocks = [*overlay.reactants(self, beat)]
        if show_graph:
            clocks = [
                *self.graph.focus_state(beat.target.key),
                self.graph.animate_transition(beat.transition.key, run_time=run_time),
                *clocks,
            ]
        if clocks:
            scene.play(*clocks, run_time=run_time)
        products = list(overlay.products(self, beat))
        if products:
            scene.play(*products, run_time=run_time)
        wait = getattr(scene, "wait", None)
        if hold_time and callable(wait):
            wait(hold_time)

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
        restage = self._step_key != beat.step.key
        if self.depict != "rdkit" and not restage:
            restage = not _same_graph(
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
        if self.depict == "rdkit":
            self._stage_rdkit_step(step)
            return
        self.gallery, self.molecule, self._reactant_mobs, self._product_items = (
            self._make_gallery(step)
        )
        packed = VGroup(self.gallery, self.equation).arrange(DOWN, buff=0.38)
        if packed.height > 7.2:
            packed.scale_to_fit_height(7.2)
        packed.move_to([0.0, 0.7, 0.0])
        self.stage = packed
        self._install_slot_product(step)
        self._install_gallery_ionic(step)
        for item in self._product_items:
            item.save_state()
            item.fade(1)
        if self._slot_product is not None:
            self._slot_product.save_state()
            self._slot_product.fade(1)
        for item in self._ionic_items:
            item.save_state()
            item.fade(1)
        self._step_key = step.key

    def _stage_rdkit_step(self, step: Step) -> None:
        from chemanimate.drawing.rdkit_scheme import RdkitTransition

        scheme = RdkitTransition(step)
        max_width = 12.6 if self._graph is None else 6.6
        if scheme.width > max_width:
            scheme.scale_to_fit_width(max_width)
        if scheme.height > 5.4:
            scheme.scale_to_fit_height(5.4)
        packed = VGroup(scheme, self.equation).arrange(DOWN, buff=0.32)
        if packed.height > 7.2:
            packed.scale_to_fit_height(7.2)
        packed.move_to([0.0, 0.7, 0.0])
        self.gallery = scheme
        self.molecule = None
        self._reactant_mobs = []
        self._product_items = []
        self._reactant_molecules = []
        self._product_molecules = []
        self._slot_product = None
        self._ionic_items = []
        self.stage = packed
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

    def _install_gallery_ionic(self, step: Step) -> None:
        """Dashed-looking ion pair between opposite-charge product species.

        Parent the dotted stroke on ``stage`` at build time. Dissolution
        breaks contacts on the solid instead of drawing new ones here.
        """
        self._ionic_items = []
        if step.kind == "dissolution" or self.stage is None:
            return
        cations = [mol for mol in self._product_molecules if mol.net_charge > 0]
        anions = [mol for mol in self._product_molecules if mol.net_charge < 0]
        for cation in cations:
            for anion in anions:
                points = _opposite_charge_centers(cation, anion)
                if points is None:
                    continue
                line = draw_ionic_contact(*points)
                self.stage.add(line)
                self._ionic_items.append(line)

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
        orient_ions_in_row(reactant_mols)
        orient_ions_in_row(product_mols)
        reactant_items = [
            _species_item(molecule, term)
            for molecule, term in zip(reactant_mols, step.reactants)
        ]
        product_items = [
            _species_item(molecule, term)
            for molecule, term in zip(product_mols, step.products)
        ]
        reactant_parts, _ = self._plus_row(reactant_items)
        product_parts, product_pluses = self._plus_row(product_items)
        arrow = Text("→", font_size=32, color=self.palette.ink)
        reactant_line = VGroup(*reactant_parts).arrange(RIGHT, buff=0.28)
        product_line = VGroup(*product_parts).arrange(RIGHT, buff=0.28)
        max_width = 12.6 if self._graph is None else 6.6
        inline = reactant_line.width + arrow.width + product_line.width + 0.56
        if inline > max_width:
            gallery = VGroup(reactant_line, arrow, product_line).arrange(
                DOWN, buff=0.32
            )
        else:
            gallery = VGroup(reactant_line, arrow, product_line).arrange(
                RIGHT, buff=0.28
            )
        if gallery.width > max_width:
            gallery.scale_to_fit_width(max_width)
        if gallery.height > 5.4:
            gallery.scale_to_fit_height(5.4)
        self._reactant_molecules = reactant_mols
        self._product_molecules = product_mols
        substrate = next(
            molecule
            for molecule, term in zip(reactant_mols, step.reactants)
            if term.key == step.substrate.key
        )
        return (
            gallery,
            substrate,
            [*reactant_parts, arrow],
            [*product_pluses, *product_items],
        )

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
