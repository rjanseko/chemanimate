"""3blue1brown-style outline / agenda for multi-section scenes.

Supports a compact **split** layout: steps packed on the left, an optional
focus panel on the right. After each section, the focus panel defaults to a
shrunk still of that section's last frame (override with ``focus=``).
"""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    Group,
    ImageMobject,
    LEFT,
    ORIGIN,
    RIGHT,
    Rectangle,
    SurroundingRectangle,
    Text,
    UP,
    VGroup,
    WHITE,
)

from chemanimate.textui import title_tex

# wombat256-aligned status colors
_PENDING = "#857B6F"
_ACTIVE = "#EAE788"
_DONE = "#95E454"
_DONE_DIM = "#9C998E"
_FG = "#E3E0D7"
_FRAME_STROKE = "#9C998E"
_FRAME_MAT = "#1A1A1A"


def focus_frame_from_array(
    pixel_array,
    *,
    width: float = 4.2,
    height: float = 3.4,
    stroke_color: str = _FRAME_STROKE,
    mat_color: str = _FRAME_MAT,
) -> Group:
    """Shrink a full-scene pixel buffer into a framed focus card."""
    arr = np.asarray(pixel_array)
    if arr.ndim == 2:
        arr = np.stack([arr, arr, arr], axis=-1)
    if arr.shape[-1] == 4:
        # ImageMobject handles RGBA; keep as-is
        pass
    elif arr.shape[-1] == 3:
        alpha = np.full((*arr.shape[:2], 1), 255, dtype=arr.dtype)
        arr = np.concatenate([arr, alpha], axis=-1)

    img = ImageMobject(arr)
    # Contain-fit inside the mat
    pad = 0.14
    scale = min((width - pad) / max(img.width, 1e-6), (height - pad) / max(img.height, 1e-6))
    img.scale(scale)

    mat = Rectangle(
        width=width,
        height=height,
        fill_color=mat_color,
        fill_opacity=1.0,
        stroke_color=stroke_color,
        stroke_width=2.5,
    )
    img.move_to(mat.get_center())
    card = Group(mat, img)
    card.mat = mat
    card.image = img
    return card


