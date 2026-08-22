"""Animate a domain :class:`~chemanimate.models.chemistry.Step` on a drawable molecule."""

from __future__ import annotations

import numpy as np
from manim import CurvedArrow, FadeOut, Indicate, ReplacementTransform, Restore, VGroup
from manim.animation.transform_matching_parts import TransformMatchingAbstractBase

from chemanimate.drawing.molecule import Molecule
from chemanimate.models.chemistry import AtomMap, Step
from chemanimate.styles import PALETTE

_MORPH_KEY = "_chemanimate_morph_key"


def _fade_child(mobject) -> FadeOut:
    """Fade a submobject without ``scene.remove``, which dissolves parent groups."""
    anim = FadeOut(mobject)
    anim.remover = False
    return anim


def _anchor(molecule: Molecule, indices: tuple[int, ...]) -> np.ndarray:
    positions = molecule.atom_positions
    points = [positions[index] for index in indices]
    return sum(points) / len(points)


def _focus_atoms(step: Step) -> tuple[int, ...]:
    ordered: list[int] = []
    for change in step.atom_changes:
        if change.atom not in ordered:
            ordered.append(change.atom)
    if ordered:
        return tuple(ordered)
    for item in step.mapping:
        if item.map_number is not None and item.reactant_index not in ordered:
            ordered.append(item.reactant_index)
    return tuple(ordered)


def electron_arrows(
    molecule: Molecule,
    step: Step,
    *,
    color: str | None = None,
) -> VGroup:
    """Curved arrows for ``step.pushes``. Same-atom pushes are skipped."""
    stroke = color or PALETTE.active
    arrows = VGroup()
    for push in step.pushes:
        start = _anchor(molecule, push.source)
        end = _anchor(molecule, push.target)
        if float(np.linalg.norm((end - start)[:2])) < 1e-6:
            continue
        arrows.add(
            CurvedArrow(
                start,
                end,
                color=stroke,
                stroke_width=2.5,
            )
        )
    return arrows


def step_animations(
    molecule: Molecule,
    step: Step,
    *,
    color: str | None = None,
    mutate: bool = True,
) -> list:
    """Animations that show ``step`` on a reactant :class:`Molecule`.

    Highlights atoms that change charge or hydrogen count, flashes bonds that
    form, break, or change order, fades charge badges that disappear, and
    fades in electron-push arrows. Charge fades and arrows stay on
    ``molecule`` so a gallery parent can fade as a unit. Pass
    ``mutate=False`` for phase hops that should not rewrite the reactant.
    """
    stroke = color or PALETTE.active
    anims: list = []
    # Indicate each existing child. Wrapping them in a new VGroup makes
    # Manim scene.add that group, which dissolves the parent gallery.
    for index in _focus_atoms(step):
        if molecule.has_atom(index):
            anims.append(
                Indicate(
                    molecule.atom(index),
                    color=stroke,
                    scale_factor=1.12,
                )
            )

    if mutate:
        for change in step.atom_changes:
            badge = molecule.charge_badge(change.atom)
            if badge is None:
                continue
            if change.charge_to == 0:
                anims.append(_fade_child(badge))
            elif change.charge_from != change.charge_to:
                anims.append(Indicate(badge, color=stroke))

    for bond in step.bond_changes:
        if molecule.has_bond(bond.begin, bond.end):
            anims.append(
                Indicate(
                    molecule.bond(bond.begin, bond.end),
                    color=stroke,
                    scale_factor=1.06,
                )
            )

    if mutate:
        arrows = electron_arrows(molecule, step, color=stroke)
        if len(arrows):
            molecule.add(arrows)
            arrows.save_state()
            arrows.set_opacity(0)
            anims.append(Restore(arrows))
    return anims


def align_mapped(
    product: Molecule,
    reactant: Molecule,
    mapping: tuple[AtomMap, ...],
) -> None:
    """Rigidly overlay ``product`` onto ``reactant`` using mapped atoms.

    Rotation and optional reflection are chosen to minimize mapped-atom RMSD
    so a mirrored RDKit layout still interpolates in place.
    """
    pairs = [
        (item.reactant_index, item.product_index)
        for item in mapping
        if reactant.has_atom(item.reactant_index) and product.has_atom(item.product_index)
    ]
    if not pairs:
        return
    source = np.array([product.atom(prod).get_center()[:2] for _, prod in pairs])
    target = np.array([reactant.atom(react).get_center()[:2] for react, _ in pairs])
    source_center = source.mean(axis=0)
    target_center = target.mean(axis=0)
    centered = source - source_center
    wanted = target - target_center
    if len(pairs) >= 2 and float(np.linalg.norm(centered)) > 1e-8:
        covariance = centered.T @ wanted
        rotation = _best_overlay(centered, wanted, covariance)
        matrix = np.eye(3)
        matrix[:2, :2] = rotation
        product.apply_matrix(
            matrix,
            about_point=np.array([source_center[0], source_center[1], 0.0]),
        )
    product.shift(
        np.array(
            [target_center[0] - source_center[0], target_center[1] - source_center[1], 0.0]
        )
    )


