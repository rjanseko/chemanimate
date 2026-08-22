"""Ionic contacts, salt units, water, and hydration helpers."""

from __future__ import annotations

import numpy as np
from manim import BLUE_B, DOWN, DashedLine, VGroup, Circle

from chemanimate.molecule.render import Molecule


class IonicContact(VGroup):
    """Dashed electrostatic contact between two mobjects (not a covalent bond)."""

    def __init__(
        self,
        left,
        right,
        *,
        color=BLUE_B,
        stroke_width: float = 2.0,
        dash_length: float = 0.12,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.left = left
        self.right = right
        self._color = color
        self._stroke_width = stroke_width
        self._dash_length = dash_length
        self.line = DashedLine(
            left.get_center(),
            right.get_center(),
            color=color,
            stroke_width=stroke_width,
            dash_length=dash_length,
        )
        self.add(self.line)

    def refresh(self) -> None:
        """Rebuild the dashed segment after ions move."""
        new = DashedLine(
            self.left.get_center(),
            self.right.get_center(),
            color=self._color,
            stroke_width=self._stroke_width,
            dash_length=self._dash_length,
        )
        self.line.become(new)


class SaltUnit(VGroup):
    """A cation–anion pair with an ionic contact overlay."""

    def __init__(
        self,
        cation: Molecule,
        anion: Molecule,
        *,
        separation: float = 3.2,
        contact_color=BLUE_B,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.cation = cation
        self.anion = anion
        cation.move_to(np.array([-separation / 2, 0.0, 0.0]))
        anion.move_to(np.array([separation / 2, 0.0, 0.0]))
        self.contact = IonicContact(cation, anion, color=contact_color)
        self.add(cation, anion, self.contact)


class WaterMolecule(VGroup):
    """Compact schematic H–O–H for solvation / hydrate cartoons."""

    def __init__(
        self,
        *,
        scale: float = 0.35,
        oxygen_color: str = "#FF0D0D",
        hydrogen_color: str = "#FFFFFF",
        caption: str | None = None,
        caption_font_size: int = 16,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        from manim import Line, Text

        o = Circle(
            radius=0.22,
            color=oxygen_color,
            fill_color=oxygen_color,
            fill_opacity=1.0,
            stroke_width=1,
        )
        h1 = Circle(
            radius=0.12,
            color=hydrogen_color,
            fill_color=hydrogen_color,
            fill_opacity=1.0,
            stroke_width=1,
        )
        h2 = h1.copy()
        theta = np.deg2rad(52.25)
        bond = 0.38
        h1.move_to(np.array([-bond * np.sin(theta), bond * np.cos(theta), 0.0]))
        h2.move_to(np.array([bond * np.sin(theta), bond * np.cos(theta), 0.0]))
        b1 = Line(o.get_center(), h1.get_center(), color=hydrogen_color, stroke_width=2)
        b2 = Line(o.get_center(), h2.get_center(), color=hydrogen_color, stroke_width=2)
        self.oxygen = o
        body = VGroup(b1, b2, h1, h2, o)
        body.scale(scale / 0.35)
        self.add(body)
        if caption:
            tag = Text(caption, font_size=caption_font_size, color="#CFD8DC")
            tag.next_to(body, DOWN, buff=0.1)
            self.add(tag)
            self.caption_mobject = tag
        else:
            self.caption_mobject = None


class HydrogenBond(VGroup):
    """Dashed contact suggesting a lattice hydrate H-bond."""

    def __init__(self, a, b, *, color="#4FC3F7", **kwargs) -> None:
        super().__init__(**kwargs)
        line = DashedLine(
            a.get_center(),
            b.get_center(),
            color=color,
            stroke_width=2.0,
            dash_length=0.08,
        )
        self.line = line
        self.add(line)


class HydrationShell(VGroup):
    """Ring of schematic waters around a solute."""

    def __init__(
        self,
        center_mobject,
        *,
        n_water: int = 6,
        radius: float = 1.6,
        water_scale: float = 0.28,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        origin = np.array(center_mobject.get_center(), dtype=float)
        for i in range(n_water):
            angle = 2 * np.pi * i / n_water
            pos = origin + radius * np.array(
                [np.cos(angle), np.sin(angle), 0.0],
                dtype=float,
            )
            w = WaterMolecule(scale=water_scale)
            w.move_to(pos)
            self.add(w)


class SaltLattice(VGroup):
    """Small schematic lattice of repeated salt units (not a crystal structure)."""

    def __init__(
        self,
        units: list[SaltUnit],
        *,
        cols: int = 2,
        spacing: tuple[float, float] = (5.2, 3.6),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.units = units
        n = len(units)
        rows = max(1, (n + cols - 1) // cols)
        for i, unit in enumerate(units):
            row = i // cols
            col = i % cols
            x = (col - (cols - 1) / 2) * spacing[0]
            y = ((rows - 1) / 2 - row) * spacing[1]
            unit.move_to(np.array([x, y, 0.0]))
            self.add(unit)
