"""Shared lattice drawing used by more than one demo."""

from __future__ import annotations

import numpy as np
from manim import Circle, DashedLine, Line, Polygon, VGroup

from chemanimate.demos.mescaline import DIHYDROGEN_CITRATE_SMILES, MESCALINIUM_SMILES
from chemanimate.models import Molecule
from chemanimate.styles import PRESENTATION_PALETTE


class WaterGlyph(VGroup):
    """Compact H–O–H cartoon used as lattice water of crystallization."""

    def __init__(self, *, scale: float = 0.32, opacity: float = 1.0, **kwargs) -> None:
        super().__init__(**kwargs)
        oxygen = Circle(
            radius=0.22,
            color=PRESENTATION_PALETTE.anion,
            fill_color=PRESENTATION_PALETTE.anion,
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        hydrogen = Circle(
            radius=0.12,
            color=PRESENTATION_PALETTE.ink,
            fill_color=PRESENTATION_PALETTE.ink,
            fill_opacity=1.0,
            stroke_width=1.0,
        )
        theta = np.deg2rad(52.25)
        bond = 0.38
        h1 = hydrogen.copy().move_to([-bond * np.sin(theta), bond * np.cos(theta), 0])
        h2 = hydrogen.copy().move_to([bond * np.sin(theta), bond * np.cos(theta), 0])
        body = VGroup(
            Line(
                oxygen.get_center(),
                h1.get_center(),
                color=PRESENTATION_PALETTE.ink,
                stroke_width=2.0,
            ),
            Line(
                oxygen.get_center(),
                h2.get_center(),
                color=PRESENTATION_PALETTE.ink,
                stroke_width=2.0,
            ),
            h1,
            h2,
            oxygen,
        )
        body.scale(scale / 0.35)
        self.oxygen = oxygen
        self.add(body)
        self.set_opacity(opacity)


def contact(left, right, color: str = PRESENTATION_PALETTE.contact) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=2.0,
        dash_length=0.12,
    )


def hbond(left, right, color: str = PRESENTATION_PALETTE.aqua) -> DashedLine:
    return DashedLine(
        left.get_center(),
        right.get_center(),
        color=color,
        stroke_width=1.8,
        dash_length=0.08,
    )


def ion_pair(*, mes_span: float, cit_span: float, separation: float) -> VGroup:
    cation = Molecule(MESCALINIUM_SMILES, target_span=mes_span)
    anion = Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=cit_span)
    cation.move_to([-separation / 2, 0, 0])
    anion.move_to([separation / 2, 0, 0])
    pair = VGroup(cation, anion, contact(cation, anion))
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
        color=PRESENTATION_PALETTE.frame,
        stroke_width=1.6,
    )
    outline.move_to(mobject.get_center())
    return outline


def repeat_cell(*, mes_span: float = 1.55, cit_span: float = 1.45, water_scale: float = 0.26) -> VGroup:
    """Two salt pairs sharing three waters: 2 × 1.5 H2O = 3 H2O."""

    left = ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
    right = ion_pair(mes_span=mes_span, cit_span=cit_span, separation=2.55)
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
        hbond(waters[0], left.cation),
        hbond(waters[0], right.anion),
        hbond(waters[1], left.anion),
        hbond(waters[2], right.cation),
    )
    cell = VGroup(left, right, bonds, waters)
    cell.left = left
    cell.right = right
    cell.waters = waters
    return cell


__all__ = [
    "WaterGlyph",
    "cell_outline",
    "contact",
    "hbond",
    "ion_pair",
    "repeat_cell",
]