class Outline(Group):
    """Numbered agenda with pending / active / done states.

    Parameters
    ----------
    focus:
        Optional mobject shown on the right (molecule portrait, diagram, …).
    layout:
        ``\"split\"`` packs the list left and focus right; ``\"center\"``
        keeps the classic centered stack.
    """

    def __init__(
        self,
        *sections: str,
        title: str = "Outline",
        font_size: int = 26,
        title_font_size: int = 72,
        buff: float = 0.28,
        focus=None,
        layout: str = "split",
        left_width: float = 5.5,
        focus_width: float = 4.2,
        focus_height: float = 3.4,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if not sections:
            raise ValueError("Outline needs at least one section")

        self.section_titles = list(sections)
        self.status: list[str] = ["pending"] * len(sections)
        self._active_box: SurroundingRectangle | None = None
        self.focus = focus
        self.layout_mode = layout
        self.focus_slot_width = focus_width
        self.focus_slot_height = focus_height

        self.heading = title_tex(title, font_size=title_font_size, color="#FFFFD7")
        self.items = VGroup()
        self.numbers: list[Text] = []
        self.labels: list[Text] = []
        self.checks: list[Text] = []

        for i, name in enumerate(sections):
            num = Text(f"{i + 1}.", font_size=font_size, color=_PENDING)
            label = Text(name, font_size=font_size, color=_PENDING)
            check = Text("✓", font_size=font_size, color=_DONE)
            check.set_opacity(0)
            row = VGroup(num, label, check).arrange(RIGHT, buff=0.18, aligned_edge=DOWN)
            self.numbers.append(num)
            self.labels.append(label)
            self.checks.append(check)
            self.items.add(row)

        self.items.arrange(DOWN, buff=buff, aligned_edge=LEFT)
        agenda = VGroup(self.heading, self.items).arrange(
            DOWN, buff=0.35, aligned_edge=LEFT
        )

        if layout == "split" and focus is not None:
            agenda.move_to(ORIGIN)
            agenda.to_edge(LEFT, buff=0.55)
            agenda.shift(UP * 0.15)
            if agenda.width > left_width:
                agenda.scale_to_fit_width(left_width)
            focus.next_to(agenda, RIGHT, buff=0.85)
            focus.align_to(agenda, UP)
            if focus.get_bottom()[1] < -3.2:
                focus.scale(0.9)
            self.add(agenda, focus)
        else:
            agenda.move_to(ORIGIN)
            parts = [agenda]
            if focus is not None:
                focus.next_to(agenda, DOWN, buff=0.45)
                parts.append(focus)
            self.add(*parts)

        self.agenda = agenda
        # Remember the focus slot for later last-frame cards
        if focus is not None:
            self._focus_center = np.array(focus.get_center(), dtype=float)
            self.focus_slot_width = max(float(focus.width), focus_width * 0.5)
            self.focus_slot_height = max(float(focus.height), focus_height * 0.5)
        else:
            # Default right-hand slot even if introduce had no focus
            self._focus_center = np.array([3.2, 0.6, 0.0], dtype=float)

    def __len__(self) -> int:
        return len(self.section_titles)

    def row(self, index: int) -> VGroup:
        return self.items[index]

    def set_pending(self, index: int) -> None:
        self.status[index] = "pending"
        self.numbers[index].set_color(_PENDING)
        self.labels[index].set_color(_PENDING)
        self.checks[index].set_opacity(0)

    def set_active(self, index: int) -> None:
        self.status[index] = "active"
        self.numbers[index].set_color(_ACTIVE)
        self.labels[index].set_color(_FG)
        self.checks[index].set_opacity(0)

    def set_done(self, index: int) -> None:
        self.status[index] = "done"
        self.numbers[index].set_color(_DONE_DIM)
        self.labels[index].set_color(_DONE_DIM)
        self.checks[index].set_opacity(1)

    def discard_active_box(self) -> None:
        if self._active_box is not None:
            self.remove(self._active_box)
            self._active_box = None

    def active_box_for(self, index: int) -> SurroundingRectangle:
        self.discard_active_box()
        box = SurroundingRectangle(
            self.row(index),
            color=_ACTIVE,
            buff=0.14,
            corner_radius=0.08,
            stroke_width=2.5,
        )
        self._active_box = box
        self.add(box)
        return box

    def replace_focus(self, new_focus) -> object | None:
        """Swap the right-hand focus panel; keep the original slot center/size."""
        old = self.focus
        if old is not None:
            self.remove(old)

        max_w = self.focus_slot_width
        max_h = self.focus_slot_height
        if getattr(new_focus, "width", 0) > max_w:
            new_focus.scale_to_fit_width(max_w)
        if getattr(new_focus, "height", 0) > max_h:
            new_focus.scale_to_fit_height(max_h)
        new_focus.move_to(self._focus_center)

        self.focus = new_focus
        self.add(new_focus)
        return old


class OutlineGuide:
    """Drive introduce → begin(i) → end(i) hooks against a live ``Outline``.

    After each section, the focus panel updates to a shrunk still of that
    section's last frame unless ``focus=`` is passed or ``update_focus=False``.
    """

    def __init__(
        self,
        scene,
        outline: Outline,
        *,
        corner=None,
        focus_from_last: bool = True,
        begin_hold: float = 0.85,
        end_hold: float = 1.05,
        text_heavy_hold: float = 1.65,
        text_heavy_begin_hold: float = 1.15,
    ) -> None:
        self.scene = scene
        self.outline = outline
        self._visible = False
        self.focus_from_last = focus_from_last
        self.begin_hold = begin_hold
        self.end_hold = end_hold
        self.text_heavy_hold = text_heavy_hold
        self.text_heavy_begin_hold = text_heavy_begin_hold
        self._next_begin_hold: float | None = None
        if corner is not None:
            outline.to_corner(corner, buff=0.45)

    def capture_last_frame(self) -> Group:
        """Rasterize the current scene into a framed focus card."""
        scene = self.scene
        # Force a fresh pixel buffer of whatever is on screen now
        renderer = scene.renderer
        if hasattr(renderer, "update_frame"):
            renderer.update_frame(scene)

        cam = scene.camera
        if hasattr(cam, "get_image"):
            pil = cam.get_image()
            arr = np.array(pil)
        else:
            arr = np.array(cam.pixel_array)

        return focus_frame_from_array(
            arr,
            width=self.outline.focus_slot_width,
            height=self.outline.focus_slot_height,
        )

    def introduce(self, *, run_time: float = 0.2, hold: float = 0.55) -> None:
        """Snap outline onto the canvas — text never stroke-writes.

        Agenda text appears immediately. If a :class:`MoleculePortrait` focus is
        present: structure fades briefly, name snaps, pause, formula snaps.
        """
        focus = self.outline.focus
        portrait = focus if hasattr(focus, "reveal_labels") else None
        if portrait is not None:
            portrait.hide_labels()
            portrait.molecule.set_opacity(0)

        self.scene.add(self.outline)

        if portrait is not None:
            self.scene.play(
                portrait.molecule.animate.set_opacity(1),
                run_time=run_time,
            )
            portrait.reveal_labels(self.scene, hold=hold)
        else:
            self.scene.wait(hold)
        self._visible = True

    def begin(self, index: int, *, hold: float | None = None) -> None:
        """Highlight section ``index``, then tuck the outline away."""
        if hold is None:
            hold = self._next_begin_hold if self._next_begin_hold is not None else self.begin_hold
        self._next_begin_hold = None

        if not self._visible:
            self.scene.add(self.outline)
            self.scene.play(FadeIn(self.outline, run_time=0.25))
            self._visible = True

        for j in range(len(self.outline)):
            if self.outline.status[j] == "done":
                continue
            if j == index:
                self.outline.set_active(j)
            else:
                self.outline.set_pending(j)

        box = self.outline.active_box_for(index)
        self.scene.play(FadeIn(box, run_time=0.2), run_time=0.35)
        self.scene.wait(hold)
        self.scene.play(FadeOut(self.outline, run_time=0.35))
        self.outline.discard_active_box()
        self._visible = False

    def end(
        self,
        index: int,
        *to_clear,
        hold: float | None = None,
        focus=None,
        update_focus: bool | None = None,
        text_heavy: bool = False,
    ) -> None:
        """Clear section debris, return to the outline, mark ``index`` done.

        Parameters
        ----------
        focus:
            Optional override for the right-hand focus panel. When omitted and
            ``update_focus`` is true (default), a shrunk still of the section's
            last frame is used.
        update_focus:
            Set ``False`` to keep the current focus panel unchanged.
        text_heavy:
            Longer pause before the next section (equations / dense labels).
        """
        if hold is None:
            hold = self.text_heavy_hold if text_heavy else self.end_hold
        if text_heavy:
            self._next_begin_hold = self.text_heavy_begin_hold

        do_update = self.focus_from_last if update_focus is None else update_focus
        new_focus = focus
        if new_focus is None and do_update:
            # Capture while the section's last frame is still on screen
            new_focus = self.capture_last_frame()

        clears = [m for m in to_clear if m is not None]
        if clears:
            self.scene.play(*[FadeOut(m) for m in clears], run_time=0.45)

        if new_focus is not None:
            old = self.outline.replace_focus(new_focus)
            if old is not None:
                try:
                    self.scene.remove(old)
                except Exception:
                    pass

        self.scene.add(self.outline)
        self.scene.play(FadeIn(self.outline, run_time=0.35))
        self._visible = True

        self.outline.set_done(index)
        self.scene.play(
            self.outline.numbers[index].animate.set_color(_DONE_DIM),
            self.outline.labels[index].animate.set_color(_DONE_DIM),
            self.outline.checks[index].animate.set_opacity(1),
            run_time=0.45,
        )
        self.scene.wait(hold)

    def finish(self, *, hold: float | None = None) -> None:
        """Brief hold once every section is complete."""
        if hold is None:
            hold = max(self.end_hold, 1.2)
        if not self._visible:
            self.scene.add(self.outline)
            self.scene.play(FadeIn(self.outline, run_time=0.25))
            self._visible = True
        self.scene.wait(hold)
        self.scene.play(FadeOut(self.outline, run_time=0.4))
        self._visible = False


def section_banner(text: str, *, color=WHITE, font_size: int = 24) -> Text:
    from chemanimate.textui import body_tex

    return body_tex(text, font_size=font_size, color=color)
