"""Published atom-color themes used by common molecular viewers.

Sources:
- Jmol defaults: https://jmol.sourceforge.net/jscolors/
- RasMol classic CPK: RasMol / UMass CPK tables
- PubChem-style accents: NIH PubChem 3D conventions (approximate hex)
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

from chemanimate.molecule.atom_style import AtomStyle, DEFAULT_ATOM_RADIUS

# Jmol element colors (hex) — widely used online default
JMOL_COLORS: dict[str, str] = {
    "H": "#FFFFFF",
    "C": "#909090",
    "N": "#3050F8",
    "O": "#FF0D0D",
    "F": "#90E050",
    "Cl": "#1FF01F",
    "Br": "#A62929",
    "I": "#940094",
    "S": "#FFFF30",
    "P": "#FF8000",
    "B": "#FFB5B5",
    "Si": "#F0C8A0",
    "Li": "#CC80FF",
    "Na": "#AB5CF2",
    "K": "#8F40D4",
    "Mg": "#8AFF00",
    "Ca": "#3DFF00",
    "Fe": "#E06633",
    "Zn": "#7D80B0",
}

# RasMol classic CPK
RASMOL_COLORS: dict[str, str] = {
    "H": "#FFFFFF",
    "C": "#C8C8C8",
    "N": "#8F8FFF",
    "O": "#F00000",
    "F": "#DAA520",
    "Cl": "#00FF00",
    "Br": "#A52A2A",
    "I": "#A020F0",
    "S": "#FFC832",
    "P": "#FFA500",
    "B": "#00FF00",
    "Si": "#DAA520",
    "Li": "#B22222",
    "Na": "#0000FF",
    "K": "#FF1493",
    "Mg": "#228B22",
    "Ca": "#808090",
    "Fe": "#FFA500",
    "Zn": "#A52A2A",
}

# Soft “presentation” palette — high contrast on dark Manim canvases
PRESENTATION_COLORS: dict[str, str] = {
    "H": "#F5F5F5",
    "C": "#B0BEC5",
    "N": "#64B5F6",
    "O": "#EF5350",
    "F": "#66BB6A",
    "Cl": "#43A047",
    "Br": "#8D6E63",
    "I": "#AB47BC",
    "S": "#FFEE58",
    "P": "#FFA726",
    "B": "#F48FB1",
    "Si": "#FFD54F",
    "Li": "#CE93D8",
    "Na": "#7E57C2",
    "K": "#5E35B1",
    "Mg": "#9CCC65",
    "Ca": "#AED581",
    "Fe": "#FF7043",
    "Zn": "#90A4AE",
}

# PubChem-ish: carbon slightly teal-grey, strong O/N (common web 3D look)
PUBCHEM_COLORS: dict[str, str] = {
    "H": "#FFFFFF",
    "C": "#909090",
    "N": "#3050F8",
    "O": "#FF0D0D",
    "F": "#90E050",
    "Cl": "#1FF01F",
    "Br": "#A52A2A",
    "I": "#940094",
    "S": "#FFFF30",
    "P": "#FF8000",
    "B": "#FFB5B5",
    "Si": "#DAA520",
    "Li": "#CC80FF",
    "Na": "#AB5CF2",
    "K": "#8F40D4",
    "Mg": "#8AFF00",
    "Ca": "#3DFF00",
    "Fe": "#E06633",
    "Zn": "#7D80B0",
}

# vim wombat256 / wombat256mod — saturated accents on a dark canvas
# Palette refs: Normal #e3e0d7/#242424, String #95e454, Keyword #88b8f6,
# Constant #e5786d, Function #cae982, Cursor #eae788, Search #d787ff
WOMBAT256_COLORS: dict[str, str] = {
    "H": "#F6F3E8",
    "C": "#C3C6CA",
    "N": "#88B8F6",
    "O": "#E5786D",
    "F": "#95E454",
    "Cl": "#95E454",
    "Br": "#E5786D",
    "I": "#D787FF",
    "S": "#EAE788",
    "P": "#CAE982",
    "B": "#EADEAD",
    "Si": "#D4D987",
    "Li": "#D787FF",
    "Na": "#88B8F6",
    "K": "#D787FF",
    "Mg": "#95E454",
    "Ca": "#CAE982",
    "Fe": "#E5786D",
    "Zn": "#A0A8B0",
}

THEMES: dict[str, dict[str, str]] = {
    "jmol": JMOL_COLORS,
    "rasmol": RASMOL_COLORS,
    "presentation": PRESENTATION_COLORS,
    "pubchem": PUBCHEM_COLORS,
    "wombat256": WOMBAT256_COLORS,
    "wombat": WOMBAT256_COLORS,
}

THEME_BOND_COLORS: dict[str, str] = {
    "jmol": "#E0E0E0",
    "rasmol": "#FFFFFF",
    "presentation": "#CFD8DC",
    "pubchem": "#DDDDDD",
    "wombat256": "#857B6F",
    "wombat": "#857B6F",
}


def style_from_theme(
    name: str = "wombat256",
    *,
    show_carbons: bool = False,
    show_hydrogens: bool = False,
    font_size: int = 20,
    bond_stroke_width: float = 2.8,
) -> AtomStyle:
    """Build an ``AtomStyle`` from a named online color theme."""
    key = name.lower().strip()
    if key not in THEMES:
        raise ValueError(f"Unknown theme {name!r}; choose from {sorted(THEMES)}")
    colors = deepcopy(THEMES[key])
    # Wombat charge accents match the scheme's keyword / constant hues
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


def list_themes() -> list[str]:
    return sorted(THEMES)
