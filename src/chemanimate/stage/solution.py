"""Solution-phase glyphs."""

from __future__ import annotations

from manim import DOWN, Circle, Text, VGroup, WHITE, YELLOW


def ion_glyph(
    label: str,
    *,
    color=YELLOW,
    radius: float = 0.32,
    font_size: int = 20,
    caption: str | None = None,
    caption_font_size: int = 18,
) -> VGroup:
    """Circular ion badge (OH⁻, Ca²⁺, CO₃²⁻, …) with optional under-label."""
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


__all__ = ["ion_glyph"]
