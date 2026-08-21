"""PowerPoint-like slide layouts for chemistry scenes.

These are content wells under a title, not the legacy ``DualPane`` step-list
theater. The three layouts are:

- ``FullMedia`` — content fills the frame; no title or caption
- ``TitleContent`` — title (optional subtitle) + one well + caption
- ``TwoContent`` — title + two side-by-side media wells + caption

``stage.DualPane`` remains for the older CIELO video only.
"""

from __future__ import annotations

from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    UP,
    VGroup,
    config,
)

from chemanimate.canvas import ACTIVE, CANVAS, FRAME, INK, MUTED, PANEL

MARGIN_X = 0.42
MARGIN_Y = 0.28
TITLE_BUFF = 0.18
CAPTION_BUFF = 0.22
TITLE_WELL_GAP = 0.22
WELL_CAPTION_GAP = 0.18
WELL_GAP = 0.32
CONTENT_PAD = 0.28

LAYOUT_NAMES = ("full-media", "title-content", "two-content")


def _frame_size() -> tuple[float, float]:
    return float(config.frame_width), float(config.frame_height)


def _heading(title: str | None, subtitle: str | None) -> VGroup | None:
    if not title:
        return None
    parts = [Text(title, font_size=28, color=INK)]
    if subtitle:
        parts.append(Text(subtitle, font_size=16, color=MUTED))
    return VGroup(*parts).arrange(DOWN, buff=0.08)


def _caption_slot() -> Text:
    return Text("", font_size=20, color=INK)


