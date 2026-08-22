"""Animate a domain :class:`~chemanimate.models.chemistry.Step` on a drawable molecule."""

from __future__ import annotations

import numpy as np
from manim import CurvedArrow, FadeIn, FadeOut, Indicate, VGroup

from chemanimate.drawing.molecule import Molecule
from chemanimate.models.chemistry import Step
from chemanimate.styles import PRESENTATION_PALETTE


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
    stroke = color or PRESENTATION_PALETTE.active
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
) -> list:
    """Animations that show ``step`` on a reactant :class:`Molecule`.

    Highlights atoms that change charge or hydrogen count, flashes bonds that
    form, break, or change order, fades charge badges that disappear, and
    fades in electron-push arrows. Arrows are returned as their own mobjects;
    the caller plays the list and Manim introduces them. Timing stays in the
    Scene.
    """
    stroke = color or PRESENTATION_PALETTE.active
    anims: list = []
    targets = VGroup(
        *(
            molecule.atom(index)
            for index in _focus_atoms(step)
            if molecule.has_atom(index)
        )
    )
    if len(targets):
        anims.append(Indicate(targets, color=stroke, scale_factor=1.12))

    for change in step.atom_changes:
        badge = molecule.charge_badge(change.atom)
        if badge is None:
            continue
        if change.charge_to == 0:
            anims.append(FadeOut(badge))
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

    arrows = electron_arrows(molecule, step, color=stroke)
    if len(arrows):
        anims.append(FadeIn(arrows))
    return anims


__all__ = ["electron_arrows", "step_animations"]
