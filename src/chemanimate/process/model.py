"""RDKit-backed chemistry types — reagents, terms, and balanced steps.

Manim is never imported here, so the chemistry is unit-testable headlessly.

A :class:`Reagent` is a multiset of RDKit components, so ions, salts and
fractional hydrates (``1.5 H2O``) all describe one bench-level species. A
:class:`Step` couples reactant/product terms with an optional single-substrate
reaction SMARTS. :class:`ChemicalStateDiagram` (in ``state.py``) is the graph
these types feed; there is no separate process DAG.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from rdkit import Chem
from rdkit.Chem import Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
BALANCE_TOL = 1e-6


@dataclass(frozen=True)
class MolFacts:
    """Cached RDKit facts for one component SMILES."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    exact_mass: float
    atoms: tuple[tuple[str, int], ...]

    @property
    def atom_counts(self) -> dict[str, int]:
        return dict(self.atoms)


@lru_cache(maxsize=None)
def mol_facts(smiles: str) -> MolFacts:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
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
        exact_mass=float(Descriptors.ExactMolWt(mol)),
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
    """One RDKit-parseable piece of a reagent, with a (possibly fractional) count."""

    smiles: str
    count: float = 1.0

    @property
    def facts(self) -> MolFacts:
        return mol_facts(self.smiles)


@dataclass(frozen=True)
class Reagent:
    """A named bench-level species: ion, molecule, salt or hydrate.

    ``tex`` is the mhchem-subset formula source used for display; the RDKit
    components carry the real composition used for balance checks.
    """

    key: str
    name: str
    components: tuple[Component, ...]
    tex: str
    phase: str = "aq"
    pka: float | None = None
    structure_smiles: str | None = None
    notes: str = ""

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
    def exact_mass(self) -> float:
        return sum(c.facts.exact_mass * c.count for c in self.components)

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

    @property
    def mols(self) -> tuple[Chem.Mol, ...]:
        return tuple(Chem.MolFromSmiles(c.smiles) for c in self.components)


def reagent(
    key: str,
    name: str,
    smiles: str,
    *,
    tex: str,
    phase: str = "aq",
    pka: float | None = None,
    hydrate: float = 0.0,
    structure: str | None = None,
    notes: str = "",
) -> Reagent:
    """Build a :class:`Reagent` from dot-separated SMILES plus optional hydrate."""
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    components = [Component(part) for part in smiles.split(".") if part]
    if not components:
        raise ValueError(f"Reagent {key!r} needs at least one SMILES component")
    for component in components:
        component.facts  # parse eagerly so a bad SMILES fails at construction
    if hydrate:
        components.append(Component("O", float(hydrate)))
    return Reagent(
        key=key,
        name=name,
        components=tuple(components),
        tex=tex,
        phase=phase,
        pka=pka,
        structure_smiles=structure or components[0].smiles,
        notes=notes,
    )


@dataclass(frozen=True)
class Term:
    """A reagent with stoichiometry, optional phase override and state marker."""

    reagent: Reagent
    count: float = 1.0
    phase: str | None = None
    marker: str | None = None  # "v" precipitate, "^" gas

    @property
    def key(self) -> str:
        return self.reagent.key


@dataclass(frozen=True)
class BufferNote:
    """Henderson–Hasselbalch annotation for a buffer stage."""

    acid: str
    base: str
    pka: float
    label: str = "a"


@dataclass(frozen=True)
class ConstantNote:
    """An equilibrium constant annotation, optionally with its mass-action form."""

    symbol: str
    value: float
    terms: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class Transform:
    """Single-substrate reaction SMARTS asserting how a step's product arises."""

    smarts: str
    substrate: str
    product: str


@lru_cache(maxsize=None)
def apply_smarts(smarts: str, smiles: str) -> tuple[str, ...]:
    """Run a one-reactant reaction SMARTS; return unique canonical products."""
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
    products: set[str] = set()
    for group in rxn.RunReactants((mol,)):
        for product in group:
            try:
                Chem.SanitizeMol(product)
            except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
                continue
            products.add(Chem.MolToSmiles(product))
    return tuple(sorted(products))


