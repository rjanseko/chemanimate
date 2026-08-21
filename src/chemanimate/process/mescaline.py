"""Mescaline citrate → freebase by lime basing, as a process DAG.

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

from chemanimate.process.model import (
    BufferNote,
    ConstantNote,
    Process,
    Step,
    Term,
    Transform,
    derive,
    reagent,
)
from chemanimate.reference import (
    CALCIUM_CITRATE_KSP,
    CALCIUM_HYDROXIDE_SMILES,
    CALCIUM_ION_SMILES,
    CITRIC_PKA,
    DIHYDROGEN_CITRATE_SMILES,
    HYDROXIDE_SMILES,
    LIME_KSP,
    MESCALINE_LOGP,
    MESCALINIUM_PKA,
    MESCALINIUM_SMILES,
    WATER_SMILES,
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
    notes="picking / pickling lime; sparingly soluble base reservoir",
)

MESCALINIUM = reagent(
    "mescalinium",
    "mescalinium cation",
    MESCALINIUM_SMILES,
    tex="MesH+",
    pka=MESCALINIUM_PKA,
)

DIHYDROGEN_CITRATE = reagent(
    "dihydrogen_citrate",
    "dihydrogen citrate",
    DIHYDROGEN_CITRATE_SMILES,
    tex="H2Cit-",
    pka=PKA2,
)

CITRATE_SALT = reagent(
    "citrate_salt",
    "mescaline citrate sesquihydrate",
    f"{MESCALINIUM_SMILES}.{DIHYDROGEN_CITRATE_SMILES}",
    tex="(MesH)H2Cit * 1.5 H2O",
    phase="s",
    hydrate=1.5,
    structure=MESCALINIUM_SMILES,
    notes="CIELO citrate product, 1 MesH+ : 1 H2Cit- : 1.5 H2O",
)

HYDROGEN_CITRATE = derive(
    DIHYDROGEN_CITRATE,
    CARBOXYL_DEPROTONATION,
    key="hydrogen_citrate",
    name="hydrogen citrate",
    tex="HCit^2-",
    pka=PKA3,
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
    notes="poorly water-soluble; separates once deprotonated",
)

CALCIUM_CITRATE = reagent(
    "calcium_citrate",
    "calcium citrate tetrahydrate",
    ".".join([CALCIUM_ION_SMILES] * 3 + [CITRATE.canonical_smiles] * 2),
    tex="Ca3(Cit)2 * 4 H2O",
    phase="s",
    hydrate=4.0,
    structure=CITRATE.canonical_smiles,
    notes="removes citrate from solution instead of merely neutralising it",
)


def mescaline_citrate_basing() -> Process:
    """The dissolution → lime → buffer → precipitation → freebase DAG."""
    steps = (
        Step(
            key="salt_dissolution",
            title="Citrate salt dissolves",
            reactants=(Term(CITRATE_SALT),),
            products=(
                Term(MESCALINIUM),
                Term(DIHYDROGEN_CITRATE),
                Term(WATER, 1.5),
            ),
            over="H2O",
            kind="dissolution",
            ph=3.9,
            caption=(
                "Lattice breaks up; amphiprotic H2Cit- sets the starting pH near "
                "half-way between pKa1 and pKa2."
            ),
        ),
        Step(
            key="lime_dissolution",
            title="Lime feeds hydroxide",
            reactants=(Term(LIME),),
            products=(Term(CALCIUM), Term(HYDROXIDE, 2.0)),
            arrow="<=>",
            kind="equilibrium",
            ph=12.4,
            temperature_c=25.0,
            note=ConstantNote("Ksp", LIME_KSP, (("Ca^2+", 1), ("OH-", 2))),
            caption=(
                "Sparingly soluble, so undissolved solid keeps replacing the "
                "hydroxide the citrate consumes."
            ),
        ),
        Step(
            key="citrate_pka2",
            title="Buffer stage — second citrate proton",
            reactants=(Term(DIHYDROGEN_CITRATE), Term(HYDROXIDE)),
            products=(Term(HYDROGEN_CITRATE), Term(WATER)),
            kind="acid_base",
            ph=PKA2,
            pka=PKA2,
            note=BufferNote("H2Cit-", "HCit^2-", PKA2, label="a2"),
            transform=Transform(
                CARBOXYL_DEPROTONATION, "dihydrogen_citrate", "hydrogen_citrate"
            ),
            caption="Hydroxide is spent on citrate, not on the alkaloid.",
        ),
        Step(
            key="citrate_pka3",
            title="Buffer stage — third citrate proton",
            reactants=(Term(HYDROGEN_CITRATE), Term(HYDROXIDE)),
            products=(Term(CITRATE), Term(WATER)),
            kind="acid_base",
            ph=PKA3,
            pka=PKA3,
            note=BufferNote("HCit^2-", "Cit^3-", PKA3, label="a3"),
            transform=Transform(
                CARBOXYL_DEPROTONATION, "hydrogen_citrate", "citrate"
            ),
            caption="Last citrate plateau; the pH still cannot reach the amine.",
        ),
        Step(
            key="calcium_citrate",
            title="Calcium citrate drops out",
            reactants=(Term(CALCIUM, 3.0), Term(CITRATE, 2.0), Term(WATER, 4.0)),
            products=(Term(CALCIUM_CITRATE, marker="v"),),
            kind="precipitation",
            ph=(PKA3, 9.0),
            note=ConstantNote(
                "Ksp", CALCIUM_CITRATE_KSP, (("Ca^2+", 3), ("Cit^3-", 2))
            ),
            caption=(
                "Buffer capacity is removed from solution, not just titrated — "
                "this is what lets the pH run past the amine."
            ),
        ),
        Step(
            key="freebase",
            title="Mescalinium is deprotonated",
            reactants=(Term(MESCALINIUM), Term(HYDROXIDE)),
            products=(Term(MESCALINE), Term(WATER)),
            kind="acid_base",
            ph=(MESCALINIUM_PKA, 12.4),
            pka=MESCALINIUM_PKA,
            note=BufferNote("MesH+", "Mes", MESCALINIUM_PKA),
            transform=Transform(
                AMMONIUM_DEPROTONATION, "mescalinium", "mescaline"
            ),
            after=("citrate_pka3",),
            caption="With the citrate buffer gone the pH clears pKa 9.5.",
        ),
        Step(
            key="oil_out",
            title="Freebase separates",
            reactants=(Term(MESCALINE),),
            products=(Term(MESCALINE_OIL, marker="v"),),
            arrow="<=>",
            kind="partition",
            ph=(11.0, 12.4),
            note=ConstantNote("logP", MESCALINE_LOGP),
            caption="Neutral amine loses its water solubility and oils out.",
        ),
    )
    return Process(
        title="Mescaline citrate → freebase",
        subtitle="lime basing, citrate buffer stages",
        steps=steps,
    )
