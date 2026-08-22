"""Readable titles and LaTeX equations with synced highlighting.

Text / equation glyphs always appear as finished forms (FadeIn / opacity).
Never use Manim ``Write`` here — it strokes characters slowly and fights
chemistry-first pacing.
"""

from __future__ import annotations

from manim import (
    BLUE_B,
    DOWN,
    FadeIn,
    FadeOut,
    Indicate,
    LaggedStart,
    MathTex,
    RIGHT,
    Text,
    UP,
    VGroup,
    WHITE,
    YELLOW,
)


def title_tex(s: str, *, font_size: int = 40, color=WHITE) -> Text:
    """Large, high-contrast scene title."""
    return Text(s, font_size=font_size, color=color)


def body_tex(s: str, *, font_size: int = 24, color="#E8EAED") -> Text:
    """Readable body / caption text."""
    return Text(s, font_size=font_size, color=color)


def note_tex(s: str, *, font_size: int = 20, color=BLUE_B) -> Text:
    return Text(s, font_size=font_size, color=color)


def beat_note(s: str, *, font_size: int = 22, color: str = "#B0BEC5") -> Text:
    """Short caption for one reaction beat (top of frame)."""
    return Text(s, font_size=font_size, color=color)


def place_beat_note(note: Text) -> Text:
    from chemanimate.stage.layout import NOTE_TOP

    note.to_edge(UP, buff=NOTE_TOP)
    return note


def swap_beat_note(scene, old, new, *, run_time: float = 0.4):
    """Cross-fade captions between beats. Returns ``new``."""
    place_beat_note(new)
    if old is None:
        scene.play(FadeIn(new), run_time=run_time)
    else:
        scene.play(FadeOut(old), FadeIn(new), run_time=run_time)
    return new


class ChemEquation(VGroup):
    """A LaTeX equation split into named, highlightable parts."""

    def __init__(
        self,
        *parts: tuple[str, str],
        font_size: int = 44,
        color=WHITE,
        buff: float = 0.25,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._order: list[str] = []
        self._tex: dict[str, str] = {}
        self.parts: dict[str, MathTex] = {}
        self._base_color = color
        mobs = []
        for key, tex in parts:
            mob = MathTex(tex, font_size=font_size, color=color)
            self.parts[key] = mob
            self._tex[key] = tex
            self._order.append(key)
            mobs.append(mob)
        self._row = VGroup(*mobs).arrange(RIGHT, buff=buff)
        self.add(self._row)

    def __getitem__(self, key: str) -> MathTex:
        return self.parts[key]

    def piece(self, *keys: str) -> VGroup:
        return VGroup(*(self.parts[k] for k in keys))

    def reset_colors(self) -> None:
        for mob in self.parts.values():
            mob.set_color(self._base_color)

    def flash_anims(self, *keys: str, color=YELLOW):
        return [self.parts[k].animate.set_color(color) for k in keys]

    def unflash_anims(self, *keys: str):
        return [self.parts[k].animate.set_color(self._base_color) for k in keys]

    def reveal_anims(self):
        """Instant full-glyph appearance for each fragment (no stroke Write)."""
        return [FadeIn(self.parts[k], run_time=0.05) for k in self._order]

    def reveal(self, *, lag: float = 0.0, run_time: float | None = None):
        """Show the equation as finished text.

        Default: whole row snaps in. If ``lag > 0``, fragments pop in sequence
        (pause between parts) — each fragment is still fully formed, never
        letter-stroked.

        Prefer a dedicated short ``play(eq.reveal())`` (or :meth:`snap_on`) so a
        longer sibling ``run_time`` does not stretch the fade.
        """
        n = max(len(self._order), 1)
        if lag <= 0 or n == 1:
            return FadeIn(self, run_time=0.12 if run_time is None else run_time)
        rt = run_time if run_time is not None else max(0.2, lag * (n - 1) + 0.1)
        return LaggedStart(*self.reveal_anims(), lag_ratio=min(lag, 0.9), run_time=rt)

    def snap_on(self, scene) -> None:
        """Add the fully-formed equation with no animation."""
        scene.add(self)

    def pulse(self, *keys: str, color=YELLOW, scale: float = 1.15):
        """Indicate named fragments (good paired with molecule Indicate)."""
        return [Indicate(self.parts[k], color=color, scale_factor=scale) for k in keys]

    def to_edge_equation(self, *, buff: float | None = None) -> ChemEquation:
        """Park the equation near the bottom with standard stage padding."""
        from chemanimate.stage.layout import EQ_BOTTOM

        self.to_edge(DOWN, buff=EQ_BOTTOM if buff is None else buff)
        return self
