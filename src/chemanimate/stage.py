"""Shared stage geometry: dual-pane reaction layout + padding constants."""

from __future__ import annotations

from manim import DOWN, FadeOut, LEFT, RIGHT, UP, Rectangle, Text, VGroup

# Legacy single-column margins (dial-in demos)
NOTE_TOP = 0.38
EQ_BOTTOM = 0.88
SIDE = 0.48
STAGE_GAP = 0.42
STAGE_Y = 0.05

# Dual-pane: left narrative column · right theater
# Frame ≈ 14.2 × 8. Give the step list real width; don’t stretch an empty tall mat.
LEFT_W = 5.1
RIGHT_W = 8.4
PANE_H = 7.0
ANIM_FRAC = 0.78
GAP = 0.32

_PENDING = "#78909C"
_ACTIVE = "#F5F7FA"
_DONE = "#90A4AE"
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


class StepList(VGroup):
    """Left-pane narrative: wrapped plain-English beats; fills column height."""

    def __init__(
        self,
        *steps: str,
        width: float = LEFT_W - 0.45,
        height: float | None = None,
        font_size: int = 22,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if not steps:
            raise ValueError("StepList needs at least one step")
        self.labels: list[VGroup] = []
        self.nums: list[Text] = []
        rows = VGroup()
        text_w = width - 0.55
        for i, text in enumerate(steps):
            num = Text(f"{i + 1}.", font_size=font_size, color=_PENDING)
            lab = wrapped_text(text, max_width=text_w, font_size=font_size, color=_PENDING)
            row = VGroup(num, lab).arrange(RIGHT, buff=0.18, aligned_edge=UP)
            self.nums.append(num)
            self.labels.append(lab)
            rows.add(row)

        # Pack, then stretch vertical gaps so the list uses the column height.
        rows.arrange(DOWN, buff=0.28, aligned_edge=LEFT)
        if height is not None and len(rows) > 1 and rows.height < height:
            extra = height - rows.height
            gap = 0.28 + extra / (len(rows) - 1)
            rows.arrange(DOWN, buff=gap, aligned_edge=LEFT)
        elif height is not None and len(rows) == 1:
            pass

        self.rows = rows
        self.add(rows)
        self._index = -1

    def __len__(self) -> int:
        return len(self.labels)

    def set_active(self, index: int) -> None:
        self._index = index
        for i, (num, lab) in enumerate(zip(self.nums, self.labels)):
            if i < index:
                c = _DONE
            elif i == index:
                c = _ACTIVE
            else:
                c = _PENDING
            num.set_color(c)
            for line in lab:
                line.set_color(c)

    def activate(self, scene, index: int, *, run_time: float = 0.3) -> None:
        self.set_active(index)
        anims = [self.nums[index].animate.set_color(_ACTIVE)]
        anims.extend(line.animate.set_color(_ACTIVE) for line in self.labels[index])
        scene.play(*anims, run_time=run_time)


class DualPane(VGroup):
    """Left steps (content-height) · right anim (~78%) + equation strip (~22%).

    The left mat hugs the step list so unused vertical void under tiny text
    does not dominate the frame. Right theater still uses full pane height.
    """

    def __init__(
        self,
        *steps: str,
        left_w: float = LEFT_W,
        right_w: float = RIGHT_W,
        height: float = PANE_H,
        anim_frac: float = ANIM_FRAC,
        gap: float = GAP,
        show_guides: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.left_w = left_w
        self.right_w = right_w
        self.height = height
        self.anim_frac = anim_frac
        self.anim_h = height * anim_frac
        self.eq_h = height * (1.0 - anim_frac)

        guide = 0.22 if show_guides else 0.0
        self.anim_mat = Rectangle(
            width=right_w,
            height=self.anim_h,
            stroke_opacity=guide,
            stroke_color="#546E7A",
            stroke_width=1.5,
            fill_opacity=0.0,
        )
        self.eq_mat = Rectangle(
            width=right_w,
            height=self.eq_h,
            stroke_opacity=guide,
            stroke_color="#546E7A",
            stroke_width=1.5,
            fill_opacity=0.1,
            fill_color="#1C2833",
        )
        right_col = VGroup(self.anim_mat, self.eq_mat).arrange(DOWN, buff=0.12)

        # Steps fill the anim-band height (same vertical band as the molecules).
        step_h = self.anim_h - 0.35
        self.steps = StepList(
            *steps,
            width=left_w - 0.35,
            height=step_h,
            font_size=22,
        )
        left_h = max(self.steps.height + 0.55, step_h)
        self.left_mat = Rectangle(
            width=left_w,
            height=left_h,
            stroke_opacity=guide,
            stroke_color="#546E7A",
            stroke_width=1.5,
            fill_opacity=0.04,
            fill_color="#263238",
        )
        self.steps.move_to(self.left_mat.get_center())

        # Top-align left narrative with the animation band
        left_block = VGroup(self.left_mat, self.steps)
        left_block.align_to(self.anim_mat, UP)

        body = VGroup(left_block, right_col).arrange(RIGHT, buff=gap, aligned_edge=UP)
        self.add(body)
        self.move_to([0.0, -0.05, 0.0])
        self._equation = None

    @property
    def anim_center(self):
        return self.anim_mat.get_center()

    @property
    def eq_center(self):
        return self.eq_mat.get_center()

    def fit_in_anim(self, mob, *, max_w: float | None = None, max_h: float | None = None):
        pad = 0.35
        mw = (max_w if max_w is not None else self.right_w) - 2 * pad
        mh = (max_h if max_h is not None else self.anim_h) - 2 * pad
        if mob.width > mw > 0.1:
            mob.scale(mw / mob.width)
        if mob.height > mh > 0.1:
            mob.scale(mh / mob.height)
        mob.move_to(self.anim_center)
        return mob

    def place_equation(self, eq) -> None:
        pad = 0.22
        max_w = self.right_w - 2 * pad
        if eq.width > max_w > 0.1:
            eq.scale(max_w / eq.width)
        eq.move_to(self.eq_center)
        self._equation = eq

    def clear_equation(self, scene, *, run_time: float = 0.3) -> None:
        if self._equation is not None:
            scene.play(FadeOut(self._equation), run_time=run_time)
            self._equation = None
