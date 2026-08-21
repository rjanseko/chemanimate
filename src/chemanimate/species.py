"""Named chemical species for research demos.

Structural SMILES, formulas and salt forms live in
:mod:`chemanimate.reference` (Manim-free) and are re-exported here; this module
adds the Manim mobjects built on top of them.
"""

from __future__ import annotations

from manim import DOWN, GREY_B, MathTex, RoundedRectangle, Text, UP, VGroup, WHITE

from chemanimate.ionic import HydrogenBond, IonicContact, WaterMolecule
from chemanimate.molecule import Molecule
from chemanimate.reference import (
    CITRATE_SMILES,
    CITRIC_ACID_SMILES,
    DIHYDROGEN_CITRATE_SMILES,
    DMT_SMILES,
    DMTH_SMILES,
    FUMARIC_ACID_SMILES,
    HYDROGEN_CITRATE_SMILES,
    HYDROGEN_FUMARATE_SMILES,
    MESCALINE_CITRATE_FORMULA,
    MESCALINE_CITRATE_RATIO,
    MESCALINE_FORMULA_TEX,
    MESCALINE_FUMARATE_FORMULA,
    MESCALINE_IUPAC,
    MESCALINE_SMILES,
    MESCALINIUM_SMILES,
    MONOMESCALINE_CITRATE_SESQUIHYDRATE,
    SaltForm,
)
from chemanimate.style import AtomStyle
from chemanimate.themes import style_from_theme

SALT_STYLE = style_from_theme(
    "wombat256",
    show_carbons=False,
    show_hydrogens=False,
    font_size=18,
    bond_stroke_width=2.5,
)

