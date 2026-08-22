"""Shared Manim chrome for chemical graphs: palettes, badges, arrows, glyphs."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import (
    Circle,
    DOWN,
    LEFT,
    MathTex,
    RoundedRectangle,
    Text,
    TipableVMobject,
    VGroup,
    WHITE,
    YELLOW,
)

from chemanimate.styles import AtomStyle, style_from_theme

CARD_FILL = "#161C22"
CARD_BACK = "#0E1319"
CAPTION = "#78909C"


def wrapped_text(
    text: str,
    *,
    max_width: float,
    font_size: int = 22,
    color: str = CAPTION,
    line_buff: float = 0.06,
) -> VGroup:
    """Word-wrap into a left-aligned stack of Text lines."""
    words = text.split()
    if not words:
        return VGroup(Text("", font_size=font_size, color=color))
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if Text(trial, font_size=font_size, color=color).width <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return VGroup(
        *[Text(line, font_size=font_size, color=color) for line in lines]
    ).arrange(DOWN, buff=line_buff, aligned_edge=LEFT)


def ion_glyph(
    label: str,
    *,
    color=YELLOW,
    radius: float = 0.32,
    font_size: int = 20,
    caption: str | None = None,
    caption_font_size: int = 18,
) -> VGroup:
    """Circular ion badge with an optional caption."""
    disc = Circle(
        radius=radius,
        color=color,
        fill_color=color,
        fill_opacity=0.85,
        stroke_width=1.5,
    )
    text = Text(label, font_size=font_size, color=WHITE)
    text.move_to(disc.get_center())
    body = VGroup(disc, text)
    if caption is None:
        return body
    tag = Text(caption, font_size=caption_font_size)
    tag.next_to(body, DOWN, buff=0.12)
    return VGroup(body, tag)


@dataclass(frozen=True)
class GraphPalette:
    """Graph colors derived from an :class:`AtomStyle`."""

    accent: dict[str, str]
    default_accent: str
    title: str
    equation: str
    note: str
    edge: str
    edge_label: str
    active: str
    card_fill: str = CARD_FILL
    badge_fill: str = CARD_BACK

    def accent_for(self, kind: str) -> str:
        return self.accent.get(kind, self.default_accent)


def palette_from_style(style: AtomStyle) -> GraphPalette:
    """Map element/charge colors onto node accents and edges."""
    return GraphPalette(
        accent={
            "dissolution": style.color_for("O"),
            "equilibrium": style.color_for("Ca"),
            "acid_base": style.color_for("N"),
            "precipitation": style.negative_charge_color,
            "partition": style.color_for("S"),
        },
        default_accent=style.color_for("C"),
        title=style.color_for("H"),
        equation=style.color_for("H"),
        note=style.color_for("C"),
        edge=style.bond_color,
        edge_label=style.positive_charge_color,
        active=style.positive_charge_color,
    )


def rounded_path(route, radius: float = 0.45) -> list[tuple[np.ndarray, ...]]:
    """Cubic segments along a polyline with rounded corners.

    Every control point stays between a corner and its two cut-back points, so
    unlike a smooth spline the curve never overshoots past a corner — which is
    what keeps routed edges out of the cards they pass.
    """
    segments: list[tuple[np.ndarray, ...]] = []

    def straight(start, end):
        delta = end - start
        segments.append((start, start + delta / 3, start + 2 * delta / 3, end))

    cursor = route[0]
    for before, corner, after in zip(route, route[1:], route[2:]):
        incoming, outgoing = corner - before, after - corner
        len_in = float(np.linalg.norm(incoming))
        len_out = float(np.linalg.norm(outgoing))
        if len_in < 1e-9 or len_out < 1e-9:
            continue
        unit_in, unit_out = incoming / len_in, outgoing / len_out
        cut = min(radius, len_in / 2, len_out / 2)
        entry, exit_ = corner - unit_in * cut, corner + unit_out * cut
        straight(cursor, entry)
        segments.append(
            (entry, corner - unit_in * cut * 0.45, corner + unit_out * cut * 0.45, exit_)
        )
        cursor = exit_
    straight(cursor, route[-1])
    return segments


class FlowConnector(TipableVMobject):
    """Arrow-tipped edge path (``CubicBezier`` itself is not tipable).

    Four points are read as one cubic bezier — precise exit/entry tangents for
    a short hop. Any other count is a polyline routed with :func:`rounded_path`.
    """

    def __init__(
        self,
        points,
        *,
        tip_length: float = 0.18,
        tip_width: float = 0.16,
        corner_radius: float = 0.45,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        route = [np.array(p, dtype=float) for p in points]
        if len(route) == 4:
            self.start_new_path(route[0])
            self.add_cubic_bezier_curve_to(*route[1:])
        else:
            segments = rounded_path(route, corner_radius)
            self.start_new_path(segments[0][0])
            for segment in segments:
                self.add_cubic_bezier_curve_to(*segment[1:])
        self.add_tip(tip_length=tip_length, tip_width=tip_width)


def badge(
    tex: str,
    *,
    template,
    color: str,
    fill: str = CARD_BACK,
    font_size: int = 15,
    pad: tuple[float, float] = (0.2, 0.13),
) -> VGroup:
    """Small rounded metadata chip (pH, phase, temperature, pKa)."""
    label = MathTex(tex, font_size=font_size, color=color, tex_template=template)
    chip = RoundedRectangle(
        width=label.width + pad[0],
        height=label.height + pad[1],
        corner_radius=0.07,
        color=color,
        fill_color=fill,
        fill_opacity=0.9,
        stroke_width=1.2,
        stroke_opacity=0.65,
    )
    label.move_to(chip.get_center())
    group = VGroup(chip, label)
    group.chip = chip
    group.label = label
    return group


__all__ = [
    "CARD_BACK",
    "CARD_FILL",
    "FlowConnector",
    "GraphPalette",
    "badge",
    "ion_glyph",
    "palette_from_style",
    "rounded_path",
    "wrapped_text",
]
