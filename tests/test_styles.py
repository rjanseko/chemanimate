"""Tests for the consolidated chemanimate.styles catalog."""

from __future__ import annotations

import pytest

from chemanimate.styles import (
    DEFAULT_MOLECULE_RENDER_STYLE,
    MoleculeRenderStyle,
    PRESENTATION,
    THEMES,
    charge_label_text,
    list_molecule_render_styles,
    list_themes,
    resolve_molecule_render_style,
)

STYLE_NAMES = ("skeletal", "ball-and-stick", "space-filling", "presentation")


def test_registry_lists_and_resolves_public_style_names():
    assert list_molecule_render_styles() == STYLE_NAMES
    assert DEFAULT_MOLECULE_RENDER_STYLE.name == "skeletal"
    assert resolve_molecule_render_style() is DEFAULT_MOLECULE_RENDER_STYLE
    for name in STYLE_NAMES:
        style = resolve_molecule_render_style(name)
        assert isinstance(style, MoleculeRenderStyle)
        assert style.name == name
        assert resolve_molecule_render_style(name.replace("-", "_")) is style
    with pytest.raises(ValueError, match="Unknown molecule render style"):
        resolve_molecule_render_style("wireframe")


def test_render_style_configuration_is_immutable():
    style = resolve_molecule_render_style("skeletal")
    with pytest.raises((AttributeError, TypeError)):
        style.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        style.colors["C"] = "#000000"  # type: ignore[index]


def test_themes_are_named_palettes():
    assert "jmol" in list_themes()
    assert THEMES["jmol"]["O"] == "#FF0D0D"
    assert THEMES["jmol"]["N"] == "#3050F8"


def test_presentation_stroke_follows_label_color():
    balls = resolve_molecule_render_style("ball-and-stick")
    assert PRESENTATION.stroke_color_for("O") == PRESENTATION.label_color
    assert balls.stroke_color_for("O") == balls.color_for("O")


def test_charge_label_text():
    assert charge_label_text(0) == ""
    assert charge_label_text(1) == "+"
    assert charge_label_text(-1) == "−"
    assert charge_label_text(2) == "2+"
    assert charge_label_text(-3) == "3−"
