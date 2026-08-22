"""All molecule styling: element palettes, render treatments, and scene colors.

This module deliberately has no Manim dependency, so style names and palettes
can be used by configuration files and chemistry-only code. Color constants
are plain hex strings (Manim accepts them anywhere a color is expected).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, Literal, Mapping, TypeVar

AtomMode = Literal["skeletal", "balls", "space_filling", "presentation"]
AromaticMode = Literal["alternating", "dashed"]

K = TypeVar("K")
V = TypeVar("V")


@dataclass(frozen=True)
class ScenePalette:
    """Shared presentation colors for Scenes and network cards."""

    ink: str = "#F6F3E8"
    muted: str = "#9EA8B3"
    active: str = "#EAE788"
    aqua: str = "#4FC3F7"
    cation: str = "#88B8F6"
    anion: str = "#E5786D"
    contact: str = "#81D4FA"
    frame: str = "#46515D"
    canvas: str = "#0E1116"
    panel: str = "#171C23"
    matrix: str = "#7A8F4E"
    organic: str = "#C4A35A"
    wet: str = "#1C3A48"
    dry: str = "#2B3526"
    dry_stroke: str = "#8A9A78"


PRESENTATION_PALETTE = ScenePalette()


class FrozenMapping(Mapping[K, V], Generic[K, V]):
    """Small immutable mapping that is safe in Manim deep copies."""

    __slots__ = ("_items",)

    def __init__(self, values: Mapping[K, V]) -> None:
        self._items = tuple(values.items())

    def __getitem__(self, key: K) -> V:
        for item_key, value in self._items:
            if item_key == key:
                return value
        raise KeyError(key)

    def __iter__(self) -> Iterator[K]:
        return (key for key, _ in self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __deepcopy__(self, memo) -> FrozenMapping[K, V]:
        return self


# ---------------------------------------------------------------------------
# Element palettes actually used by MoleculeRenderStyle
# ---------------------------------------------------------------------------

CPK_HEX: Mapping[str, str] = FrozenMapping(
    {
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
    }
)

PRESENTATION_HEX: Mapping[str, str] = FrozenMapping(
    {
        "H": PRESENTATION_PALETTE.ink,
        "C": "#C3C6CA",
        "N": PRESENTATION_PALETTE.cation,
        "O": PRESENTATION_PALETTE.anion,
        "F": "#95E454",
        "Cl": "#95E454",
        "Br": PRESENTATION_PALETTE.anion,
        "I": "#D787FF",
        "S": PRESENTATION_PALETTE.active,
        "P": "#CAE982",
    }
)

VDW_RADII_2D: Mapping[str, float] = FrozenMapping(
    {
        "H": 0.20,
        "C": 0.31,
        "N": 0.30,
        "O": 0.29,
        "F": 0.28,
        "Cl": 0.35,
        "Br": 0.37,
        "I": 0.40,
        "S": 0.35,
        "P": 0.35,
    }
)

# ---------------------------------------------------------------------------
# Render treatments (immutable catalog)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MoleculeRenderStyle:
    """Data-only description of a 2D molecule rendering treatment."""

    name: str
    display_name: str
    description: str
    atom_mode: AtomMode
    colors: Mapping[str, str]
    radii: Mapping[str, float]
    default_color: str
    default_radius: float
    bond_color: str
    bond_width: float
    bond_gap: float
    show_bonds: bool = True
    bond_opacity: float = 1.0
    label_carbons: bool = False
    label_heteroatoms: bool = True
    label_color: str = PRESENTATION_PALETTE.ink
    label_font_size: int = 22
    charge_font_size: int = 28
    positive_charge_color: str = PRESENTATION_PALETTE.cation
    negative_charge_color: str = PRESENTATION_PALETTE.anion
    aromatic_mode: AromaticMode = "alternating"
    glow_layers: int = 0
    glow_color: str = PRESENTATION_PALETTE.cation

    def color_for(self, symbol: str) -> str:
        return self.colors.get(symbol, self.default_color)

    def radius_for(self, symbol: str) -> float:
        return self.radii.get(symbol, self.default_radius)

    def stroke_color_for(self, symbol: str) -> str:
        if self.atom_mode == "presentation":
            return self.label_color
        return self.color_for(symbol)


_BALL_RADII = FrozenMapping(
    {
        "H": 0.11,
        "C": 0.17,
        "N": 0.18,
        "O": 0.18,
        "F": 0.17,
        "Cl": 0.22,
        "Br": 0.24,
        "I": 0.26,
        "S": 0.22,
        "P": 0.22,
    }
)

_SKELETAL_RADII = FrozenMapping({})
_PRESENTATION_RADII = FrozenMapping(
    {
        "H": 0.08,
        "C": 0.11,
        "N": 0.24,
        "O": 0.23,
        "F": 0.22,
        "Cl": 0.25,
        "Br": 0.27,
        "I": 0.29,
        "S": 0.25,
        "P": 0.25,
    }
)

SKELETAL = MoleculeRenderStyle(
    name="skeletal",
    display_name="Skeletal formula",
    description="Conventional 2D line-angle formula with implicit carbon labels.",
    atom_mode="skeletal",
    colors=PRESENTATION_HEX,
    radii=_SKELETAL_RADII,
    default_color=PRESENTATION_PALETTE.ink,
    default_radius=0.0,
    bond_color="#E3E0D7",
    bond_width=4.0,
    bond_gap=0.105,
    label_font_size=25,
)

BALL_AND_STICK = MoleculeRenderStyle(
    name="ball-and-stick",
    display_name="Ball-and-stick",
    description="CPK-colored atom balls with narrow, explicit bond sticks.",
    atom_mode="balls",
    colors=CPK_HEX,
    radii=_BALL_RADII,
    default_color=CPK_HEX["C"],
    default_radius=0.22,
    bond_color="#D5D9DD",
    bond_width=2.4,
    bond_gap=0.09,
    label_color=CPK_HEX["H"],
    label_font_size=15,
)

SPACE_FILLING = MoleculeRenderStyle(
    name="space-filling",
    display_name="CPK space-filling (2D)",
    description="A 2D, van-der-Waals-inspired overlap view; not a 3D conformer.",
    atom_mode="space_filling",
    colors=CPK_HEX,
    radii=VDW_RADII_2D,
    default_color=CPK_HEX["C"],
    default_radius=0.48,
    bond_color="#8A9299",
    bond_width=1.4,
    bond_gap=0.05,
    bond_opacity=0.28,
    label_color=CPK_HEX["H"],
    label_font_size=15,
)

PRESENTATION = MoleculeRenderStyle(
    name="presentation",
    display_name="Presentation / glow",
    description="High-contrast dark-canvas structure with restrained glow layers.",
    atom_mode="presentation",
    colors=PRESENTATION_HEX,
    radii=_PRESENTATION_RADII,
    default_color=PRESENTATION_HEX["C"],
    default_radius=0.20,
    bond_color="#E3E0D7",
    bond_width=4.2,
    bond_gap=0.10,
    label_font_size=23,
    glow_layers=3,
)

DEFAULT_MOLECULE_RENDER_STYLE = SKELETAL

_REGISTRY: Mapping[str, MoleculeRenderStyle] = FrozenMapping(
    {
        style.name: style
        for style in (SKELETAL, BALL_AND_STICK, SPACE_FILLING, PRESENTATION)
    }
)


def list_molecule_render_styles() -> tuple[str, ...]:
    """Return stable public style names in presentation order."""

    return tuple(_REGISTRY)


def resolve_molecule_render_style(
    style: str | MoleculeRenderStyle | None = None,
) -> MoleculeRenderStyle:
    """Resolve a public style name, defaulting to the skeletal formula."""

    if style is None:
        return DEFAULT_MOLECULE_RENDER_STYLE
    if isinstance(style, MoleculeRenderStyle):
        return style
    key = style.lower().strip().replace("_", "-")
    try:
        return _REGISTRY[key]
    except KeyError as exc:
        choices = ", ".join(list_molecule_render_styles())
        raise ValueError(f"Unknown molecule render style {style!r}; choose from {choices}") from exc


def charge_label_text(charge: int) -> str:
    if charge == 0:
        return ""
    if charge == 1:
        return "+"
    if charge == -1:
        return "−"
    sign = "+" if charge > 0 else "−"
    return f"{abs(charge)}{sign}"


__all__ = [
    "BALL_AND_STICK",
    "CPK_HEX",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "MoleculeRenderStyle",
    "PRESENTATION",
    "PRESENTATION_HEX",
    "PRESENTATION_PALETTE",
    "SKELETAL",
    "ScenePalette",
    "SPACE_FILLING",
    "VDW_RADII_2D",
    "charge_label_text",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
]