class Well(VGroup):
    """A named content region. ``fit`` scales a mobject into the inner box."""

    def __init__(
        self,
        name: str,
        *,
        width: float,
        height: float,
        label: str | None = None,
        panel: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.name = name
        self.label_mobject: Text | None = None
        stroke = 1.4 if panel else 0.0
        fill = 0.92 if panel else 0.0
        self.frame = RoundedRectangle(
            width=width,
            height=height,
            corner_radius=0.14,
            stroke_color=FRAME,
            stroke_width=stroke,
            fill_color=PANEL,
            fill_opacity=fill,
        )
        self.add(self.frame)
        if label:
            tag = Text(label, font_size=16, color=ACTIVE)
            tag.next_to(self.frame.get_top(), DOWN, buff=0.12)
            self.label_mobject = tag
            self.add(tag)

    @property
    def inner_width(self) -> float:
        return max(0.2, self.frame.width - 2 * CONTENT_PAD)

    @property
    def inner_height(self) -> float:
        height = self.frame.height - 2 * CONTENT_PAD
        if self.label_mobject is not None:
            height -= self.label_mobject.height + 0.16
        return max(0.2, height)

    @property
    def content_center(self):
        if self.label_mobject is None:
            return self.frame.get_center()
        top = self.label_mobject.get_bottom()[1] - 0.10
        bottom = self.frame.get_bottom()[1] + CONTENT_PAD
        return [(self.frame.get_center()[0]), (top + bottom) / 2, 0.0]

    def fit(self, mobject, *, pad: float | None = None):
        """Scale ``mobject`` to the inner box and center it in the well."""

        extra = 0.0 if pad is None else max(0.0, pad - CONTENT_PAD)
        width = max(0.2, self.inner_width - 2 * extra)
        height = max(0.2, self.inner_height - 2 * extra)
        if mobject.width > width:
            mobject.scale(width / mobject.width)
        if mobject.height > height:
            mobject.scale(height / mobject.height)
        mobject.move_to(self.content_center)
        return mobject


class SlideLayout(VGroup):
    """Shared chrome: optional heading, named wells, optional caption."""

    kind: str = ""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.heading: VGroup | None = None
        self.caption: Text | None = None
        self.wells: dict[str, Well] = {}

    def well(self, name: str) -> Well:
        try:
            return self.wells[name]
        except KeyError as exc:
            names = ", ".join(self.wells)
            raise KeyError(f"Unknown well {name!r}; this layout has {names}") from exc

    def fit(self, mobject, well: str = "main", *, pad: float | None = None):
        return self.well(well).fit(mobject, pad=pad)

    def caption_target(self, text: str) -> Text:
        if self.caption is None:
            raise ValueError(f"{type(self).__name__} has no caption band")
        target = Text(text, font_size=20, color=INK).to_edge(DOWN, buff=CAPTION_BUFF)
        width = _frame_size()[0] - 2 * MARGIN_X
        if target.width > width:
            target.scale_to_fit_width(width)
        return target


def _remaining_box(heading: VGroup | None, caption: Text | None) -> tuple[float, float, float, float]:
    """Return left, right, bottom, top of the unused content rectangle."""

    width, height = _frame_size()
    left = -width / 2 + MARGIN_X
    right = width / 2 - MARGIN_X
    top = heading.get_bottom()[1] - TITLE_WELL_GAP if heading is not None else height / 2 - MARGIN_Y
    bottom = caption.get_top()[1] + WELL_CAPTION_GAP if caption is not None else -height / 2 + MARGIN_Y
    return left, right, bottom, top


class FullMedia(SlideLayout):
    """Content fills the frame. No title, no caption."""

    kind = "full-media"

    def __init__(self, *, panel: bool = False, **kwargs) -> None:
        super().__init__(**kwargs)
        width, height = _frame_size()
        well = Well(
            "main",
            width=width - 2 * MARGIN_Y,
            height=height - 2 * MARGIN_Y,
            panel=panel,
        )
        well.move_to([0, 0, 0])
        self.wells["main"] = well
        self.add(well)


class TitleContent(SlideLayout):
    """Title + one content well + caption. The default chemistry slide."""

    kind = "title-content"

    def __init__(
        self,
        title: str,
        subtitle: str | None = None,
        *,
        panel: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.heading = _heading(title, subtitle)
        assert self.heading is not None
        self.heading.to_edge(UP, buff=TITLE_BUFF)
        self.caption = _caption_slot().to_edge(DOWN, buff=CAPTION_BUFF)
        left, right, bottom, top = _remaining_box(self.heading, self.caption)
        well = Well("main", width=right - left, height=top - bottom, panel=panel)
        well.move_to([(left + right) / 2, (bottom + top) / 2, 0])
        self.wells["main"] = well
        self.add(self.heading, well, self.caption)


class TwoContent(SlideLayout):
    """Title + two side-by-side media wells + caption.

    This is a PowerPoint two-content slide, not a narrative step list.
    """

    kind = "two-content"

    def __init__(
        self,
        title: str,
        subtitle: str | None = None,
        *,
        left_label: str | None = None,
        right_label: str | None = None,
        split: float = 0.5,
        panel: bool = True,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if not 0.2 <= split <= 0.8:
            raise ValueError("split must be between 0.2 and 0.8")
        self.heading = _heading(title, subtitle)
        assert self.heading is not None
        self.heading.to_edge(UP, buff=TITLE_BUFF)
        self.caption = _caption_slot().to_edge(DOWN, buff=CAPTION_BUFF)
        left, right, bottom, top = _remaining_box(self.heading, self.caption)
        span = right - left
        left_w = span * split - WELL_GAP / 2
        right_w = span * (1.0 - split) - WELL_GAP / 2
        height = top - bottom
        left_well = Well("left", width=left_w, height=height, label=left_label, panel=panel)
        right_well = Well("right", width=right_w, height=height, label=right_label, panel=panel)
        left_well.move_to([left + left_w / 2, (bottom + top) / 2, 0])
        right_well.move_to([right - right_w / 2, (bottom + top) / 2, 0])
        self.wells["left"] = left_well
        self.wells["right"] = right_well
        self.add(self.heading, left_well, right_well, self.caption)


def slide_layout(kind: str, **kwargs) -> SlideLayout:
    """Build a layout by public name: ``full-media``, ``title-content``, ``two-content``."""

    key = kind.strip().lower().replace("_", "-")
    builders = {
        "full-media": FullMedia,
        "title-content": TitleContent,
        "two-content": TwoContent,
    }
    try:
        cls = builders[key]
    except KeyError as exc:
        raise ValueError(
            f"Unknown slide layout {kind!r}; choose from {', '.join(LAYOUT_NAMES)}"
        ) from exc
    if cls is FullMedia:
        return cls(**{k: v for k, v in kwargs.items() if k != "title" and k != "subtitle"})
    if "title" not in kwargs:
        raise TypeError(f"{cls.__name__} requires title=")
    return cls(**kwargs)


class SlideScene(Scene):
    """Dark-canvas scene that presents one layout and fills named wells."""

    def setup(self) -> None:
        super().setup()
        self.camera.background_color = CANVAS
        self.slide: SlideLayout | None = None
        self._placed: dict[str, object] = {}

    def present(self, layout: SlideLayout, *, run_time: float = 0.4) -> SlideLayout:
        fades = []
        if self.slide is not None:
            fades.append(FadeOut(self.slide))
            fades.extend(FadeOut(mob) for mob in self._placed.values())
        if fades:
            self.play(*fades, run_time=0.28)
        self._placed.clear()
        self.slide = layout
        self.play(FadeIn(layout), run_time=run_time)
        return layout

    def fill(self, well: str, mobject, *, run_time: float = 0.4):
        if self.slide is None:
            raise RuntimeError("Call present() before fill()")
        self.slide.fit(mobject, well)
        previous = self._placed.get(well)
        if previous is None:
            self.play(FadeIn(mobject), run_time=run_time)
        else:
            self.play(FadeOut(previous), FadeIn(mobject), run_time=run_time)
        self._placed[well] = mobject
        return mobject

    def say(self, text: str, *, run_time: float = 0.28) -> None:
        if self.slide is None or self.slide.caption is None:
            raise RuntimeError("Current layout has no caption band")
        target = self.slide.caption_target(text)
        self.play(Transform(self.slide.caption, target), run_time=run_time)


__all__ = [
    "FullMedia",
    "LAYOUT_NAMES",
    "SlideLayout",
    "SlideScene",
    "TitleContent",
    "TwoContent",
    "Well",
    "slide_layout",
]
