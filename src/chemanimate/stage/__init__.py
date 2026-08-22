"""Stage chrome: animation helpers, vessels, slides, and solution widgets."""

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
from chemanimate.stage.slides import FullMedia, SlideScene, TitleContent, TwoContent

__all__ = [
    "EQ_BOTTOM",
    "FullMedia",
    "NOTE_TOP",
    "STAGE_Y",
    "SlideScene",
    "TitleContent",
    "TwoContent",
    "dissociate_to_ions",
    "emphasize",
    "lagged_map",
    "play_focus",
    "play_restore_focus",
    "sync_blink",
    "sync_unblink",
    "wrapped_text",
]
