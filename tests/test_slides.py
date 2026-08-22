"""Geometry tests for PowerPoint-like slide layouts."""

from __future__ import annotations

import pytest
from manim import Square

from chemanimate.stage.slides import (
    LAYOUT_NAMES,
    FullMedia,
    TitleContent,
    TwoContent,
    slide_layout,
)


def test_layout_registry_and_factory():
    assert LAYOUT_NAMES == ("full-media", "title-content", "two-content")
    full = slide_layout("full_media")
    titled = slide_layout("title-content", title="Salt", subtitle="schematic")
    split = slide_layout("two-content", title="Ions", left_label="cation")
    assert isinstance(full, FullMedia)
    assert isinstance(titled, TitleContent)
    assert isinstance(split, TwoContent)
    with pytest.raises(ValueError, match="Unknown slide layout"):
        slide_layout("notes")
    with pytest.raises(TypeError, match="requires title="):
        slide_layout("title-content")


def test_full_media_has_no_chrome_and_a_larger_well():
    full = FullMedia()
    titled = TitleContent("Title", "subtitle")
    assert full.heading is None
    assert full.caption is None
    assert list(full.wells) == ["main"]
    assert full.well("main").frame.height > titled.well("main").frame.height
    with pytest.raises(ValueError, match="no caption"):
        full.caption_target("note")


def test_two_content_wells_do_not_overlap_and_are_not_a_step_list():
    split = TwoContent("Partition", left_label="aqueous", right_label="organic")
    assert set(split.wells) == {"left", "right"}
    left = split.well("left").frame
    right = split.well("right").frame
    assert left.get_right()[0] < right.get_left()[0]
    assert split.heading is not None
    assert split.caption is not None
    with pytest.raises(KeyError, match="Unknown well"):
        split.well("main")
    with pytest.raises(ValueError, match="split must be"):
        TwoContent("Bad", split=0.05)


def test_fit_scales_oversized_content_into_the_well():
    slide = TitleContent("Fit")
    square = Square(side_length=20)
    slide.fit(square, "main")
    well = slide.well("main")
    assert square.width <= well.inner_width + 1e-6
    assert square.height <= well.inner_height + 1e-6
