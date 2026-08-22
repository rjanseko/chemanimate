"""Stage chrome: canvas palette, layout constants, and animation helpers."""

from chemanimate.stage.anim import (
    emphasize,
    fade_swap,
    lagged_fade_in,
    lagged_map,
    play_focus,
    play_restore_focus,
)
from chemanimate.stage.layout import (
    EQ_BOTTOM,
    NOTE_TOP,
    STAGE_Y,
    wrapped_text,
)

__all__ = [
    "EQ_BOTTOM",
    "NOTE_TOP",
    "STAGE_Y",
    "emphasize",
    "fade_swap",
    "lagged_fade_in",
    "lagged_map",
    "play_focus",
    "play_restore_focus",
    "wrapped_text",
]
