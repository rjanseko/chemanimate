"""Tests for the consolidated chemanimate.styles catalog."""

from __future__ import annotations

import pytest

from chemanimate.styles import (
    AtomStyle,
    DEFAULT_MOLECULE_RENDER_STYLE,
    DEFAULT_STYLE,
    MoleculeRenderStyle,
    charge_label_text,
    list_molecule_render_styles,
    list_themes,
    resolve_molecule_render_style,
    style_from_theme,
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


def test_themes_and_style_from_theme():
    assert "jmol" in list_themes()
    s = style_from_theme("jmol")
    assert isinstance(s, AtomStyle)
    assert s.color_for("O") == "#FF0D0D"
    assert s.color_for("N") == "#3050F8"
    with pytest.raises(ValueError, match="Unknown theme"):
        style_from_theme("solarized")


def test_default_atom_style_hides_carbons_and_hydrogens():
    assert DEFAULT_STYLE.should_draw_atom("O")
    assert not DEFAULT_STYLE.should_draw_atom("C")
    assert not DEFAULT_STYLE.should_draw_atom("H")
    assert DEFAULT_STYLE.color_for("Xx") == DEFAULT_STYLE.default_color


def test_charge_label_text():
    assert charge_label_text(0) == ""
    assert charge_label_text(1) == "+"
    assert charge_label_text(-1) == "−"
    assert charge_label_text(2) == "2+"
    assert charge_label_text(-3) == "3−"
