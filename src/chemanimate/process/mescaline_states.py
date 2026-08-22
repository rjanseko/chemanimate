"""Mescaline citrate basing viewed as possible chemical system states."""

from __future__ import annotations

from chemanimate.process.mescaline import (
    CALCIUM,
    CALCIUM_CITRATE,
    CITRATE,
    DIHYDROGEN_CITRATE,
    HYDROGEN_CITRATE,
    HYDROXIDE,
    LIME,
    MESCALINE,
    MESCALINE_OIL,
    MESCALINIUM,
    PKA2,
    PKA3,
    WATER,
)
from chemanimate.process.model import BufferNote, ConstantNote, Term, reagent
from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)
from chemanimate.process.state_video import StateVideoPlan, compile_state_video
from chemanimate.reference import (
    CALCIUM_CITRATE_KSP,
    LIME_KSP,
    MESCALINE_LOGP,
    MESCALINIUM_PKA,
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
            solvent="water",
            note="MesH+ dominates; citrate is H2Cit-",
        ),
        ChemicalState(
            "buffer_a2",
            "Citrate buffer a2",
            (Term(MESCALINIUM), Term(HYDROGEN_CITRATE)),
            ph=PKA2,
            phase="aq",
            solvent="water",
        ),
        ChemicalState(
            "buffer_a3",
            "Citrate buffer a3",
            (Term(MESCALINIUM), Term(CITRATE), Term(CALCIUM)),
            ph=PKA3,
            phase="aq",
            solvent="water",
        ),
        ChemicalState(
            "buffer_removed",
            "Citrate precipitated",
            (Term(MESCALINIUM), Term(CALCIUM_CITRATE)),
            ph=(PKA3, MESCALINIUM_PKA),
            phase="aq + s",
            solvent="water",
            note="solid citrate sink releases the pH",
        ),
        ChemicalState(
            "freebase_aq",
            "Neutral freebase",
            (Term(MESCALINE),),
            ph=(MESCALINIUM_PKA, 12.4),
            phase="aq",
            solvent="water",
        ),
        ChemicalState(
            "oil",
            "Separated freebase",
            (Term(MESCALINE_OIL),),
            ph=(11.0, 12.4),
            phase="l + aq",
            solvent="water",
            note="neutral Mes oils out",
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
            note=BufferNote("H2Cit-", "HCit^2-", PKA2, label="a2"),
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
            equilibrium_constant=ConstantNote("Ksp", LIME_KSP),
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
            note=BufferNote("HCit^2-", "Cit^3-", PKA3, label="a3"),
            kind="acid_base",
        ),
        StateTransition(
            "precipitate",
            "buffer_a3",
            "buffer_removed",
            "Calcium citrate precipitation",
            (Term(CALCIUM, 3), Term(CITRATE, 2), Term(WATER, 4)),
            (Term(CALCIUM_CITRATE, marker="v"),),
            equilibrium_constant=ConstantNote("Ksp", CALCIUM_CITRATE_KSP),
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
            note=BufferNote("MesH+", "Mes", MESCALINIUM_PKA),
            kind="acid_base",
        ),
        StateTransition(
            "oil_out",
            "freebase_aq",
            "oil",
            "Freebase oils out",
            (Term(MESCALINE),),
            (Term(MESCALINE_OIL),),
            equilibrium_constant=ConstantNote("logP", MESCALINE_LOGP),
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
        subtitle="equilibria, phase states, and a reversible chemical cycle",
        states=states,
        transitions=transitions,
    )


def mescaline_citrate_video_plan() -> StateVideoPlan:
    """Compile the canonical acidic-to-oil traversal from this state model."""

    return compile_state_video(
        mescaline_citrate_state_diagram(),
        transition_ids=MESCALINE_CITRATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
        branch_policy="announce",
    )


__all__ = [
    "HYDRONIUM",
    "MESCALINE_CITRATE_TRANSITION_PATH",
    "mescaline_citrate_state_diagram",
    "mescaline_citrate_video_plan",
]
