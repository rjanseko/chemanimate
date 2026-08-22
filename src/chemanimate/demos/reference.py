"""Reference SMILES, formulas and salt forms — plain data, no Manim import.

Default mescaline citrate form follows CIELO / Nexus analyses of the common
extraction product:

    (MesH)H₂Cit · 1.5 H₂O
    monomescaline citrate sesquihydrate

Composition anchors (~491 mg/g mescaline, ~447 mg/g citric acid, ~63 mg/g water)
are consistent with 1 mescalinium : 1 dihydrogen citrate : 1.5 water
(see DMT-Nexus CIELO wiki; NMR/titration notes therein).

Other citrate ratios (di-/tri-mescaline) exist in principle; this module
defaults to the characterized 1:1 sesquihydrate unless you override.
"""

from __future__ import annotations

from dataclasses import dataclass

MESCALINE_SMILES = "COc1cc(CCN)cc(OC)c1OC"
MESCALINIUM_SMILES = "COc1cc(CC[NH3+])cc(OC)c1OC"
CITRIC_ACID_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)O"
DIHYDROGEN_CITRATE_SMILES = "OC(=O)CC(O)(CC(=O)O)C(=O)[O-]"  # H₂Cit⁻
HYDROGEN_CITRATE_SMILES = "O=C([O-])CC(O)(CC(=O)O)C(=O)[O-]"  # HCit²⁻
CITRATE_SMILES = "O=C([O-])CC(O)(CC(=O)[O-])C(=O)[O-]"  # Cit³⁻
FUMARIC_ACID_SMILES = "O=C(O)/C=C/C(=O)O"  # H₂Fum (trans)
HYDROGEN_FUMARATE_SMILES = "O=C([O-])/C=C/C(=O)O"  # HFum⁻

# N,N-Dimethyltryptamine (DMT) — Vovin's / Mimosa A/B chemistry
DMT_SMILES = "CN(C)CCc1c[nH]c2ccccc12"
DMTH_SMILES = "C[NH+](C)CCc1c[nH]c2ccccc12"  # protonated tertiary amine

# Inorganics used by the lime-basing path
CALCIUM_ION_SMILES = "[Ca+2]"
HYDROXIDE_SMILES = "[OH-]"
WATER_SMILES = "O"
CALCIUM_HYDROXIDE_SMILES = "[Ca+2].[OH-].[OH-]"

MESCALINE_IUPAC = "3,4,5-trimethoxyphenethylamine"
MESCALINE_FORMULA_TEX = r"C_{11}H_{17}NO_3"
MESCALINE_CITRATE_FORMULA = "(MesH)H₂Cit·1.5H₂O"
MESCALINE_CITRATE_RATIO = (1, 1, 1.5)  # MesH⁺ : H₂Cit⁻ : H₂O
MESCALINE_FUMARATE_FORMULA = "(MesH)HFum"

# Aqueous pKa values (25 °C)
MESCALINIUM_PKA = 9.5
CITRIC_PKA = (3.13, 4.76, 6.40)

# Solubility products (25 °C, order-of-magnitude literature values)
LIME_KSP = 5.5e-6  # Ca(OH)₂
CALCIUM_CITRATE_KSP = 1.2e-13  # Ca₃(Cit)₂·4H₂O
MESCALINE_LOGP = 0.8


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
