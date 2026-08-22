"""Headless Cielo fumarate chemistry: unknown cactus salt to hemifumarate.

Mescaline hemifumarate is anhydrous ``(MesH)2Fum``. Shared lime / freebase hops
come from :mod:`chemanimate.demos.cielo_chemistry`.
"""

from __future__ import annotations

from dataclasses import replace

from chemanimate.demos.cielo_chemistry import (
    CALCIUM,
    CALCIUM_ION_SMILES,
    CARBOXYL_DEPROTONATION,
    DEPROTONATE_POWDER_STEP,
    DEPROTONATE_STEP,
    HYDRONIUM,
    HYDROXIDE,
    LIME,
    LIME_STEP,
    MESCALINE,
    MESCALINE_OIL,
    MESCALINE_SALT,
    MESCALINIUM,
    MESCALINIUM_PKA,
    OIL_OUT_STEP,
    WATER,
)
from chemanimate.models import (
    ChemicalPathway,
    ChemicalState,
    Conditions,
    ReactionNetwork,
    StateTransition,
    Step,
    Term,
    compile_chemical_pathway,
    transform,
)

FUMARIC_SMILES = r"OC(=O)/C=C/C(=O)O"
FUMARIC_PKA = (3.03, 4.44)
PKA2 = FUMARIC_PKA[1]
MESCALINE_FUMARATE_FORMULA = "(MesH)2Fum"
# Two amines and both carboxyls; the trans alkene stays on the mapped carbons.
AMINE_FUMARATE_PROTON_TRANSFER = (
    "[NX3+0;H2:1].[NX3+0;H2:10].[CX3:2](=[OX1:3])([OX2H1:4])[C:5]=[C:6][CX3:7](=[OX1:8])[OX2H1:9]>>"
    "[NX4+;H3:1].[NX4+;H3:10].[CX3:2](=[OX1:3])([O-:4])[C:5]=[C:6][CX3:7](=[OX1:8])[O-:9]"
)

FUMARIC_ACID = Term("fumaric_acid", FUMARIC_SMILES, tex="H2Fum")
_HYDROGEN_FUMARATE = transform(
    FUMARIC_ACID, CARBOXYL_DEPROTONATION, key="hydrogen_fumarate", tex="HFum-"
)
HYDROGEN_FUMARATE = _HYDROGEN_FUMARATE.product
_FUMARATE = transform(
    HYDROGEN_FUMARATE, CARBOXYL_DEPROTONATION, key="fumarate", tex="Fum^2-"
)
FUMARATE = _FUMARATE.product
MESCALINE_FUMARATE = Term(
    "mescaline_fumarate",
    ".".join(
        (
            MESCALINIUM.canonical_smiles,
            FUMARATE.canonical_smiles,
            MESCALINIUM.canonical_smiles,
        )
    ),
    tex="(MesH)2Fum",
    phase="s",
    graph=MESCALINIUM.structure_smiles,
)
CALCIUM_FUMARATE = Term(
    "calcium_fumarate",
    ".".join((CALCIUM_ION_SMILES, FUMARATE.canonical_smiles)),
    tex="CaFum",
    phase="s",
    graph=FUMARATE.canonical_smiles,
)

_SALT = transform(
    MESCALINE,
    AMINE_FUMARATE_PROTON_TRANSFER,
    key="fumarate_salt",
    reagents=(MESCALINE.as_role("reagent"), FUMARIC_ACID.as_role("reagent")),
    product_keys=("mescalinium", "mescalinium_b", "fumarate"),
    tex=("MesH+", "MesH+", "Fum^2-"),
    conditions=Conditions(note="H2Fum"),
)
SALT_STEP = replace(
    _SALT,
    reactants=(MESCALINE.as_role("substrate") * 2, FUMARIC_ACID.as_role("reagent")),
    products=(MESCALINIUM * 2, FUMARATE),
)
CRYSTAL_STEP = Step(
    key="crystallize",
    reactants=(MESCALINIUM * 2, FUMARATE),
    products=(MESCALINE_FUMARATE.marked("v"),),
    kind="association",
)

MESCALINE_FUMARATE_TRANSITION_PATH = (
    "precipitate",
    "deprotonate",
    "oil_out",
)
CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH = (
    "lime_reservoir",
    "deprotonate",
    "oil_out",
    "fumarate_salt",
    "crystallize",
)


