"""Mescaline citrate → freebase by lime basing: reagents and cyclic states.

Chemistry, in order of what actually controls the pH:

1. ``(MesH)H2Cit * 1.5 H2O`` dissolves to ``MesH+`` + ``H2Cit-`` + water of
   hydration. ``H2Cit-`` is amphiprotic, so the fresh solution sits near
   ½(pKa1 + pKa2) ≈ 3.9 — far below the ammonium pKa, so the alkaloid stays
   fully protonated and water-soluble.
2. ``Ca(OH)2`` is only sparingly soluble (Ksp ≈ 5.5e-6); the undissolved solid
   is a hydroxide reservoir that keeps feeding OH⁻ as it is consumed.
3. OH⁻ titrates the citrate system in two buffer stages, pinning the pH near
   pKa2 (4.76) and then pKa3 (6.40). Nothing happens to the alkaloid yet — the
   citrate is a much stronger acid and soaks up every hydroxide equivalent.
4. Once ``Cit^3-`` exists, ``Ca^2+`` from the lime removes it as
   ``Ca3(Cit)2 * 4 H2O`` (Ksp ~1e-13). This is the branch that matters: it
   destroys the buffer instead of just neutralising it, so the pH is free to run.
5. With the buffer gone the pH climbs past the ammonium pKa (9.5) and ``MesH+``
   is deprotonated to freebase ``Mes``.
6. Freebase mescaline is poorly water-soluble (log P ≈ 0.8) and separates out.

Products for the three deprotonations are *derived* by running reaction SMARTS
through RDKit rather than being written down, so a wrong SMARTS fails loudly.
"""

from __future__ import annotations

from dataclasses import dataclass

from chemanimate.process import (
    ChemicalState,
    ChemicalStateDiagram,
    StatePlan,
    StateTransition,
    Term,
    compile_state_plan,
    derive,
    reagent,
)

MESCALINE_SMILES = "COc1cc(CCN)cc(OC)c1OC"
MESCALINIUM_SMILES = "COc1cc(CC[NH3+])cc(OC)c1OC"
CITRIC_ACID_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)O"
DIHYDROGEN_CITRATE_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)[O-]"
HYDROGEN_CITRATE_SMILES = "O=C([O-])CC(O)(CC(=O)O)C(=O)[O-]"
CITRATE_SMILES = "O=C([O-])CC(O)(CC(=O)[O-])C(=O)[O-]"
CALCIUM_ION_SMILES = "[Ca+2]"
HYDROXIDE_SMILES = "[OH-]"
WATER_SMILES = "O"
CALCIUM_HYDROXIDE_SMILES = "[Ca+2].[OH-].[OH-]"

MESCALINE_CITRATE_FORMULA = "(MesH)H₂Cit·1.5H₂O"
MESCALINIUM_PKA = 9.5
CITRIC_PKA = (3.13, 4.76, 6.40)


@dataclass(frozen=True)
class SaltForm:
    """Stoichiometric description of a solid salt form."""

    name: str
    formula: str
    cation_smiles: str
    anion_smiles: str
    cation_count: int
    anion_count: int
    water_count: float
    notes: str = ""


MONOMESCALINE_CITRATE_SESQUIHYDRATE = SaltForm(
    name="monomescaline citrate sesquihydrate",
    formula=MESCALINE_CITRATE_FORMULA,
    cation_smiles=MESCALINIUM_SMILES,
    anion_smiles=DIHYDROGEN_CITRATE_SMILES,
    cation_count=1,
    anion_count=1,
    water_count=1.5,
    notes=(
        "CIELO citrate product; ~491 mg/g mescaline, ~447 mg/g citric acid, "
        "~63 mg/g water (Nexus / Altitude Consulting)."
    ),
)

#: Primary ammonium → amine. Charge is dropped explicitly; RDKit keeps it otherwise.
AMMONIUM_DEPROTONATION = "[NX4+;H3:1]>>[NX3+0;H2:1]"
#: Carboxylic acid → carboxylate (equivalent citrate arms collapse on canonicalisation).
CARBOXYL_DEPROTONATION = "[CX3:1](=[OX1:2])[OX2H1:3]>>[CX3:1](=[OX1:2])[O-:3]"

PKA1, PKA2, PKA3 = CITRIC_PKA

WATER = reagent("water", "water", WATER_SMILES, tex="H2O", phase="l")
HYDROXIDE = reagent("hydroxide", "hydroxide", HYDROXIDE_SMILES, tex="OH-")
CALCIUM = reagent("calcium", "calcium ion", CALCIUM_ION_SMILES, tex="Ca^2+")

