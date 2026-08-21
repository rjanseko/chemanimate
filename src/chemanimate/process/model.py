"""RDKit-backed process modelling — reagents, steps, and the process DAG.

Manim is never imported here, so the chemistry is unit-testable headlessly.

A :class:`Reagent` is a multiset of RDKit components, so ions, salts and
fractional hydrates (``1.5 H2O``) all describe one bench-level species. A
:class:`Step` couples reactant/product terms with an optional single-substrate
reaction SMARTS, and a :class:`Process` wires steps into a DAG by species flow
plus explicit ordering edges.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property, lru_cache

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


@dataclass(frozen=True)
class Edge:
    """A directed link between steps, labelled with the species it carries."""

    src: str
    dst: str
    species: tuple[str, ...] = ()

    @property
    def kind(self) -> str:
        return "species" if self.species else "order"


@dataclass
class Process:
    """Ordered steps plus the DAG they induce.

    Edges come from species flow (a step's product consumed by a later step)
    plus explicit ``Step.after`` ordering. ``spectators`` names ubiquitous
    species (water by default) that never create an edge.
    """

    title: str
    steps: tuple[Step, ...]
    spectators: tuple[str, ...] = ("water",)
    allow_cycles: bool = False
    subtitle: str = ""

    def __post_init__(self) -> None:
        seen: set[str] = set()
        for step in self.steps:
            if step.key in seen:
                raise ValueError(f"Duplicate step key {step.key!r}")
            seen.add(step.key)

    def __len__(self) -> int:
        return len(self.steps)

    def __iter__(self):
        return iter(self.steps)

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(s.key for s in self.steps)

    def step(self, key: str) -> Step:
        for step in self.steps:
            if step.key == key:
                return step
        raise KeyError(f"No step {key!r} in {self.title!r}")

    @cached_property
    def reagents(self) -> dict[str, Reagent]:
        found: dict[str, Reagent] = {}
        for step in self.steps:
            for term in step.reactants + step.products:
                found.setdefault(term.key, term.reagent)
        return found

    @cached_property
    def edges(self) -> tuple[Edge, ...]:
        producers: dict[str, list[str]] = {}
        for step in self.steps:
            for term in step.products:
                producers.setdefault(term.key, []).append(step.key)

        carried: dict[tuple[str, str], list[str]] = {}
        for step in self.steps:
            for term in step.reactants:
                if term.key in self.spectators:
                    continue
                for src in producers.get(term.key, ()):
                    if src == step.key:
                        continue
                    species = carried.setdefault((src, step.key), [])
                    if term.key not in species:
                        species.append(term.key)
        for step in self.steps:
            for src in step.after:
                carried.setdefault((src, step.key), [])

        return tuple(
            Edge(src, dst, tuple(species))
            for (src, dst), species in carried.items()
        )

    @cached_property
    def predecessors(self) -> dict[str, tuple[str, ...]]:
        found: dict[str, list[str]] = {k: [] for k in self.keys}
        for edge in self.edges:
            if edge.dst in found and edge.src not in found[edge.dst]:
                found[edge.dst].append(edge.src)
        return {k: tuple(v) for k, v in found.items()}

    @cached_property
    def successors(self) -> dict[str, tuple[str, ...]]:
        found: dict[str, list[str]] = {k: [] for k in self.keys}
        for edge in self.edges:
            if edge.src in found and edge.dst not in found[edge.src]:
                found[edge.src].append(edge.dst)
        return {k: tuple(v) for k, v in found.items()}

    @cached_property
    def topological_order(self) -> tuple[str, ...]:
        """Kahn ordering, stable in declaration order. Raises on cycles."""
        remaining = {k: list(self.predecessors[k]) for k in self.keys}
        order: list[str] = []
        while remaining:
            ready = [k for k in self.keys if k in remaining and not remaining[k]]
            if not ready:
                if self.allow_cycles:
                    order.extend(k for k in self.keys if k in remaining)
                    break
                raise ValueError(
                    f"Cyclic process {self.title!r}: {sorted(remaining)}"
                )
            for key in ready:
                order.append(key)
                del remaining[key]
            for deps in remaining.values():
                deps[:] = [d for d in deps if d not in order]
        return tuple(order)

    @cached_property
    def depths(self) -> dict[str, int]:
        """Longest-path depth per step (layer index)."""
        depth: dict[str, int] = {}
        for key in self.topological_order:
            parents = [depth[p] for p in self.predecessors[key] if p in depth]
            depth[key] = 1 + max(parents) if parents else 0
        return depth

    def to_layers(self) -> tuple[tuple[str, ...], ...]:
        """Steps grouped by depth, ordered by declaration within each layer."""
        depths = self.depths
        span = max(depths.values(), default=-1) + 1
        buckets: list[list[str]] = [[] for _ in range(span)]
        for key in self.keys:
            buckets[depths[key]].append(key)
        return tuple(tuple(bucket) for bucket in buckets)

    def leaves(self) -> tuple[str, ...]:
        return tuple(k for k in self.keys if not self.successors[k])

    def roots(self) -> tuple[str, ...]:
        return tuple(k for k in self.keys if not self.predecessors[k])

    def path_to(self, key: str) -> tuple[str, ...]:
        """Longest ancestor chain ending at ``key`` (a trace through the tree)."""
        depths = self.depths
        chain = [key]
        current = key
        while self.predecessors[current]:
            current = max(self.predecessors[current], key=lambda k: depths[k])
            chain.append(current)
        return tuple(reversed(chain))

    def validate(self) -> list[str]:
        """Collect balance / SMARTS / wiring problems as warnings."""
        issues: list[str] = []
        known = set(self.keys)
        for step in self.steps:
            for dependency in step.after:
                if dependency not in known:
                    issues.append(f"{step.key}: unknown after={dependency!r}")
            issues.extend(step.warnings())
        for edge in self.edges:
            if edge.src not in known or edge.dst not in known:
                issues.append(f"edge {edge.src}→{edge.dst}: unknown endpoint")
        try:
            self.topological_order
        except ValueError as exc:
            issues.append(str(exc))
        return issues