def mescaline(
    *,
    target_span: float = 2.8,
    style: AtomStyle | None = None,
    caption: str | None = "Mes",
    caption_font_size: int = 20,
) -> Molecule:
    """Freebase mescaline (Mes)."""
    return Molecule(
        MESCALINE_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def mescalinium(
    *,
    target_span: float = 2.8,
    style: AtomStyle | None = None,
    caption: str | None = "[MesH]⁺",
    caption_font_size: int = 20,
) -> Molecule:
    """Mescalinium cation (MesH⁺)."""
    return Molecule(
        MESCALINIUM_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def dihydrogen_citrate(
    *,
    target_span: float = 2.4,
    style: AtomStyle | None = None,
    caption: str | None = "H₂Cit⁻",
    caption_font_size: int = 20,
) -> Molecule:
    """Dihydrogen citrate anion H₂Cit⁻."""
    return Molecule(
        DIHYDROGEN_CITRATE_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def citric_acid(
    *,
    target_span: float = 2.4,
    style: AtomStyle | None = None,
    caption: str | None = "H₃Cit",
    caption_font_size: int = 20,
) -> Molecule:
    return Molecule(
        CITRIC_ACID_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )

def fumaric_acid(
    *,
    target_span: float = 2.2,
    style: AtomStyle | None = None,
    caption: str | None = "H₂Fum",
) -> Molecule:
    return Molecule(
        FUMARIC_ACID_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


def hydrogen_fumarate(
    *,
    target_span: float = 2.2,
    style: AtomStyle | None = None,
    caption: str | None = "HFum⁻",
) -> Molecule:
    return Molecule(
        HYDROGEN_FUMARATE_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


def dmt(
    *,
    target_span: float = 2.8,
    style: AtomStyle | None = None,
    caption: str | None = "DMT",
) -> Molecule:
    """N,N-Dimethyltryptamine freebase."""
    return Molecule(
        DMT_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


def dmth(
    *,
    target_span: float = 2.8,
    style: AtomStyle | None = None,
    caption: str | None = "[DMTH]⁺",
) -> Molecule:
    """Protonated DMT (aqueous acid form in A/B extractions)."""
    return Molecule(
        DMTH_SMILES,
        style=style or SALT_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


# --- Ammonia / bleach (chloramine) chemistry ---------------------------------

AMMONIA_SMILES = "N"
HYPOCHLORITE_SMILES = "[O-]Cl"
HOCL_SMILES = "OCl"
CHLORAMINE_SMILES = "NCl"
DICHLORAMINE_SMILES = "N(Cl)Cl"
NITROGEN_TRICHLORIDE_SMILES = "N(Cl)(Cl)Cl"

_BLEACH_STYLE = style_from_theme(
    "jmol",
    show_carbons=False,
    show_hydrogens=True,
    font_size=20,
    bond_stroke_width=3.0,
)


def ammonia(
    *,
    target_span: float = 1.6,
    style: AtomStyle | None = None,
    caption: str | None = "NH₃",
) -> Molecule:
    return Molecule(
        AMMONIA_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        add_hs=True,
        show_charges=True,
        caption=caption,
    )


def hypochlorite(
    *,
    target_span: float = 1.5,
    style: AtomStyle | None = None,
    caption: str | None = "OCl⁻",
) -> Molecule:
    return Molecule(
        HYPOCHLORITE_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


def hypochlorous_acid(
    *,
    target_span: float = 1.5,
    style: AtomStyle | None = None,
    caption: str | None = "HOCl",
) -> Molecule:
    return Molecule(
        HOCL_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        add_hs=True,
        show_charges=True,
        caption=caption,
    )


def chloramine(
    *,
    target_span: float = 1.6,
    style: AtomStyle | None = None,
    caption: str | None = "NH₂Cl",
) -> Molecule:
    return Molecule(
        CHLORAMINE_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        add_hs=True,
        show_charges=True,
        caption=caption,
    )


def dichloramine(
    *,
    target_span: float = 1.7,
    style: AtomStyle | None = None,
    caption: str | None = "NHCl₂",
) -> Molecule:
    return Molecule(
        DICHLORAMINE_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        add_hs=True,
        show_charges=True,
        caption=caption,
    )


def nitrogen_trichloride(
    *,
    target_span: float = 1.8,
    style: AtomStyle | None = None,
    caption: str | None = "NCl₃",
) -> Molecule:
    return Molecule(
        NITROGEN_TRICHLORIDE_SMILES,
        style=style or _BLEACH_STYLE,
        target_span=target_span,
        show_charges=True,
        caption=caption,
    )


def calcium_hydroxide_chip(
    *, font_size: int = 36, name: str | None = "calcium hydroxide"
) -> VGroup:
    """Simple Ca(OH)₂(s) reagent chip (slaked / picking lime)."""
    return reagent_chip(
        r"\mathrm{Ca(OH)_2(s)}",
        font_size=font_size,
        fill_color="#78909C",
        stroke_color="#B0BEC5",
        name=name,
    )


def reagent_chip(
    tex: str,
    *,
    font_size: int = 36,
    fill_color: str = GREY_B,
    stroke_color: str | None = None,
    fill_opacity: float = 0.92,
    name: str | None = None,
    name_font_size: int = 18,
) -> VGroup:
    """Rounded reagent badge with optional plain-English name underneath."""
    from manim import Text

    label = MathTex(tex, font_size=font_size, color=WHITE)
    pad_x, pad_y = 0.45, 0.32
    chip = RoundedRectangle(
        width=label.width + pad_x,
        height=label.height + pad_y,
        corner_radius=0.12,
        color=stroke_color or fill_color,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
        stroke_width=2.5,
    )
    label.move_to(chip.get_center())
    body = VGroup(chip, label)
    if name:
        tag = Text(name, font_size=name_font_size, color="#CFD8DC")
        group = VGroup(body, tag).arrange(DOWN, buff=0.14)
        group.chip = chip
        group.label = label
        group.name_tag = tag
        return group
    group = body
    group.chip = chip
    group.label = label
    return group


class MonomescalineCitrateUnit(VGroup):
    """One formula unit of hydrated (MesH)H₂Cit·1.5H₂O.

    Lattice water is shown explicitly: one full H₂O plus a half-opacity H₂O
    for the 0.5, with dashed H-bond contacts to the ions (schematic).
    """

    def __init__(
        self,
        *,
        separation: float = 2.8,
        salt: SaltForm = MONOMESCALINE_CITRATE_SESQUIHYDRATE,
        show_formula: bool = False,
        show_hydrate_label: bool = True,
        show_ion_captions: bool = True,
        style: AtomStyle | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if salt.cation_count != 1 or salt.anion_count != 1:
            raise NotImplementedError("Only 1:1 salt units are drawn here")

        sty = style or SALT_STYLE
        self.salt = salt
        cat_cap = "[MesH]⁺" if show_ion_captions else None
        an_cap = "H₂Cit⁻" if show_ion_captions else None
        self.cation = mescalinium(caption=cat_cap, style=sty)
        self.anion = dihydrogen_citrate(caption=an_cap, style=sty)
        self.cation.move_to([-separation / 2, 0.25, 0.0])
        self.anion.move_to([separation / 2, 0.25, 0.0])
        self.contact = IonicContact(self.cation, self.anion, color="#81D4FA")

        # Sesquihydrate: 1.0 + 0.5 water of crystallization
        w_full = WaterMolecule(scale=0.28)
        w_half = WaterMolecule(scale=0.28)
        w_half.set_opacity(0.5)
        w_full.move_to([0.0, 1.35, 0.0])
        w_half.move_to([0.7, 1.15, 0.0])
        self.waters = VGroup(w_full, w_half)

        # Schematic H-bonds from waters into the ion pair
        hb1 = HydrogenBond(w_full, self.cation, color="#4FC3F7")
        hb2 = HydrogenBond(w_full, self.anion, color="#4FC3F7")
        hb3 = HydrogenBond(w_half, self.anion, color="#81D4FA")
        self.h_bonds = VGroup(hb1, hb2, hb3)

        self.add(self.cation, self.anion, self.contact, self.h_bonds, self.waters)

        if show_hydrate_label:
            hyd = Text("sesquihydrate · 1½ H₂O", font_size=14, color="#4FC3F7")
            hyd.next_to(self.waters, UP, buff=0.12)
            self.hydrate_label = hyd
            self.add(hyd)

        if show_formula:
            tag = Text(salt.formula, font_size=16)
            tag.next_to(self, DOWN, buff=0.2)
            self.formula_tag = tag
            self.add(tag)


class SesquihydratePair(VGroup):
    """Two formula units sharing three lattice waters (2 × 1.5 = 3 H₂O).

    Makes the fractional hydrate stoichiometry visually exact.
    """

    def __init__(self, *, style: AtomStyle | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        sty = style or SALT_STYLE
        left = MonomescalineCitrateUnit(
            show_formula=False,
            show_hydrate_label=False,
            show_ion_captions=False,
            style=sty,
            separation=2.5,
        )
        right = MonomescalineCitrateUnit(
            show_formula=False,
            show_hydrate_label=False,
            show_ion_captions=False,
            style=sty,
            separation=2.5,
        )
        # Strip per-unit waters; redraw shared hydrate shell
        for unit in (left, right):
            unit.remove(*unit.waters, *unit.h_bonds)
            if hasattr(unit, "hydrate_label"):
                unit.remove(unit.hydrate_label)

        left.move_to([-2.8, 0.0, 0.0])
        right.move_to([2.8, 0.0, 0.0])

        waters = VGroup(*[WaterMolecule(scale=0.3) for _ in range(3)])
        waters[0].move_to([0.0, 1.5, 0.0])
        waters[1].move_to([-0.9, 1.15, 0.0])
        waters[2].move_to([0.9, 1.15, 0.0])

        bonds = VGroup(
            HydrogenBond(waters[0], left.cation),
            HydrogenBond(waters[0], right.anion),
            HydrogenBond(waters[1], left.anion),
            HydrogenBond(waters[2], right.cation),
        )
        label = Text(
            "2 × (MesH)H₂Cit  +  3 H₂O   =   2 × sesquihydrate",
            font_size=18,
            color="#4FC3F7",
        )
        label.next_to(VGroup(left, right, waters), DOWN, buff=0.35)

        self.left = left
        self.right = right
        self.waters = waters
        self.h_bonds = bonds
        self.add(left, right, bonds, waters, label)


def co2_bubble(radius: float = 0.18) -> VGroup:
    """Tiny CO₂ bubble glyph."""
    from manim import Circle, BLUE_A, MathTex

    bubble = Circle(
        radius=radius,
        color=BLUE_A,
        fill_color=BLUE_A,
        fill_opacity=0.35,
        stroke_width=1.5,
    )
    label = MathTex(r"\mathrm{CO_2}", font_size=16, color=BLUE_A)
    label.move_to(bubble.get_center())
    return VGroup(bubble, label)