LIME = reagent(
    "lime",
    "slaked lime",
    CALCIUM_HYDROXIDE_SMILES,
    tex="Ca(OH)2",
    phase="s",
)

MESCALINIUM = reagent(
    "mescalinium",
    "mescalinium cation",
    MESCALINIUM_SMILES,
    tex="MesH+",
)

DIHYDROGEN_CITRATE = reagent(
    "dihydrogen_citrate",
    "dihydrogen citrate",
    DIHYDROGEN_CITRATE_SMILES,
    tex="H2Cit-",
)

CITRATE_SALT = reagent(
    "citrate_salt",
    "mescaline citrate sesquihydrate",
    f"{MESCALINIUM_SMILES}.{DIHYDROGEN_CITRATE_SMILES}",
    tex="(MesH)H2Cit * 1.5 H2O",
    phase="s",
    hydrate=1.5,
    structure=MESCALINIUM_SMILES,
)

HYDROGEN_CITRATE = derive(
    DIHYDROGEN_CITRATE,
    CARBOXYL_DEPROTONATION,
    key="hydrogen_citrate",
    name="hydrogen citrate",
    tex="HCit^2-",
)

CITRATE = derive(
    HYDROGEN_CITRATE,
    CARBOXYL_DEPROTONATION,
    key="citrate",
    name="citrate",
    tex="Cit^3-",
)

MESCALINE = derive(
    MESCALINIUM,
    AMMONIUM_DEPROTONATION,
    key="mescaline",
    name="mescaline freebase",
    tex="Mes",
)

MESCALINE_OIL = reagent(
    "mescaline_oil",
    "freebase oil",
    MESCALINE.canonical_smiles,
    tex="Mes",
    phase="l",
)

CALCIUM_CITRATE = reagent(
    "calcium_citrate",
    "calcium citrate tetrahydrate",
    ".".join([CALCIUM_ION_SMILES] * 3 + [CITRATE.canonical_smiles] * 2),
    tex="Ca3(Cit)2 * 4 H2O",
    phase="s",
    hydrate=4.0,
    structure=CITRATE.canonical_smiles,
)

HYDRONIUM = reagent(
    "hydronium", "hydronium", "[OH3+]", tex="H3O+", phase="aq"
)

MESCALINE_CITRATE_TRANSITION_PATH = (
    "citrate_a2",
    "citrate_a3",
    "precipitate",
    "deprotonate",
    "oil_out",
)


def mescaline_citrate_state_diagram() -> ChemicalStateDiagram:
    """Acid/base populations, precipitation and phase exchange during basing."""
    states = (
        ChemicalState(
            "acidic",
            "Acidic salt solution",
            (Term(MESCALINIUM), Term(DIHYDROGEN_CITRATE)),
            ph=3.9,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a2",
            "Citrate buffer a2",
            (Term(MESCALINIUM), Term(HYDROGEN_CITRATE)),
            ph=PKA2,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a3",
            "Citrate buffer a3",
            (Term(MESCALINIUM), Term(CITRATE), Term(CALCIUM)),
            ph=PKA3,
            phase="aq",
        ),
        ChemicalState(
            "buffer_removed",
            "Citrate precipitated",
            (Term(MESCALINIUM), Term(CALCIUM_CITRATE)),
            ph=(PKA3, MESCALINIUM_PKA),
            phase="aq + s",
        ),
        ChemicalState(
            "freebase_aq",
            "Neutral freebase",
            (Term(MESCALINE),),
            ph=(MESCALINIUM_PKA, 12.4),
            phase="aq",
        ),
        ChemicalState(
            "oil",
            "Separated freebase",
            (Term(MESCALINE_OIL),),
            ph=(11.0, 12.4),
            phase="l + aq",
        ),
    )
    transitions = (
        StateTransition(
            "citrate_a2",
            "acidic",
            "buffer_a2",
            "Second citrate deprotonation",
            (Term(DIHYDROGEN_CITRATE), Term(HYDROXIDE)),
            (Term(HYDROGEN_CITRATE), Term(WATER)),
            reversible=True,
            equilibrium=True,
            conditions="OH-",
            kind="acid_base",
        ),
        StateTransition(
            "lime_reservoir",
            "buffer_a2",
            "buffer_a2",
            "Lime hydroxide reservoir",
            (Term(LIME),),
            (Term(CALCIUM), Term(HYDROXIDE, 2)),
            reversible=True,
            equilibrium=True,
            kind="equilibrium",
        ),
        StateTransition(
            "citrate_a3",
            "buffer_a2",
            "buffer_a3",
            "Third citrate deprotonation",
            (Term(HYDROGEN_CITRATE), Term(HYDROXIDE)),
            (Term(CITRATE), Term(WATER)),
            reversible=True,
            equilibrium=True,
            conditions="OH-",
            kind="acid_base",
        ),
        StateTransition(
            "precipitate",
            "buffer_a3",
            "buffer_removed",
            "Calcium citrate precipitation",
            (Term(CALCIUM, 3), Term(CITRATE, 2), Term(WATER, 4)),
            (Term(CALCIUM_CITRATE, marker="v"),),
            kind="precipitation",
        ),
        StateTransition(
            "deprotonate",
            "buffer_removed",
            "freebase_aq",
            "Mescalinium deprotonation",
            (Term(MESCALINIUM), Term(HYDROXIDE)),
            (Term(MESCALINE), Term(WATER)),
            reversible=True,
            equilibrium=True,
            conditions="OH-",
            kind="acid_base",
        ),
        StateTransition(
            "oil_out",
            "freebase_aq",
            "oil",
            "Freebase oils out",
            (Term(MESCALINE),),
            (Term(MESCALINE_OIL),),
            kind="partition",
        ),
        StateTransition(
            "redissolve",
            "oil",
            "freebase_aq",
            "Freebase redissolves",
            (Term(MESCALINE_OIL),),
            (Term(MESCALINE),),
            kind="partition",
        ),
        StateTransition(
            "acid_reset",
            "oil",
            "acidic",
            "Acidification returns the salt",
            (Term(MESCALINE_OIL), Term(HYDRONIUM)),
            (Term(MESCALINIUM), Term(WATER)),
            conditions="H3O+",
            kind="acid_base",
        ),
    )
    return ChemicalStateDiagram(
        title="Mescaline citrate basing — state space",
        states=states,
        transitions=transitions,
    )


