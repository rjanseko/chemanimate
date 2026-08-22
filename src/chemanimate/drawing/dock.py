"""Dock cations onto carboxylate receiver oxygens.

The hemifumarate cartoon puts two MesH⁺ on the left and a tilted Fum²⁻ on the
right, assigns each O⁻ a cation, then drops Fum onto the packing axis while
the cations start turning and sliding in. The Scene supplies Terms; this
module is the Manim view. One ``stage`` root; never wrap already-parented
children in a new ``VGroup`` for ``scene.add`` / ``Indicate``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import Circle, DOWN, FadeIn, Restore, Text, Transform, VGroup

from chemanimate.drawing.molecule import Molecule, draw_ionic_contact, face_charge_along
from chemanimate.drawing.step import _fade_child
from chemanimate.models.chemistry import (
    Term,
    contact_support,
    pair_by_axis,
    receiver_oxygen_indices,
)
from chemanimate.drawing.styles import ASSIGN_RING_RADIUS, IONIC_DOCK_DISTANCE, PALETTE

# Intro: Fum²⁻ is tilted and high on the right. Settle rotates it onto the x
# axis, drops it, and brings the docked salt to the origin while the cations
# start turning and sliding toward the packed contacts.
ANION_INTRO_ANGLE = -0.5 * np.pi
ANION_INTRO_LIFT = 0.55
APPROACH_DURING_SETTLE = 0.32


@dataclass(frozen=True)
class DockMotion:
    """Rotate about the + charge so C→N opposes C→O, then slide + onto −."""

    site_index: int
    angle: float
    about_point: np.ndarray
    shift: np.ndarray


@dataclass(frozen=True)
class DockAssignment:
    cation: Molecule
    site_index: int
    oxygen_index: int


def _xy(point) -> np.ndarray:
    arr = np.asarray(point, dtype=float)
    return np.array([float(arr[0]), float(arr[1]), 0.0])


def live_atom_point(molecule: Molecule, index: int) -> np.ndarray:
    """Screen position of the element disk (not the atom group with its charge)."""
    return _xy(molecule.atom_center(index))


def live_charge_point(molecule: Molecule, index: int) -> np.ndarray:
    """Center of the + / − disk, else the element disk."""
    badge = molecule.charge_badge(index)
    if badge is not None:
        return _xy(badge.get_center())
    return live_atom_point(molecule, index)


def live_approach(molecule: Molecule, index: int) -> np.ndarray:
    """C→N / C→O unit vector from live mobject centers."""
    support = contact_support(
        molecule._atom_records, molecule._bond_records, index
    )
    site = live_atom_point(molecule, index)
    if support is not None and molecule.has_atom(support):
        origin = live_atom_point(molecule, support)
    else:
        origin = _xy(molecule.get_center())
    vec = site - origin
    vec[2] = 0.0
    norm = float(np.linalg.norm(vec))
    if norm < 1e-6:
        return np.array([1.0, 0.0, 0.0])
    return vec / norm


def charge_site_index(molecule: Molecule) -> int:
    charged = [
        atom
        for atom in molecule._atom_records
        if atom.formal_charge * molecule.net_charge > 0 and molecule.has_atom(atom.index)
    ]
    if not charged:
        raise ValueError("Molecule has no charged site to dock")
    origin = _xy(molecule.get_center())
    facing = np.array([1.0, 0.0, 0.0]) if molecule.net_charge > 0 else np.array([-1.0, 0.0, 0.0])
    site = max(
        charged,
        key=lambda atom: float(
            np.dot(live_atom_point(molecule, atom.index)[:2] - origin[:2], facing[:2])
        ),
    )
    return site.index


def spread_charge_axis(molecule: Molecule, axis) -> None:
    """Rotate so opposite-charge sites spread along ``axis`` (fumarate O⁻···O⁻)."""
    charged = [
        atom
        for atom in molecule._atom_records
        if atom.formal_charge != 0 and molecule.has_atom(atom.index)
    ]
    if len(charged) < 2:
        return
    vec = live_atom_point(molecule, charged[1].index) - live_atom_point(
        molecule, charged[0].index
    )
    vec[2] = 0.0
    if float(np.linalg.norm(vec)) < 1e-6:
        return
    target = _xy(axis)
    angle = float(np.arctan2(target[1], target[0]) - np.arctan2(vec[1], vec[0]))
    molecule.rotate(angle, about_point=molecule.get_center())


def layout_salt_dock(
    cations: list[Molecule],
    anion: Molecule,
    *,
    left_x: float = -3.45,
    right_x: float = 3.15,
    buff: float = 0.48,
) -> VGroup:
    """Stack cations on the left (C→N right), anion on the right (O⁻ along x)."""
    for cation in cations:
        face_charge_along(cation, (1.0, 0.0))
    spread_charge_axis(anion, (1.0, 0.0))
    column = VGroup(*cations).arrange(DOWN, buff=buff)
    column.move_to([left_x, 0.0, 0.0])
    anion.move_to([right_x, 0.0, 0.0])
    return VGroup(column, anion)


def raise_anion_for_intro(
    anion: Molecule,
    *,
    lift: float = ANION_INTRO_LIFT,
    angle: float = ANION_INTRO_ANGLE,
) -> None:
    """Tilt Fum²⁻ off the packing axis and lift it for the settle beat."""
    anion.rotate(angle, about_point=anion.get_center())
    anion.shift(np.array([0.0, lift, 0.0]))


def anion_settled_copy(
    anion: Molecule,
    *,
    lift: float = ANION_INTRO_LIFT,
    angle: float = ANION_INTRO_ANGLE,
) -> Molecule:
    """Packed pose: undo :func:`raise_anion_for_intro` on a detached copy."""
    settled = anion.copy()
    settled.shift(np.array([0.0, -lift, 0.0]))
    settled.rotate(-angle, about_point=settled.get_center())
    return settled


def dock_assignments(
    cations: list[Molecule], anion: Molecule
) -> tuple[DockAssignment, ...]:
    """Give each cation the receiver oxygen at the matching height."""
    oxygens = receiver_oxygen_indices(anion._atom_records)
    if len(oxygens) != len(cations):
        raise ValueError(
            f"Need {len(cations)} receiver oxygens; anion has {len(oxygens)}"
        )
    sites = [charge_site_index(cation) for cation in cations]
    donors = [live_atom_point(cation, site) for cation, site in zip(cations, sites)]
    receivers = [live_atom_point(anion, index) for index in oxygens]
    chosen = pair_by_axis(
        donors,
        receivers,
        axis=1,
        receiver_axis=0,
        reverse=True,
        receiver_reverse=False,
    )
    return tuple(
        DockAssignment(
            cation=cation,
            site_index=site,
            oxygen_index=oxygens[receiver],
        )
        for cation, site, receiver in zip(cations, sites, chosen)
    )


def cation_dock_motion(
    cation: Molecule,
    anion: Molecule,
    oxygen_index: int,
    *,
    distance: float = IONIC_DOCK_DISTANCE,
) -> DockMotion:
    """Face C→N into C→O, then slide the + disk onto the − disk.

    Packing angle is the ionic approach: ammonium C→N anti-parallel to
    carboxylate C→O so the charges meet near 180°.
    """
    site_index = charge_site_index(cation)
    plus = live_charge_point(cation, site_index)
    minus = live_charge_point(anion, oxygen_index)
    cation_dir = live_approach(cation, site_index)
    anion_dir = live_approach(anion, oxygen_index)
    target = -anion_dir
    angle = float(
        np.arctan2(target[1], target[0]) - np.arctan2(cation_dir[1], cation_dir[0])
    )
    plus_final = minus + anion_dir * distance
    return DockMotion(
        site_index=site_index,
        angle=angle,
        about_point=plus.copy(),
        shift=plus_final - plus,
    )


def apply_dock_motion(cation: Molecule, motion: DockMotion) -> None:
    cation.rotate(motion.angle, about_point=motion.about_point)
    cation.shift(motion.shift)


def center_docked_targets(
    cations: list[Molecule],
    anion: Molecule,
    motions: list[DockMotion] | tuple[DockMotion, ...],
) -> tuple[Molecule, tuple[DockMotion, ...]]:
    """Shift packed Fum²⁻ and cation slides so the finished salt sits on the origin.

    Probe copies only. Do not wrap the live stage children in a new VGroup.
    """
    probes = [anion.copy()]
    for cation, motion in zip(cations, motions):
        probe = cation.copy()
        apply_dock_motion(probe, motion)
        probes.append(probe)
    delta = -_xy(VGroup(*probes).get_center())
    anion.shift(delta)
    shifted = tuple(
        DockMotion(
            site_index=motion.site_index,
            angle=motion.angle,
            about_point=motion.about_point.copy(),
            shift=motion.shift + delta,
        )
        for motion in motions
    )
    return anion, shifted


def _assignment_marker(point, color: str) -> Circle:
    marker = Circle(radius=ASSIGN_RING_RADIUS, color=color, stroke_width=5)
    marker.move_to(point)
    marker.set_fill(opacity=0)
    return marker


def _hide_overlay(mobject) -> None:
    """Leave an overlay in the tree but with no drawable stroke or fill."""
    mobject.set_opacity(0)
    mobject.set_stroke(width=0, opacity=0)
    mobject.set_fill(opacity=0)


def _species_label(molecule: Molecule, text: str) -> Text:
    """Stage sibling, not a Molecule child, so later rotates do not tilt it."""
    label = Text(text, font_size=20, color=PALETTE.ink)
    label.next_to(molecule, DOWN, buff=0.16)
    return label


def _species_tex(molecule: Molecule, fallback: str) -> str:
    if molecule.term is not None:
        return molecule.term.tex
    return fallback


class HemifumarateDock:
    """Play 2 MesH⁺ + Fum²⁻: Fum settles, levels, and centers while cations dock.

    The Scene owns chemistry Terms. Pass cations and the anion, or use
    :meth:`from_terms`.
    """

    def __init__(
        self,
        cations: list[Molecule],
        anion: Molecule,
    ) -> None:
        if not cations:
            raise ValueError("HemifumarateDock needs at least one cation")
        self.cations = cations
        self.anion = anion
        self.stage: VGroup | None = None
        self.assignments: tuple[DockAssignment, ...] = ()
        self.labels: list[Text] = []

    @classmethod
    def from_terms(
        cls,
        cation: Term,
        anion: Term,
        *,
        count: int = 2,
        target_span: float = 2.35,
    ) -> HemifumarateDock:
        """Build drawable ions from chemistry Terms."""
        return cls(
            [Molecule(cation, target_span=target_span) for _ in range(count)],
            Molecule(anion, target_span=target_span + 0.25),
        )

    def build(self) -> VGroup:
        self.stage = layout_salt_dock(self.cations, self.anion, buff=0.78)
        self.assignments = dock_assignments(self.cations, self.anion)
        raise_anion_for_intro(self.anion)
        self.labels = [
            *(_species_label(cation, _species_tex(cation, "MesH+")) for cation in self.cations),
            _species_label(self.anion, _species_tex(self.anion, "Fum^2-")),
        ]
        self.stage.add(*self.labels)
        return self.stage

    def _packed_targets(self) -> tuple[Molecule, tuple[DockMotion, ...]]:
        settled = anion_settled_copy(self.anion)
        motions = [
            cation_dock_motion(pair.cation, settled, pair.oxygen_index)
            for pair in self.assignments
        ]
        return center_docked_targets(
            [pair.cation for pair in self.assignments], settled, motions
        )

    def _assignment_markers(self) -> list:
        markers = []
        for pair in self.assignments:
            minus = live_charge_point(self.anion, pair.oxygen_index)
            plus = live_charge_point(pair.cation, pair.site_index)
            for point, color in (
                (minus, PALETTE.charge_minus),
                (plus, PALETTE.charge_plus),
            ):
                marker = _assignment_marker(point, color)
                marker.save_state()
                marker.fade(1)
                markers.append(marker)
        return markers

    def _contact_overlays(
        self, settled: Molecule, motions: tuple[DockMotion, ...]
    ) -> list:
        contacts = []
        for pair, motion in zip(self.assignments, motions):
            plus = live_charge_point(pair.cation, motion.site_index) + motion.shift
            minus = live_charge_point(settled, pair.oxygen_index)
            contact = draw_ionic_contact(plus, minus)
            contact.save_state()
            contact.fade(1)
            contacts.append(contact)
        return contacts

    def _play_assign(self, scene, markers, run_time: float) -> None:
        if not markers:
            return
        scene.play(*[Restore(marker) for marker in markers], run_time=run_time)
        scene.play(*[_fade_child(marker) for marker in markers], run_time=0.35)
        for marker in markers:
            _hide_overlay(marker)

    def _play_settle(
        self,
        scene,
        settled: Molecule,
        motions: tuple[DockMotion, ...],
        run_time: float,
    ) -> None:
        early = APPROACH_DURING_SETTLE
        scene.play(
            Transform(self.anion, settled),
            *[_fade_child(label) for label in self.labels],
            *[
                Transform(
                    pair.cation,
                    pair.cation.copy()
                    .rotate(motion.angle, about_point=motion.about_point)
                    .shift(motion.shift * early),
                )
                for pair, motion in zip(self.assignments, motions)
            ],
            run_time=run_time,
        )
        for label in self.labels:
            _hide_overlay(label)

    def _play_dock(
        self, scene, motions: tuple[DockMotion, ...], run_time: float
    ) -> None:
        early = APPROACH_DURING_SETTLE
        scene.play(
            *[
                Transform(
                    pair.cation,
                    pair.cation.copy().shift(motion.shift * (1.0 - early)),
                )
                for pair, motion in zip(self.assignments, motions)
            ],
            run_time=run_time,
        )

    def _play_contacts(self, scene, contacts) -> None:
        if contacts:
            scene.play(*[Restore(contact) for contact in contacts], run_time=0.45)

    def play(
        self,
        scene,
        *,
        intro_time: float = 0.9,
        assign_time: float = 0.8,
        settle_time: float = 1.25,
        run_time: float = 1.1,
        hold_time: float = 0.6,
    ) -> None:
        if self.stage is None:
            self.build()
        assert self.stage is not None
        settled, motions = self._packed_targets()
        markers = self._assignment_markers()
        contacts = self._contact_overlays(settled, motions)
        scene.play(FadeIn(self.stage), run_time=intro_time)
        self.stage.add(*markers, *contacts)
        self._play_assign(scene, markers, assign_time)
        self._play_settle(scene, settled, motions, settle_time)
        self._play_dock(scene, motions, run_time)
        self._play_contacts(scene, contacts)
        if hold_time > 0:
            scene.wait(hold_time)


__all__ = [
    "ANION_INTRO_ANGLE",
    "ANION_INTRO_LIFT",
    "APPROACH_DURING_SETTLE",
    "DockAssignment",
    "DockMotion",
    "HemifumarateDock",
    "anion_settled_copy",
    "apply_dock_motion",
    "cation_dock_motion",
    "center_docked_targets",
    "charge_site_index",
    "dock_assignments",
    "layout_salt_dock",
    "live_approach",
    "live_atom_point",
    "live_charge_point",
    "raise_anion_for_intro",
    "spread_charge_axis",
]
