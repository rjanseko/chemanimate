"""Display-safe roadmap from hydrated cactus matrix to citrate crystals.

This module deliberately contains no Manim imports and no operating parameters.
It models conceptual chemistry and phase-state changes, not a laboratory recipe.
"""

from __future__ import annotations

from dataclasses import dataclass

from chemanimate.demos.mescaline import (
    CALCIUM,
    CITRATE_SALT,
    CITRIC_ACID_SMILES,
    DIHYDROGEN_CITRATE,
    HYDROXIDE,
    LIME,
    MESCALINE,
    MESCALINIUM,
    WATER,
)
from chemanimate.models import Term, reagent
from chemanimate.process import (
    ChemicalState,
    ChemicalStateDiagram,
    StatePathway,
    StateTransition,
    compile_state_pathway,
)


PLANT_MATRIX = reagent(
    "plant_matrix",
    "C",
    tex="matrix",
    phase="s",
)
WET_MATRIX = reagent(
    "wet_matrix",
    "C",
    tex="wet matrix",
    phase="aq",
)
ETHYL_ACETATE = reagent(
    "ethyl_acetate",
    "CCOC(=O)C",
    tex="EtOAc",
    phase="l",
)
CITRIC_ACID = reagent(
    "citric_acid",
    CITRIC_ACID_SMILES,
    tex="H3Cit",
    phase="l",
)
CITRATE_ION_PAIR = reagent(
    "citrate_ion_pair",
    f"{MESCALINIUM.canonical_smiles}.{DIHYDROGEN_CITRATE.canonical_smiles}",
    tex="(MesH)H2Cit",
    phase="l",
)
CITRATE_NUCLEUS = reagent(
    "citrate_nucleus",
    f"{MESCALINIUM.canonical_smiles}.{DIHYDROGEN_CITRATE.canonical_smiles}",
    tex="(MesH)H2Cit * 1.5 H2O",
    phase="s",
    hydrate=1.5,
    structure=MESCALINIUM.canonical_smiles,
)


CACTUS_TO_CRYSTALS_TRANSITION_PATH = (
    "add_water",
    "lime_dissociation",
    "deprotonate_mescalinium",
    "establish_two_phases",
    "partition_freebase",
    "conceptual_transfer",
    "form_citrate_ion_pair",
    "reach_supersaturation",
    "nucleate_citrate",
    "grow_crystals",
)


@dataclass(frozen=True)
class ConceptualAct:
    """A display-safe act label tied directly to roadmap transition IDs."""

    key: str
    label: str
    transition_ids: tuple[str, ...]


CACTUS_TO_CRYSTALS_ACTS = (
    ConceptualAct("hydrate", "HYDRATE", ("add_water", "lime_dissociation")),
    ConceptualAct("freebase", "FREEBASE", ("deprotonate_mescalinium",)),
    ConceptualAct(
        "partition",
        "PARTITION",
        ("establish_two_phases", "partition_freebase", "conceptual_transfer"),
    ),
    ConceptualAct("salt", "CITRATE SALT", ("form_citrate_ion_pair",)),
    ConceptualAct(
        "crystallize",
        "CRYSTALLIZE",
        ("reach_supersaturation", "nucleate_citrate", "grow_crystals"),
    ),
)