def mescaline_citrate_plan() -> StatePlan:
    """Compile the canonical acidic-to-oil traversal from this state model."""

    return compile_state_plan(
        mescaline_citrate_state_diagram(),
        transition_ids=MESCALINE_CITRATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
    )


def _salt_style():
    from chemanimate.styles import style_from_theme

    return style_from_theme(
        "wombat256",
        show_carbons=False,
        show_hydrogens=False,
        font_size=18,
        bond_stroke_width=2.5,
    )


def mescaline(*, target_span: float = 2.8, style=None, caption: str | None = "Mes", caption_font_size: int = 20):
    """Freebase mescaline (Mes)."""
    from chemanimate.models import Molecule

    return Molecule(
        MESCALINE_SMILES,
        style=style or _salt_style(),
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def mescalinium(
    *,
    target_span: float = 2.8,
    style=None,
    caption: str | None = "[MesH]⁺",
    caption_font_size: int = 20,
):
    """Mescalinium cation (MesH⁺)."""
    from chemanimate.models import Molecule

    return Molecule(
        MESCALINIUM_SMILES,
        style=style or _salt_style(),
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def dihydrogen_citrate(
    *,
    target_span: float = 2.4,
    style=None,
    caption: str | None = "H₂Cit⁻",
    caption_font_size: int = 20,
):
    """Dihydrogen citrate anion H₂Cit⁻."""
    from chemanimate.models import Molecule

    return Molecule(
        DIHYDROGEN_CITRATE_SMILES,
        style=style or _salt_style(),
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


def citric_acid(
    *,
    target_span: float = 2.4,
    style=None,
    caption: str | None = "H₃Cit",
    caption_font_size: int = 20,
):
    from chemanimate.models import Molecule

    return Molecule(
        CITRIC_ACID_SMILES,
        style=style or _salt_style(),
        target_span=target_span,
        show_charges=True,
        caption=caption,
        caption_font_size=caption_font_size,
    )


__all__ = [
    "AMMONIUM_DEPROTONATION",
    "CARBOXYL_DEPROTONATION",
    "CITRATE_SMILES",
    "CITRIC_ACID_SMILES",
    "DIHYDROGEN_CITRATE_SMILES",
    "HYDROGEN_CITRATE_SMILES",
    "HYDRONIUM",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_SMILES",
    "MESCALINIUM_PKA",
    "MESCALINIUM_SMILES",
    "MONOMESCALINE_CITRATE_SESQUIHYDRATE",
    "SaltForm",
    "citric_acid",
    "dihydrogen_citrate",
    "mescaline",
    "mescaline_citrate_plan",
    "mescaline_citrate_state_diagram",
    "mescalinium",
]
