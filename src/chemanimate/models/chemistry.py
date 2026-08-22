"""Manim-free chemistry: structure records, reagents, and SMARTS derivation.

Atom/Bond helpers feed :class:`~chemanimate.models.molecule.Molecule`.
:class:`Reagent` is a multiset of RDKit components, so ions, salts and
fractional hydrates (``1.5 H2O``) all describe one bench-level species.
Reaction networks in ``chemanimate.models.state`` consume those chemistry models.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
BALANCE_TOL = 1e-6


@dataclass(frozen=True)
class Atom:
    index: int
    symbol: str
    position: np.ndarray  # shape (3,)
    formal_charge: int = 0


@dataclass(frozen=True)
class Bond:
    begin: int
    end: int
    order: float  # 1, 1.5 (aromatic), 2, 3, …


def mol_from_smiles(smiles: str, *, add_hs: bool = False) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
    if add_hs:
        mol = Chem.AddHs(mol)
    return mol


def ensure_2d_coords(mol: Chem.Mol) -> Chem.Mol:
    """Return a copy with 2D coordinates present."""
    mol = Chem.Mol(mol)
    if mol.GetNumConformers() == 0:
        AllChem.Compute2DCoords(mol)
    return mol


def ensure_3d_coords(mol: Chem.Mol, *, seed: int = 0xC0FFEE) -> Chem.Mol:
    """Embed a 3D conformer (adds H implicitly via RDKit embed)."""
    mol = Chem.Mol(mol)
    mol_h = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    status = AllChem.EmbedMolecule(mol_h, params)
    if status != 0:
        raise RuntimeError("RDKit failed to embed a 3D conformer")
    AllChem.MMFFOptimizeMolecule(mol_h, maxIters=200)
    return mol_h


def extract_atoms(mol: Chem.Mol, conf_id: int = -1) -> list[Atom]:
    conf = mol.GetConformer(conf_id)
    atoms: list[Atom] = []
    for atom in mol.GetAtoms():
        pos = conf.GetAtomPosition(atom.GetIdx())
        atoms.append(
            Atom(
                index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                position=np.array([pos.x, pos.y, pos.z], dtype=float),
                formal_charge=int(atom.GetFormalCharge()),
            )
        )
    return atoms


def extract_bonds(mol: Chem.Mol) -> list[Bond]:
    bonds: list[Bond] = []
    for bond in mol.GetBonds():
        bonds.append(
            Bond(
                begin=bond.GetBeginAtomIdx(),
                end=bond.GetEndAtomIdx(),
                order=float(bond.GetBondTypeAsDouble()),
            )
        )
    return bonds


def center_and_scale(
    positions: np.ndarray,
    *,
    target_span: float = 5.0,
) -> np.ndarray:
    """Center at origin and scale so the largest XY span ≈ target_span."""
    if positions.size == 0:
        return positions
    centered = positions - positions.mean(axis=0)
    xy = centered[:, :2]
    span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
    if span < 1e-9:
        return centered
    return centered * (target_span / span)


@dataclass(frozen=True)
class MolFacts:
    """Cached RDKit facts for one component SMILES."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    atoms: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def mol_facts(smiles: str) -> MolFacts:
    mol = mol_from_smiles(smiles)
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
        hydrogens = atom.GetTotalNumHs()
        if hydrogens:
            counts["H"] = counts.get("H", 0) + hydrogens
    return MolFacts(
        canonical=Chem.MolToSmiles(mol),
        formula=rdMolDescriptors.CalcMolFormula(mol),
        charge=int(Chem.GetFormalCharge(mol)),
        average_mass=float(Descriptors.MolWt(mol)),
        atoms=tuple(sorted(counts.items())),
    )


def hill_formula(counts: dict[str, float], charge: float = 0.0) -> str:
    """Hill-order formula with an RDKit-style charge suffix (``C6H5O7-3``).

    Carbon then hydrogen lead when carbon is present, otherwise everything is
    alphabetical. Fractional counts (hydrates) are kept as decimals.
    """

    def render(symbol: str) -> str:
        n = counts[symbol]
        if abs(n - 1.0) < BALANCE_TOL:
            return symbol
        return f"{symbol}{int(n) if float(n).is_integer() else f'{n:g}'}"

    if "C" in counts:
        order = [s for s in ("C", "H") if s in counts]
        order += sorted(s for s in counts if s not in ("C", "H"))
    else:
        order = sorted(counts)
    body = "".join(render(s) for s in order if counts[s])
    if abs(charge) < BALANCE_TOL:
        return body
    sign = "+" if charge > 0 else "-"
    magnitude = abs(charge)
    tail = sign if abs(magnitude - 1.0) < BALANCE_TOL else f"{sign}{magnitude:g}"
    return body + tail


