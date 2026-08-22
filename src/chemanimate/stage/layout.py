"""Shared stage geometry: padding constants and text helpers."""

from __future__ import annotations

from manim import DOWN, LEFT, Text, VGroup

# Legacy single-column margins (dial-in demos)
NOTE_TOP = 0.38
EQ_BOTTOM = 0.88
SIDE = 0.48
STAGE_GAP = 0.42
STAGE_Y = 0.05

_PENDING = "#78909C"
_NAME = "#CFD8DC"


def wrapped_text(
    s: str,
    *,
    max_width: float,
    font_size: int = 22,
    color: str = _PENDING,
    line_buff: float = 0.06,
) -> VGroup:
    """Word-wrap into a left-aligned stack of Text lines."""
    words = s.split()
    if not words:
        return VGroup(Text("", font_size=font_size, color=color))
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        trial = f"{cur} {w}"
        probe = Text(trial, font_size=font_size, color=color)
        if probe.width <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return VGroup(
        *[Text(line, font_size=font_size, color=color) for line in lines]
    ).arrange(DOWN, buff=line_buff, aligned_edge=LEFT)


def named_species(body, name: str, *, font_size: int = 18, buff: float = 0.14) -> VGroup:
    """Stack a drawing with a plain-English name underneath."""
    tag = Text(name, font_size=font_size, color=_NAME)
    group = VGroup(body, tag).arrange(DOWN, buff=buff)
    group.body = body
    group.name_tag = tag
    return group
