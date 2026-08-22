"""Headless Cielo chemistry: terms, SMARTS transforms, and the basing network.

From-water walks start as an unknown cactus mescaline salt ``(MesH)X``.
The citrate basing network starts from known ``(MesH)H2Cit``.
"""

from __future__ import annotations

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

MESCALINE_SMILES = "COc1cc(CCN)cc(OC)c1OC"
MESCALINIUM_SMILES = "COc1cc(CC[NH3+])cc(OC)c1OC"
DIHYDROGEN_CITRATE_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)[O-]"
CALCIUM_ION_SMILES = "[Ca+2]"
MESCALINE_CITRATE_FORMULA = "(MesH)H₂Cit·1.5H₂O"
MESCALINIUM_PKA = 9.5
CITRIC_PKA = (3.13, 4.76, 6.40)
AMMONIUM_DEPROTONATION = "[NX4+;H3:1]>>[NX3+0;H2:1]"
CARBOXYL_DEPROTONATION = "[CX3:1](=[OX1:2])[OX2H1:3]>>[CX3:1](=[OX1:2])[O-:3]"
# Central citrate carboxyl (the carbon on the tertiary alcohol), not a terminal acid.
AMINE_CITRATE_PROTON_TRANSFER = (
    "[NX3+0;H2:1].[CX3:2](=[OX1])([OX2H1:3])[C:4]([OH])>>"
    "[NX4+;H3:1].[CX3:2](=[OX1])([O-:3])[C:4]([OH])"
)
PKA2, PKA3 = CITRIC_PKA[1], CITRIC_PKA[2]

WATER = Term("water", "O", tex="H2O", phase="l")
HYDROXIDE = Term("hydroxide", "[OH-]", tex="OH-")
CALCIUM = Term("calcium", CALCIUM_ION_SMILES, tex="Ca^2+")
LIME = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
MESCALINIUM = Term("mescalinium", MESCALINIUM_SMILES, tex="MesH+")
# Cactus powder: mescalinium with an unknown counterion. Same graph as MesH+.
MESCALINE_SALT = Term(
    "mescaline_salt", MESCALINIUM_SMILES, tex="(MesH)X", phase="s"
)
DIHYDROGEN_CITRATE = Term(
    "dihydrogen_citrate", DIHYDROGEN_CITRATE_SMILES, tex="H2Cit-"
)
_HYDROGEN_CITRATE = transform(
    DIHYDROGEN_CITRATE, CARBOXYL_DEPROTONATION, key="hydrogen_citrate", tex="HCit^2-"
)
HYDROGEN_CITRATE = _HYDROGEN_CITRATE.product
_CITRATE = transform(
    HYDROGEN_CITRATE, CARBOXYL_DEPROTONATION, key="citrate", tex="Cit^3-"
)
CITRATE = _CITRATE.product
MESCALINE_STEP = transform(
    MESCALINIUM, AMMONIUM_DEPROTONATION, key="mescaline", tex="Mes"
)
MESCALINE = MESCALINE_STEP.product
MESCALINE_OIL = Term(
    "mescaline_oil", MESCALINE.canonical_smiles, tex="Mes", phase="l"
)
CITRIC_ACID = Term(
    "citric_acid", "OC(=O)CC(O)(CC(=O)O)C(=O)O", tex="H3Cit"
)
MESCALINE_CITRATE = Term(
    "mescaline_citrate",
    ".".join((MESCALINIUM.canonical_smiles, DIHYDROGEN_CITRATE.canonical_smiles)),
    tex="(MesH)H2Cit * 1.5 H2O",
    phase="s",
    hydrate=1.5,
    graph=MESCALINIUM.structure_smiles,
)
CALCIUM_CITRATE = Term(
    "calcium_citrate",
    ".".join([CALCIUM_ION_SMILES] * 3 + [CITRATE.canonical_smiles] * 2),
    tex="Ca3(Cit)2 * 4 H2O",
    phase="s",
    hydrate=4.0,
    graph=CITRATE.canonical_smiles,
)
HYDRONIUM = Term("hydronium", "[OH3+]", tex="H3O+", phase="aq")

LIME_STEP = Step(
    key="lime_reservoir",
    reactants=(LIME.as_role("substrate"),),
    products=(CALCIUM, HYDROXIDE * 2),
    kind="dissolution",
    reversible=True,
)
DEPROTONATE_STEP = MESCALINE_STEP.around(
    key="deprotonate",
    reagents=(HYDROXIDE.as_role("reagent"),),
    coproducts=(WATER,),
    reversible=True,
    conditions=Conditions(note="OH-"),
)
DEPROTONATE_POWDER_STEP = transform(
    MESCALINE_SALT,
    AMMONIUM_DEPROTONATION,
    key="mescaline",
    tex="Mes",
    phase="aq",
).around(
    key="deprotonate",
    reagents=(HYDROXIDE.as_role("reagent"),),
    coproducts=(WATER,),
    reversible=True,
    conditions=Conditions(note="OH-"),
)
OIL_OUT_STEP = Step(
    key="oil_out",
    reactants=(MESCALINE.as_role("substrate"),),
    products=(MESCALINE_OIL,),
    kind="phase",
)
SALT_STEP = transform(
    MESCALINE,
    AMINE_CITRATE_PROTON_TRANSFER,
    key="citrate_salt",
    reagents=(CITRIC_ACID.as_role("reagent"),),
    product_keys=("mescalinium", "dihydrogen_citrate"),
    tex=("MesH+", "H2Cit-"),
    conditions=Conditions(note="H3Cit"),
)
CRYSTAL_STEP = Step(
    key="crystallize",
    reactants=(MESCALINIUM, DIHYDROGEN_CITRATE, WATER * 1.5),
    products=(MESCALINE_CITRATE.marked("v"),),
    kind="association",
)