def _best_overlay(
    centered: np.ndarray, wanted: np.ndarray, covariance: np.ndarray
) -> np.ndarray:
    def rotation_from(u: np.ndarray, vt: np.ndarray, *, proper: bool) -> np.ndarray:
        vt = vt.copy()
        rotation = vt.T @ u.T
        if proper and np.linalg.det(rotation) < 0:
            vt[1] *= -1
            rotation = vt.T @ u.T
        return rotation

    def rmsd(rotation: np.ndarray) -> float:
        fitted = centered @ rotation.T
        return float(np.mean(np.sum((fitted - wanted) ** 2, axis=1)))

    u, _, vt = np.linalg.svd(covariance)
    proper = rotation_from(u, vt, proper=True)
    reflected = rotation_from(u, vt, proper=False)
    if rmsd(reflected) + 1e-12 < rmsd(proper):
        return reflected
    return proper


def _tag_morph_keys(
    reactant: Molecule, product: Molecule, mapping: tuple[AtomMap, ...]
) -> None:
    product_of = {item.reactant_index: item.product_index for item in mapping}
    for item in mapping:
        key = ("atom", item.reactant_index, item.product_index)
        if reactant.has_atom(item.reactant_index):
            setattr(reactant.atom(item.reactant_index), _MORPH_KEY, key)
        if product.has_atom(item.product_index):
            setattr(product.atom(item.product_index), _MORPH_KEY, key)
    for begin, end in reactant.bond_pairs:
        if begin not in product_of or end not in product_of:
            continue
        pair = tuple(sorted((product_of[begin], product_of[end])))
        if not product.has_bond(*pair):
            continue
        key = ("bond", tuple(sorted((begin, end))))
        setattr(reactant.bond(begin, end), _MORPH_KEY, key)
        setattr(product.bond(*pair), _MORPH_KEY, key)
    if reactant.caption_mobject is not None and product.caption_mobject is not None:
        setattr(reactant.caption_mobject, _MORPH_KEY, "caption")
        setattr(product.caption_mobject, _MORPH_KEY, "caption")


def _morph_parts(molecule: Molecule) -> list:
    parts = [
        molecule.atom(index)
        for index in molecule.atom_indices
        if molecule.has_atom(index)
    ]
    parts.extend(
        molecule.bond(begin, end)
        for begin, end in molecule.bond_pairs
        if molecule.has_bond(begin, end)
    )
    if molecule.caption_mobject is not None:
        parts.append(molecule.caption_mobject)
    return parts


class TransformMatchingAtoms(TransformMatchingAbstractBase):
    """Morph one :class:`Molecule` into another using an atom map."""

    def __init__(
        self,
        reactant: Molecule,
        product: Molecule,
        mapping: tuple[AtomMap, ...],
        **kwargs,
    ) -> None:
        self._reactant = reactant
        self._product = product
        _tag_morph_keys(reactant, product, mapping)
        super().__init__(reactant, product, **kwargs)
        for anim in self.animations:
            if isinstance(anim, FadeOut):
                anim.remover = False

    def clean_up_from_scene(self, scene) -> None:
        """Put the product in the reactant's parent slot.

        The base class ``scene.remove`` / ``scene.add`` dissolves a gallery
        ``VGroup`` and leaves the product as a scene-level orphan.
        """
        for anim in self.animations:
            anim.interpolate(0)
        fade_copies = [mob for mob in self.to_remove if mob is not self._reactant]
        remove = getattr(scene, "remove", None)
        if callable(remove) and fade_copies:
            remove(*fade_copies)
        replace = getattr(scene, "replace", None)
        if callable(replace):
            try:
                replace(self._reactant, self._product)
                return
            except ValueError:
                pass
        add = getattr(scene, "add", None)
        if callable(add):
            add(self._product)

    @staticmethod
    def get_mobject_parts(mobject) -> list:
        if isinstance(mobject, Molecule):
            return _morph_parts(mobject)
        return list(mobject.submobjects)

    @staticmethod
    def get_mobject_key(mobject) -> object:
        return getattr(mobject, _MORPH_KEY, ("unmapped", id(mobject)))


def mapped_morph(reactant: Molecule, product: Molecule, step: Step) -> list:
    """Morph ``reactant`` into ``product`` using ``step.mapping``.

    Mapped atoms and bonds interpolate onto each other after a rigid overlay.
    Unmapped pieces fade. Phase hops with no map still
    :class:`~manim.ReplacementTransform` by identity.
    """
    if not step.mapping:
        return [ReplacementTransform(reactant, product)]
    align_mapped(product, reactant, step.mapping)
    return [TransformMatchingAtoms(reactant, product, step.mapping)]


__all__ = [
    "TransformMatchingAtoms",
    "align_mapped",
    "electron_arrows",
    "mapped_morph",
    "step_animations",
]