def derive(
    source: Reagent,
    smarts: str,
    *,
    key: str,
    name: str,
    tex: str,
    phase: str | None = None,
    pka: float | None = None,
    notes: str = "",
) -> Reagent:
    """Build the product reagent by *running* ``smarts`` on ``source``.

    Raises when the transform does not apply or is ambiguous, so a broken
    SMARTS fails loudly at construction instead of silently hardcoding.
    """
    substrate = source.structure_smiles or source.components[0].smiles
    products = apply_smarts(smarts, substrate)
    if not products:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {source.key!r}")
    if len(products) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {source.key!r} is ambiguous: {products}"
        )
    return reagent(
        key=key,
        name=name,
        smiles=products[0],
        tex=tex,
        phase=phase or source.phase,
        pka=pka,
        notes=notes,
    )


@dataclass(frozen=True)
class Step:
    """One node of the process: a (near-)balanced transformation plus metadata."""

    key: str
    title: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    arrow: str = "->"
    over: str | None = None
    kind: str = "reaction"
    ph: float | tuple[float, float] | None = None
    pka: float | None = None
    temperature_c: float | None = None
    note: BufferNote | ConstantNote | None = None
    transform: Transform | None = None
    after: tuple[str, ...] = ()
    caption: str = ""

    @property
    def reactant_keys(self) -> tuple[str, ...]:
        return tuple(t.key for t in self.reactants)

    @property
    def product_keys(self) -> tuple[str, ...]:
        return tuple(t.key for t in self.products)

    @property
    def phases(self) -> tuple[str, ...]:
        seen: list[str] = []
        for term in self.reactants + self.products:
            phase = term.phase or term.reagent.phase
            if phase not in seen:
                seen.append(phase)
        return tuple(seen)

    def atom_balance(self) -> dict[str, float]:
        """Product minus reactant atom counts (all zero when balanced)."""
        delta: dict[str, float] = {}
        for sign, terms in ((-1.0, self.reactants), (1.0, self.products)):
            for term in terms:
                for symbol, n in term.reagent.atom_counts.items():
                    delta[symbol] = delta.get(symbol, 0.0) + sign * n * term.count
        return {s: n for s, n in delta.items() if abs(n) > BALANCE_TOL}

    def charge_balance(self) -> float:
        """Product minus reactant net charge (zero when balanced)."""
        total = sum(t.reagent.charge * t.count for t in self.products)
        total -= sum(t.reagent.charge * t.count for t in self.reactants)
        return 0.0 if abs(total) < BALANCE_TOL else total

    def derived_products(self) -> tuple[str, ...]:
        """Canonical products from running the step's SMARTS (empty if none)."""
        if self.transform is None:
            return ()
        substrate = self.reagent(self.transform.substrate)
        smiles = substrate.structure_smiles or substrate.components[0].smiles
        return apply_smarts(self.transform.smarts, smiles)

    def reagent(self, key: str) -> Reagent:
        for term in self.reactants + self.products:
            if term.key == key:
                return term.reagent
        raise KeyError(f"Step {self.key!r} has no reagent {key!r}")

    def warnings(self) -> list[str]:
        issues: list[str] = []
        delta = self.atom_balance()
        if delta:
            detail = ", ".join(f"{s}{n:+g}" for s, n in sorted(delta.items()))
            issues.append(f"{self.key}: atom imbalance ({detail})")
        charge = self.charge_balance()
        if charge:
            issues.append(f"{self.key}: charge imbalance ({charge:+g})")
        if self.transform is not None:
            expected = self.reagent(self.transform.product)
            target = expected.structure_smiles or expected.components[0].smiles
            canonical = mol_facts(target).canonical
            derived = self.derived_products()
            if not derived:
                issues.append(f"{self.key}: SMARTS did not apply to declared substrate")
            elif canonical not in derived:
                issues.append(
                    f"{self.key}: declared product {expected.key!r} not among "
                    f"SMARTS products {derived}"
                )
        return issues