MESCALINE_CITRATE_TRANSITION_PATH = (
    "citrate_a2",
    "citrate_a3",
    "precipitate",
    "deprotonate",
    "oil_out",
)

CIELO_FROM_WATER_TRANSITION_PATH = (
    "lime_reservoir",
    "deprotonate",
    "oil_out",
    "citrate_salt",
    "crystallize",
)


def mescaline_citrate_network() -> ReactionNetwork:
    """Acid/base populations, precipitation and phase exchange during basing."""
    states = (
        ChemicalState(
            "acidic",
            "Acidic salt solution",
            (MESCALINIUM, DIHYDROGEN_CITRATE),
            ph=3.9,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a2",
            "Citrate buffer a2",
            (MESCALINIUM, HYDROGEN_CITRATE),
            ph=PKA2,
            phase="aq",
        ),
        ChemicalState(
            "buffer_a3",
            "Citrate buffer a3",
            (MESCALINIUM, CITRATE, CALCIUM),
            ph=PKA3,
            phase="aq",
        ),
        ChemicalState(
            "buffer_removed",
            "Citrate precipitated",
            (MESCALINIUM, CALCIUM_CITRATE),
            ph=(PKA3, MESCALINIUM_PKA),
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
            "citrate_a2",
            "acidic",
            "buffer_a2",
            _HYDROGEN_CITRATE.around(
                key="citrate_a2",
                reagents=(HYDROXIDE.as_role("reagent"),),
                coproducts=(WATER,),
                reversible=True,
                conditions=Conditions(note="OH-"),
            ),
        ),
        StateTransition(
            "lime_reservoir",
            "buffer_a2",
            "buffer_a2",
            LIME_STEP,
        ),
        StateTransition(
            "citrate_a3",
            "buffer_a2",
            "buffer_a3",
            _CITRATE.around(
                key="citrate_a3",
                reagents=(HYDROXIDE.as_role("reagent"),),
                coproducts=(WATER,),
                reversible=True,
                conditions=Conditions(note="OH-"),
            ),
        ),
        StateTransition(
            "precipitate",
            "buffer_a3",
            "buffer_removed",
            Step(
                key="precipitate",
                reactants=(CALCIUM * 3, CITRATE * 2, WATER * 4),
                products=(CALCIUM_CITRATE.marked("v"),),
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
                reactants=(MESCALINE_OIL.as_role("substrate"), HYDRONIUM.as_role("reagent")),
                products=(MESCALINIUM, WATER),
                conditions=Conditions(note="H3O+"),
            ),
        ),
    )
    return ReactionNetwork(
        title="Mescaline citrate basing — reaction network",
        states=states,
        transitions=transitions,
    )


def mescaline_citrate_pathway() -> ChemicalPathway:
    """Compile the canonical acidic-to-oil traversal from this state model."""
    return compile_chemical_pathway(
        mescaline_citrate_network(),
        transition_ids=MESCALINE_CITRATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
    )


def cielo_from_water_network() -> ReactionNetwork:
    """Editorial states: unknown cactus salt through citrate crystals."""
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
            "Citrate salt",
            (MESCALINIUM, DIHYDROGEN_CITRATE),
            phase="aq",
        ),
        ChemicalState(
            "crystal",
            "Sesquihydrate lattice",
            (MESCALINE_CITRATE,),
            phase="s",
        ),
    )
    transitions = (
        StateTransition("lime_reservoir", "wet", "alkaline", LIME_STEP),
        StateTransition("deprotonate", "alkaline", "freebase_aq", DEPROTONATE_POWDER_STEP),
        StateTransition("oil_out", "freebase_aq", "oil", OIL_OUT_STEP),
        StateTransition("citrate_salt", "oil", "salt", SALT_STEP),
        StateTransition("crystallize", "salt", "crystal", CRYSTAL_STEP),
    )
    return ReactionNetwork(
        title="Cielo from water — conceptual path",
        states=states,
        transitions=transitions,
    )


def cielo_from_water_pathway() -> ChemicalPathway:
    """Compile crumbs-to-crystals chemistry after water has been added."""
    return compile_chemical_pathway(
        cielo_from_water_network(),
        transition_ids=CIELO_FROM_WATER_TRANSITION_PATH,
        source="wet",
        target="crystal",
    )


__all__ = [
    "CIELO_FROM_WATER_TRANSITION_PATH",
    "CITRIC_ACID",
    "CRYSTAL_STEP",
    "DEPROTONATE_POWDER_STEP",
    "DEPROTONATE_STEP",
    "DIHYDROGEN_CITRATE",
    "DIHYDROGEN_CITRATE_SMILES",
    "LIME_STEP",
    "MESCALINE",
    "MESCALINE_CITRATE",
    "MESCALINE_CITRATE_FORMULA",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "MESCALINE_SALT",
    "MESCALINE_STEP",
    "MESCALINE_SMILES",
    "MESCALINIUM",
    "MESCALINIUM_SMILES",
    "OIL_OUT_STEP",
    "SALT_STEP",
    "WATER",
    "cielo_from_water_network",
    "cielo_from_water_pathway",
    "mescaline_citrate_network",
    "mescaline_citrate_pathway",
]
