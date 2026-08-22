"""RDKit-backed chemistry models, state diagrams, and plan compilation."""

from chemanimate.process.chemtex import (
    ChemTex,
    chem_tex_template,
    mhchem_available,
    plain_formula,
)
from chemanimate.process.model import (
    BufferNote,
    Component,
    ConstantNote,
    Reagent,
    Step,
    Term,
    Transform,
    apply_smarts,
    derive,
    reagent,
)
from chemanimate.process.state import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
)
from chemanimate.process.plan import (
    StatePlan,
    StateSegment,
    compile_state_plan,
)
from chemanimate.process.state_molecules import (
    ContinuityPair,
    MolecularSpec,
    MoleculeActorSpec,
    StateMoleculeSpec,
    TransitionMoleculeSpec,
    compile_molecular_spec,
    segment_for_spec,
    select_principal_species,
)

__all__ = [
    "BufferNote",
    "ChemTex",
    "ChemicalState",
    "ChemicalStateDiagram",
    "Component",
    "ConstantNote",
    "ContinuityPair",
    "MolecularSpec",
    "MoleculeActorSpec",
    "Reagent",
    "StatePlan",
    "StateSegment",
    "StateMoleculeSpec",
    "StateTransition",
    "Step",
    "Term",
    "Transform",
    "TransitionMoleculeSpec",
    "apply_smarts",
    "chem_tex_template",
    "compile_molecular_spec",
    "compile_state_plan",
    "derive",
    "mhchem_available",
    "plain_formula",
    "reagent",
    "segment_for_spec",
    "select_principal_species",
]