def mescaline_fumarate_network() -> ReactionNetwork:
    """Acid/base populations, precipitation and phase exchange during basing."""
    states = (
        ChemicalState(
            "acidic",
            "Acidic salt solution",
            (MESCALINIUM * 2, FUMARATE),
            ph=FUMARIC_PKA[0],
            phase="aq",
        ),
        ChemicalState(
            "buffer_removed",
            "Fumarate precipitated",
            (MESCALINIUM * 2, CALCIUM_FUMARATE),
            ph=(PKA2, MESCALINIUM_PKA),
            phase="aq + s",
        ),
        ChemicalState(
            "freebase_aq",
            "Neutral freebase",
            (MESCALINE,),
            ph=(MESCALINIUM_PKA, 12.4),
            phase="aq",
        ),
        ChemicalState(
            "oil",
            "Separated freebase",
            (MESCALINE_OIL,),
            ph=(11.0, 12.4),
            phase="l + aq",
        ),
    )
    transitions = (
        StateTransition(
            "lime_reservoir",
            "acidic",
            "acidic",
            LIME_STEP,
        ),
        StateTransition(
            "precipitate",
            "acidic",
            "buffer_removed",
            Step(
                key="precipitate",
                reactants=(CALCIUM, FUMARATE),
                products=(CALCIUM_FUMARATE.marked("v"),),
                kind="association",
            ),
        ),
        StateTransition(
            "deprotonate",
            "buffer_removed",
            "freebase_aq",
            DEPROTONATE_STEP,
        ),
        StateTransition(
            "oil_out",
            "freebase_aq",
            "oil",
            OIL_OUT_STEP,
        ),
        StateTransition(
            "redissolve",
            "oil",
            "freebase_aq",
            Step(
                key="redissolve",
                reactants=(MESCALINE_OIL.as_role("substrate"),),
                products=(MESCALINE,),
                kind="phase",
            ),
        ),
        StateTransition(
            "acid_reset",
            "oil",
            "acidic",
            Step(
                key="acid_reset",
                reactants=(
                    MESCALINE_OIL.as_role("substrate"),
                    HYDRONIUM.as_role("reagent"),
                ),
                products=(MESCALINIUM, WATER),
                conditions=Conditions(note="H3O+"),
            ),
        ),
    )
    return ReactionNetwork(
        title="Mescaline fumarate basing — reaction network",
        states=states,
        transitions=transitions,
    )


def mescaline_fumarate_pathway() -> ChemicalPathway:
    """Compile the canonical acidic-to-oil traversal from this state model."""
    return compile_chemical_pathway(
        mescaline_fumarate_network(),
        transition_ids=MESCALINE_FUMARATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
    )


def cielo_fumarate_from_water_network() -> ReactionNetwork:
    """Editorial states: unknown cactus salt through anhydrous hemifumarate."""
    states = (
        ChemicalState(
            "wet",
            "Wetted crumbs",
            (MESCALINE_SALT, LIME, WATER),
            phase="aq + s",
        ),
        ChemicalState(
            "alkaline",
            "Lime dissolved",
            (MESCALINE_SALT, CALCIUM, HYDROXIDE),
            phase="aq + s",
        ),
        ChemicalState(
            "freebase_aq",
            "Neutral freebase",
            (MESCALINE,),
            phase="aq",
        ),
        ChemicalState(
            "oil",
            "Separated freebase",
            (MESCALINE_OIL,),
            phase="l + aq",
        ),
        ChemicalState(
            "salt",
            "Hemifumarate salt",
            (MESCALINIUM * 2, FUMARATE),
            phase="aq",
        ),
        ChemicalState(
            "crystal",
            "Anhydrous lattice",
            (MESCALINE_FUMARATE,),
            phase="s",
        ),
    )
    transitions = (
        StateTransition("lime_reservoir", "wet", "alkaline", LIME_STEP),
        StateTransition("deprotonate", "alkaline", "freebase_aq", DEPROTONATE_POWDER_STEP),
        StateTransition("oil_out", "freebase_aq", "oil", OIL_OUT_STEP),
        StateTransition("fumarate_salt", "oil", "salt", SALT_STEP),
        StateTransition("crystallize", "salt", "crystal", CRYSTAL_STEP),
    )
    return ReactionNetwork(
        title="Cielo from water — fumarate path",
        states=states,
        transitions=transitions,
    )


def cielo_fumarate_from_water_pathway() -> ChemicalPathway:
    """Compile crumbs-to-crystals chemistry after water has been added."""
    return compile_chemical_pathway(
        cielo_fumarate_from_water_network(),
        transition_ids=CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH,
        source="wet",
        target="crystal",
    )


__all__ = [
    "CIELO_FUMARATE_FROM_WATER_TRANSITION_PATH",
    "CRYSTAL_STEP",
    "FUMARATE",
    "FUMARIC_ACID",
    "FUMARIC_SMILES",
    "HYDROGEN_FUMARATE",
    "MESCALINE_FUMARATE",
    "MESCALINE_FUMARATE_FORMULA",
    "MESCALINE_FUMARATE_TRANSITION_PATH",
    "SALT_STEP",
    "cielo_fumarate_from_water_network",
    "cielo_fumarate_from_water_pathway",
    "mescaline_fumarate_network",
    "mescaline_fumarate_pathway",
]
