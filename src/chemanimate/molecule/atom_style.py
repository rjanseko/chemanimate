"""Visual styling for atoms and bonds (CPK-inspired)."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from manim import BLACK, BLUE, GREEN, GREY, ORANGE, PURPLE, RED, WHITE, YELLOW, YELLOW_A

from chemanimate.molecule.styles import THEME_BOND_COLORS, THEMES

# Classic CPK element colors mapped to Manim color constants.
CPK_COLORS: dict[str, str] = {
    "H": WHITE,
    "C": GREY,
    "N": BLUE,
    "O": RED,
    "F": GREEN,
    "Cl": GREEN,
    "Br": "#A52A2A",
    "I": PURPLE,
    "S": YELLOW,
    "P": ORANGE,
    "B": "#FFB5B5",
    "Si": "#DAA520",
    "Li": PURPLE,
    "Na": PURPLE,
    "K": PURPLE,
    "Mg": "#8AFF00",
    "Ca": "#808080",
    "Fe": "#E06633",
    "Zn": "#7D80B0",
}

DEFAULT_ATOM_RADIUS: dict[str, float] = {
    "H": 0.18,
    "C": 0.28,
    "N": 0.28,
    "O": 0.28,
    "F": 0.26,
    "Cl": 0.32,
    "Br": 0.34,
    "I": 0.36,
    "S": 0.32,
    "P": 0.32,
}


@dataclass
class AtomStyle:
    """Per-element drawing preferences."""

    colors: dict[str, str] = field(default_factory=lambda: dict(CPK_COLORS))
    radii: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_ATOM_RADIUS))
    default_color: str = GREY
    default_radius: float = 0.28
    show_carbons: bool = False
    show_hydrogens: bool = False
    label_color: str = BLACK
    font_size: int = 22
    bond_color: str = WHITE
    bond_stroke_width: float = 3.0
    bond_gap: float = 0.08  # spacing between parallel lines for multiple bonds
    charge_font_size: int = 40
    positive_charge_color: str = "#4FC3F7"  # cyan / +
    negative_charge_color: str = "#FF7043"  # orange-red / −
    # Deprecated single-color fallback (prefer +/- colors above)
    charge_color: str = YELLOW_A

    def color_for(self, symbol: str) -> str:
        return self.colors.get(symbol, self.default_color)

    def radius_for(self, symbol: str) -> float:
        return self.radii.get(symbol, self.default_radius)

    def charge_color_for(self, charge: int) -> str:
        if charge > 0:
            return self.positive_charge_color
        if charge < 0:
            return self.negative_charge_color
        return self.charge_color

    def should_draw_atom(self, symbol: str) -> bool:
        if symbol == "H" and not self.show_hydrogens:
            return False
        if symbol == "C" and not self.show_carbons:
            return False
        return True

    def should_label_atom(self, symbol: str) -> bool:
        if symbol == "C" and not self.show_carbons:
            return False
        if symbol == "H" and not self.show_hydrogens:
            return False
        return True


def charge_label_text(charge: int) -> str:
    if charge == 0:
        return ""
    if charge == 1:
        return "+"
    if charge == -1:
        return "−"
    sign = "+" if charge > 0 else "−"
    return f"{abs(charge)}{sign}"


DEFAULT_STYLE = AtomStyle()


def style_from_theme(
    name: str = "wombat256",
    *,
    show_carbons: bool = False,
    show_hydrogens: bool = False,
    font_size: int = 20,
    bond_stroke_width: float = 2.8,
) -> AtomStyle:
    """Build an ``AtomStyle`` from a named palette in ``styles.THEMES``."""
    key = name.lower().strip()
    if key not in THEMES:
        raise ValueError(f"Unknown theme {name!r}; choose from {sorted(THEMES)}")
    colors = deepcopy(THEMES[key])
    if key in ("wombat256", "wombat"):
        pos, neg, charge = "#88B8F6", "#E5786D", "#EAE788"
        label = "#242424"
    else:
        pos, neg, charge = "#4FC3F7", "#FF7043", "#FFE082"
        label = "#111111"
    return AtomStyle(
        colors=colors,
        radii=dict(DEFAULT_ATOM_RADIUS),
        default_color=colors.get("C", "#909090"),
        show_carbons=show_carbons,
        show_hydrogens=show_hydrogens,
        font_size=font_size,
        bond_color=THEME_BOND_COLORS.get(key, "#FFFFFF"),
        bond_stroke_width=bond_stroke_width,
        charge_font_size=40,
        positive_charge_color=pos,
        negative_charge_color=neg,
        charge_color=charge,
        label_color=label,
    )
