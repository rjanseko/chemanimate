"""Display-safe roadmap from hydrated cactus matrix to citrate crystals.

This module deliberately contains no Manim imports and no operating parameters.
It models conceptual chemistry and phase-state changes, not a laboratory recipe.
"""

from __future__ import annotations

from dataclasses import dataclass

from chemanimate.demos.mescaline import (
    CALCIUM,
    CITRATE_SALT,
    DIHYDROGEN_CITRATE,
    HYDROXIDE,
    LIME,
    MESCALINE,
    MESCALINIUM,
    WATER,
)
from chemanimate.demos.reference import CITRIC_ACID_SMILES
from chemanimate.process.model import Term, reagent
from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)
from chemanimate.process.state_video import StateVideoPlan, compile_state_video


PLANT_MATRIX = reagent(
    "plant_matrix",
    "schematic plant matrix",
    "C",
    tex="matrix",
    phase="s",
    notes="Schematic carrier only; not a molecular structure of cactus tissue.",
)
WET_MATRIX = reagent(
    "wet_matrix",
    "schematic hydrated plant matrix",
    "C",
    tex="wet matrix",
    phase="aq",
    notes="Schematic hydrated carrier.",
)
ETHYL_ACETATE = reagent(
    "ethyl_acetate",
    "ethyl acetate",
    "CCOC(=O)C",
    tex="EtOAc",
    phase="l",
)
CITRIC_ACID = reagent(
    "citric_acid",
    "citric acid",
    CITRIC_ACID_SMILES,
    tex="H3Cit",
    phase="l",
)
CITRATE_ION_PAIR = reagent(
    "citrate_ion_pair",
    "mescalinium dihydrogen citrate ion pair",
    f"{MESCALINIUM.canonical_smiles}.{DIHYDROGEN_CITRATE.canonical_smiles}",
    tex="(MesH)H2Cit",
    phase="l",
    notes="Ionic association; no covalent bond or coordination geometry implied.",
)
CITRATE_NUCLEUS = reagent(
    "citrate_nucleus",
    "mescaline citrate hydrate nucleus",
    f"{MESCALINIUM.canonical_smiles}.{DIHYDROGEN_CITRATE.canonical_smiles}",
    tex="(MesH)H2Cit * 1.5 H2O",
    phase="s",
    hydrate=1.5,
    structure=MESCALINIUM.canonical_smiles,
    notes="Schematic nucleus of the established citrate sesquihydrate.",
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
            note="The story begins here, before water enters the vessel.",
        ),
        ChemicalState(
            "hydrated_matrix",
            "Wetted, swollen plant matrix",
            (Term(WET_MATRIX), Term(LIME), Term(MESCALINIUM), Term(WATER)),
            phase="wet matrix",
            note="Water hydrates the schematic matrix and makes an aqueous microenvironment.",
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
            note="Available lime establishes a Ca²⁺ / OH⁻ dissolution equilibrium.",
        ),
        ChemicalState(
            "freebase_matrix",
            "Neutral mescaline in wet matrix",
            (Term(WET_MATRIX), Term(MESCALINE), Term(CALCIUM), Term(WATER)),
            phase="wet matrix",
            note="Acid–base equilibrium shifts MesH⁺ toward neutral Mes.",
        ),
        ChemicalState(
            "two_phases",
            "Aqueous matrix + organic phase",
            (Term(WET_MATRIX), Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
            phase="aq + org",
            note="Two liquid regions are shown schematically.",
        ),
        ChemicalState(
            "partitioned",
            "Mescaline distributed into EtOAc",
            (Term(WET_MATRIX), Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            phase="aq + org",
            note="Partition is physical redistribution, not a chemical reaction.",
        ),
        ChemicalState(
            "organic_fraction",
            "Conceptual organic-phase transfer",
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            phase="org",
            note="Only phase continuity is depicted; no handling instructions are implied.",
        ),
        ChemicalState(
            "citrate_pairs",
            "Mescalinium–dihydrogen citrate ion pairs",
            (Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="org",
            note="Proton transfer creates MesH⁺ and H₂Cit⁻; the pairing is ionic.",
        ),
        ChemicalState(
            "supersaturated",
            "Supersaturated citrate population",
            (Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="supersaturated org",
            note="Supersaturation is a solution-state condition, not covalent change.",
        ),
        ChemicalState(
            "nuclei",
            "Citrate hydrate nuclei",
            (Term(CITRATE_NUCLEUS), Term(CITRATE_ION_PAIR), Term(ETHYL_ACETATE)),
            phase="org + s",
            note="Small ordered clusters act as schematic crystal nuclei.",
        ),
        ChemicalState(
            "crystals",
            "Mescaline citrate sesquihydrate crystals",
            (Term(CITRATE_SALT), Term(ETHYL_ACETATE)),
            phase="org + s",
            note="Final solid: (MesH)H₂Cit·1.5H₂O — not calcium citrate.",
        ),
    )
    transitions = (
        StateTransition(
            "add_water",
            "dry_mix",
            "hydrated_matrix",
            "Water wets and swells the matrix",
            (Term(PLANT_MATRIX), Term(WATER)),
            (Term(WET_MATRIX), Term(WATER)),
            kind="hydration",
        ),
        StateTransition(
            "lime_dissociation",
            "hydrated_matrix",
            "basic_matrix",
            "Available lime releases ions",
            (Term(LIME),),
            (Term(CALCIUM), Term(HYDROXIDE, 2)),
            reversible=True,
            equilibrium=True,
            kind="equilibrium",
        ),
        StateTransition(
            "deprotonate_mescalinium",
            "basic_matrix",
            "freebase_matrix",
            "Mescalinium exchanges a proton",
            (Term(MESCALINIUM), Term(HYDROXIDE)),
            (Term(MESCALINE), Term(WATER)),
            reversible=True,
            equilibrium=True,
            kind="acid_base",
        ),
        StateTransition(
            "establish_two_phases",
            "freebase_matrix",
            "two_phases",
            "A distinct organic region appears",
            (Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
            (Term(MESCALINE, phase="aq"), Term(ETHYL_ACETATE)),
            kind="phase_setup",
        ),
        StateTransition(
            "partition_freebase",
            "two_phases",
            "partitioned",
            "Neutral mescaline partitions",
            (Term(MESCALINE, phase="aq"),),
            (Term(MESCALINE, phase="org"),),
            reversible=True,
            equilibrium=True,
            kind="partition",
        ),
        StateTransition(
            "conceptual_transfer",
            "partitioned",
            "organic_fraction",
            "Organic fraction continues",
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            (Term(MESCALINE, phase="org"), Term(ETHYL_ACETATE)),
            kind="phase_transfer",
        ),
        StateTransition(
            "form_citrate_ion_pair",
            "organic_fraction",
            "citrate_pairs",
            "Citrate salt ion pair forms",
            (Term(MESCALINE), Term(CITRIC_ACID)),
            (Term(CITRATE_ION_PAIR),),
            kind="acid_base",
        ),
        StateTransition(
            "reach_supersaturation",
            "citrate_pairs",
            "supersaturated",
            "Ion-pair population becomes supersaturated",
            (Term(CITRATE_ION_PAIR),),
            (Term(CITRATE_ION_PAIR),),
            kind="phase_state",
        ),
        StateTransition(
            "nucleate_citrate",
            "supersaturated",
            "nuclei",
            "Citrate hydrate nuclei appear",
            (Term(CITRATE_ION_PAIR), Term(WATER, 1.5)),
            (Term(CITRATE_NUCLEUS),),
            kind="nucleation",
        ),
        StateTransition(
            "grow_crystals",
            "nuclei",
            "crystals",
            "Nuclei grow into visible crystals",
            (Term(CITRATE_NUCLEUS),),
            (Term(CITRATE_SALT),),
            kind="crystallization",
        ),
    )
    return ChemicalStateDiagram(
        title="From water addition to citrate crystals",
        subtitle="Conceptual chemistry and phase-state continuity",
        states=states,
        transitions=transitions,
    )


def cactus_to_citrate_video_plan() -> StateVideoPlan:
    """Compile the deterministic water-addition-to-crystal traversal."""

    return compile_state_video(
        cactus_to_citrate_state_diagram(),
        transition_ids=CACTUS_TO_CRYSTALS_TRANSITION_PATH,
        source="dry_mix",
        target="crystals",
    )


__all__ = [
    "CACTUS_TO_CRYSTALS_ACTS",
    "CACTUS_TO_CRYSTALS_TRANSITION_PATH",
    "ConceptualAct",
    "cactus_to_citrate_state_diagram",
    "cactus_to_citrate_video_plan",
]
