"""One dark-canvas palette for scenes, equations, and skeletal molecules.

Manim-free. Color constants are plain hex strings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, Mapping, TypeVar

K = TypeVar("K")
V = TypeVar("V")


@dataclass(frozen=True)
class Palette:
    """Shared colors for Scenes, network cards, and skeletal drawing."""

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
    bond: str = "#E3E0D7"


PALETTE = Palette()

BOND_WIDTH = 3.4
BOND_GAP = 0.105
HETERO_TRIM = 0.20
CARBON_RADIUS = 0.10
HETERO_RADIUS = 0.20
HYDROGEN_RADIUS = 0.14
# On-screen O–H length for hydroxide / water after organic scaling.
COMPACT_INORGANIC_BOND = 0.50
ATOM_FILL = "#141A22"
LABEL_FONT_SIZE = 20
CHARGE_FONT_SIZE = 22
IONIC_DOT_SPACING = 0.15
IONIC_DOT_RADIUS = 0.032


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


ELEMENT_COLOR: Mapping[str, str] = FrozenMapping(
    {
        "H": PALETTE.ink,
        "C": PALETTE.muted,
        "N": PALETTE.cation,
        "O": PALETTE.anion,
        "Ca": PALETTE.cation,
        "F": "#95E454",
        "Cl": "#95E454",
        "Br": PALETTE.anion,
        "I": "#D787FF",
        "S": PALETTE.active,
        "P": "#CAE982",
    }
)


def element_color(symbol: str) -> str:
    return ELEMENT_COLOR.get(symbol, PALETTE.ink)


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
    "ATOM_FILL",
    "BOND_GAP",
    "BOND_WIDTH",
    "CARBON_RADIUS",
    "CHARGE_FONT_SIZE",
    "COMPACT_INORGANIC_BOND",
    "ELEMENT_COLOR",
    "HETERO_RADIUS",
    "HETERO_TRIM",
    "HYDROGEN_RADIUS",
    "IONIC_DOT_RADIUS",
    "IONIC_DOT_SPACING",
    "LABEL_FONT_SIZE",
    "PALETTE",
    "Palette",
    "charge_label_text",
    "element_color",
]