@dataclass(frozen=True)
class Component:
    """One RDKit-parseable piece of a reagent, with a fractional count."""

    smiles: str
    count: float = 1.0

    @property
    def facts(self) -> MolFacts:
        return mol_facts(self.smiles)


@dataclass(frozen=True)
class Reagent:
    """A bench-level species: ion, molecule, salt, or hydrate."""

    key: str
    components: tuple[Component, ...]
    tex: str
    phase: str = "aq"
    structure_smiles: str | None = None

    @property
    def atom_counts(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for component in self.components:
            for symbol, n in component.facts.atoms:
                totals[symbol] = totals.get(symbol, 0.0) + n * component.count
        return totals

    @property
    def charge(self) -> float:
        return sum(c.facts.charge * c.count for c in self.components)

    @property
    def average_mass(self) -> float:
        return sum(c.facts.average_mass * c.count for c in self.components)

    @property
    def formula(self) -> str:
        """Empirical formula over all components (fractional hydrates included)."""
        return hill_formula(self.atom_counts, self.charge)

    @property
    def component_formulas(self) -> tuple[str, ...]:
        return tuple(c.facts.formula for c in self.components)

    @property
    def canonical_smiles(self) -> str:
        """Dot-joined canonical SMILES. Fractional components appear once."""
        parts: list[str] = []
        for component in self.components:
            count = component.count
            reps = int(count) if float(count).is_integer() else 1
            parts.extend([component.facts.canonical] * max(reps, 1))
        return ".".join(parts)


def reagent(
    key: str,
    smiles: str,
    *,
    tex: str,
    phase: str = "aq",
    hydrate: float = 0.0,
    structure: str | None = None,
) -> Reagent:
    """Build a :class:`Reagent` from dot-separated SMILES plus optional hydrate."""
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    components = [Component(part) for part in smiles.split(".") if part]
    if not components:
        raise ValueError(f"Reagent {key!r} needs at least one SMILES component")
    for component in components:
        component.facts
    if hydrate:
        components.append(Component("O", float(hydrate)))
    return Reagent(
        key=key,
        components=tuple(components),
        tex=tex,
        phase=phase,
        structure_smiles=structure or components[0].smiles,
    )


@dataclass(frozen=True)
class Term:
    """A reagent with stoichiometry, optional phase override and state marker."""

    reagent: Reagent
    count: float = 1.0
    phase: str | None = None
    marker: str | None = None


@lru_cache(maxsize=None)
def _apply_smarts(smarts: str, smiles: str) -> tuple[str, ...]:
    """Run a one-reactant reaction SMARTS; return unique canonical products."""
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    mol = mol_from_smiles(smiles)
    products: set[str] = set()
    for group in rxn.RunReactants((mol,)):
        for product in group:
            try:
                Chem.SanitizeMol(product)
            except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
                continue
            products.add(Chem.MolToSmiles(product))
    return tuple(sorted(products))


def _substrate_smiles(reagent: Reagent) -> str:
    return reagent.structure_smiles or reagent.components[0].smiles


def _term_totals(terms: tuple[Term, ...]) -> tuple[dict[str, float], float]:
    """Aggregate atom counts and charge for stoichiometric terms."""
    atoms: dict[str, float] = {}
    charge = 0.0
    for term in terms:
        for symbol, count in term.reagent.atom_counts.items():
            atoms[symbol] = atoms.get(symbol, 0.0) + count * term.count
        charge += term.reagent.charge * term.count
    return atoms, charge


def derive(
    source: Reagent,
    smarts: str,
    *,
    key: str,
    tex: str,
    phase: str | None = None,
) -> Reagent:
    """Build a product reagent by running ``smarts`` on ``source``."""
    products = _apply_smarts(smarts, _substrate_smiles(source))
    if not products:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {source.key!r}")
    if len(products) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {source.key!r} is ambiguous: {products}"
        )
    return reagent(
        key=key,
        smiles=products[0],
        tex=tex,
        phase=phase or source.phase,
    )


__all__ = [
    "Atom",
    "Bond",
    "Reagent",
    "Term",
    "center_and_scale",
    "derive",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "mol_from_smiles",
    "reagent",
]