def cactus_to_citrate_state_diagram() -> ChemicalStateDiagram:
    """Return the semantic state graph used as the video's only roadmap."""

    states = (
        ChemicalState(
            "dry_mix",
            "Dry cactus powder + lime",
            (Term(PLANT_MATRIX), Term(LIME), Term(MESCALINIUM)),
            phase="solid mixture",
        ),
        ChemicalState(
            "hydrated_matrix",
            "Wetted, swollen plant matrix",
            (Term(WET_MATRIX), Term(LIME), Term(MESCALINIUM), Term(WATER)),
            phase="wet matrix",
        ),
        ChemicalState(
            "basic_matrix",
            "Hydroxide available in the matrix",
            (
                Term(WET_MATRIX),
                Term(CALCIUM),
                Term(HYDROXIDE, 2),
                Term(MESCALINIUM),
            ),
            phase="wet matrix",
        ),
        ChemicalState(
            "freebase_matrix",
            "Neutral mescaline in wet matrix",
            (Term(WET_MATRIX), Term(MESCALINE), Term(CALCIUM), Term(WATER)),
            phase="wet matrix",
        ),
        ChemicalState(
            "two_phases",
            "Aqueous matrix + organic phase",
            (Term(WET_MATRIX), Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
            phase="aq + org",
        ),
        ChemicalState(
            "partitioned",
            "Mescaline distributed into EtOAc",
            (Term(WET_MATRIX), Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            phase="aq + org",
        ),
        ChemicalState(
            "organic_fraction",
            "Conceptual organic-phase transfer",
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            phase="org",
        ),
        ChemicalState(
            "citrate_pairs",
            "Mescalinium–dihydrogen citrate ion pairs",
            (Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="org",
        ),
        ChemicalState(
            "supersaturated",
            "Supersaturated citrate population",
            (Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="supersaturated org",
        ),
        ChemicalState(
            "nuclei",
            "Citrate hydrate nuclei",
            (Term(CITRATE_NUCLEUS), Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="org + s",
        ),
        ChemicalState(
            "crystals",
            "Mescaline citrate sesquihydrate crystals",
            (Term(CITRATE_SALT), Term(ETHYL_ACETATE)),
            phase="org + s",
        ),
    )
    transitions = (
        StateTransition(
            "add_water",
            "dry_mix",
            "hydrated_matrix",
            (Term(PLANT_MATRIX), Term(WATER)),
            (Term(WET_MATRIX), Term(WATER)),
        ),
        StateTransition(
            "lime_dissociation",
            "hydrated_matrix",
            "basic_matrix",
            (Term(LIME),),
            (Term(CALCIUM), Term(HYDROXIDE, 2)),
            reversible=True,
        ),
        StateTransition(
            "deprotonate_mescalinium",
            "basic_matrix",
            "freebase_matrix",
            (Term(MESCALINIUM), Term(HYDROXIDE)),
            (Term(MESCALINE), Term(WATER)),
            reversible=True,
        ),
        StateTransition(
            "establish_two_phases",
            "freebase_matrix",
            "two_phases",
            (Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
            (Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
        ),
        StateTransition(
            "partition_freebase",
            "two_phases",
            "partitioned",
            (Term(MESCALINE, phase="aq"),),
            (Term(MESCALINE, phase="org"),),
            reversible=True,
        ),
        StateTransition(
            "conceptual_transfer",
            "partitioned",
            "organic_fraction",
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
        ),
        StateTransition(
            "form_citrate_ion_pair",
            "organic_fraction",
            "citrate_pairs",
            (Term(MESCALINE), Term(CITRIC_ACID)),
            (Term(CITRATE_ION_PAIR),),
        ),
        StateTransition(
            "reach_supersaturation",
            "citrate_pairs",
            "supersaturated",
            (Term(CITRATE_ION_PAIR),),
            (Term(CITRATE_ION_PAIR),),
        ),
        StateTransition(
            "nucleate_citrate",
            "supersaturated",
            "nuclei",
            (Term(CITRATE_ION_PAIR), Term(WATER, 1.5)),
            (Term(CITRATE_NUCLEUS),),
        ),
        StateTransition(
            "grow_crystals",
            "nuclei",
            "crystals",
            (Term(CITRATE_NUCLEUS),),
            (Term(CITRATE_SALT),),
        ),
    )
    return ChemicalStateDiagram(
        title="From water addition to citrate crystals",
        states=states,
        transitions=transitions,
    )


def cactus_to_citrate_pathway() -> StatePathway:
    """Compile the deterministic water-addition-to-crystal traversal."""

    return compile_state_pathway(
        cactus_to_citrate_state_diagram(),
        transition_ids=CACTUS_TO_CRYSTALS_TRANSITION_PATH,
        source="dry_mix",
        target="crystals",
    )


__all__ = [
    "CACTUS_TO_CRYSTALS_ACTS",
    "CACTUS_TO_CRYSTALS_TRANSITION_PATH",
    "ConceptualAct",
    "cactus_to_citrate_pathway",
    "cactus_to_citrate_state_diagram",
]
