"""Stage chrome: animation helpers, vessels, and solution cartoons."""

from chemanimate.stage.anim import (
    dissociate_to_ions,
    emphasize,
    lagged_map,
    play_focus,
    play_restore_focus,
    sync_blink,
    sync_unblink,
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
    "dissociate_to_ions",
    "emphasize",
    "lagged_map",
    "play_focus",
    "play_restore_focus",
    "sync_blink",
    "sync_unblink",
    "wrapped_text",
]
