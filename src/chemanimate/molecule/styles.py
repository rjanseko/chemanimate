"""Pure, immutable configuration for selectable 2D molecule render styles.

This module deliberately has no Manim dependency, so style names can be used
by configuration files, CLIs, and chemistry-only code.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, Literal, Mapping, TypeVar

AtomMode = Literal["skeletal", "balls", "space_filling", "presentation"]
AromaticMode = Literal["alternating", "dashed"]

K = TypeVar("K")
V = TypeVar("V")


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
    label_color: str = "#F6F3E8"
    label_font_size: int = 22
    charge_font_size: int = 28
    positive_charge_color: str = "#88B8F6"
    negative_charge_color: str = "#E5786D"
    aromatic_mode: AromaticMode = "alternating"
    glow_layers: int = 0
    glow_color: str = "#88B8F6"

    def color_for(self, symbol: str) -> str:
        return self.colors.get(symbol, self.default_color)

    def radius_for(self, symbol: str) -> float:
        return self.radii.get(symbol, self.default_radius)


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
    default_color="#F6F3E8",
    default_radius=0.0,
    bond_color="#E3E0D7",
    bond_width=4.0,
    bond_gap=0.105,
    label_color="#F6F3E8",
    label_font_size=25,
)

BALL_AND_STICK = MoleculeRenderStyle(
    name="ball-and-stick",
    display_name="Ball-and-stick",
    description="CPK-colored atom balls with narrow, explicit bond sticks.",
    atom_mode="balls",
    colors=CPK_HEX,
    radii=_BALL_RADII,
    default_color="#909090",
    default_radius=0.22,
    bond_color="#D5D9DD",
    bond_width=2.4,
    bond_gap=0.09,
    label_color="#FFFFFF",
    label_font_size=15,
)

SPACE_FILLING = MoleculeRenderStyle(
    name="space-filling",
    display_name="CPK space-filling (2D)",
    description="A 2D, van-der-Waals-inspired overlap view; not a 3D conformer.",
    atom_mode="space_filling",
    colors=CPK_HEX,
    radii=VDW_RADII_2D,
    default_color="#909090",
    default_radius=0.48,
    bond_color="#8A9299",
    bond_width=1.4,
    bond_gap=0.05,
    bond_opacity=0.28,
    label_color="#FFFFFF",
    label_font_size=15,
)

PRESENTATION = MoleculeRenderStyle(
    name="presentation",
    display_name="Presentation / glow",
    description="High-contrast dark-canvas structure with restrained glow layers.",
    atom_mode="presentation",
    colors=PRESENTATION_HEX,
    radii=_PRESENTATION_RADII,
    default_color="#C3C6CA",
    default_radius=0.20,
    bond_color="#E3E0D7",
    bond_width=4.2,
    bond_gap=0.10,
    label_color="#F6F3E8",
    label_font_size=23,
    glow_layers=3,
    glow_color="#88B8F6",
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


__all__ = [
    "BALL_AND_STICK",
    "CPK_HEX",
    "DEFAULT_MOLECULE_RENDER_STYLE",
    "MoleculeRenderStyle",
    "PRESENTATION",
    "PRESENTATION_HEX",
    "SKELETAL",
    "SPACE_FILLING",
    "VDW_RADII_2D",
    "list_molecule_render_styles",
    "resolve_molecule_render_style",
]
