"""Chemistry records, reaction steps, SMARTS transforms, and mhchem notation.

Atom/Bond helpers feed the drawable :class:`~chemanimate.drawing.molecule.Molecule`.
A :class:`Term` is one formula unit in a mixture or equation. A :class:`Step`
is what happens: mapped atoms, bond and atom changes, optional electron flow.
mhchem string helpers are headless.
"""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, replace
from functools import lru_cache

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
ROLES = (
    "substrate",
    "reagent",
    "catalyst",
    "solvent",
    "leaving_group",
    "spectator",
)
STEP_KINDS = ("elementary", "net", "phase", "association", "dissolution")
BOND_ACTIONS = ("form", "break", "change")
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


def _inorganic_fragment(mol: Chem.Mol) -> bool:
    return all(atom.GetSymbol() != "C" for atom in mol.GetAtoms())


def _with_explicit_hs(mol: Chem.Mol, add_hs: bool | None) -> Chem.Mol:
    if add_hs is False:
        return mol
    if add_hs is True or _inorganic_fragment(mol):
        return Chem.AddHs(mol)
    return mol


def _fragment_span(mol: Chem.Mol) -> float:
    conf = mol.GetConformer()
    xs = [conf.GetAtomPosition(i).x for i in range(mol.GetNumAtoms())]
    ys = [conf.GetAtomPosition(i).y for i in range(mol.GetNumAtoms())]
    if not xs:
        return 0.0
    return max(max(xs) - min(xs), max(ys) - min(ys))


def _scale_fragment(mol: Chem.Mol, factor: float) -> None:
    if abs(factor - 1.0) < 1e-9:
        return
    conf = mol.GetConformer()
    count = mol.GetNumAtoms()
    cx = sum(conf.GetAtomPosition(i).x for i in range(count)) / count
    cy = sum(conf.GetAtomPosition(i).y for i in range(count)) / count
    for index in range(count):
        pos = conf.GetAtomPosition(index)
        conf.SetAtomPosition(
            index,
            (cx + (pos.x - cx) * factor, cy + (pos.y - cy) * factor, pos.z),
        )


def _place_fragments(mols: list[Chem.Mol], *, gap: float = 2.8) -> Chem.Mol:
    """Give each fragment its own 2D layout and sit them in a row.

    Combined salts otherwise share one RDKit canvas and pile on top of each
    other (mescalinium + citrate + water as one overlapping scribble).
    Each connected piece is scaled to the largest fragment so hydrate water
    stays readable next to an organic.
    """
    laid = [ensure_2d_coords(mol) for mol in mols]
    spans = [_fragment_span(piece) for piece in laid]
    target = max(spans) if spans else 0.0
    for piece, span in zip(laid, spans):
        if span > 1e-6 and target > 1e-6:
            _scale_fragment(piece, target / span)
    cursor = 0.0
    for piece in laid:
        conf = piece.GetConformer()
        xs = [conf.GetAtomPosition(i).x for i in range(piece.GetNumAtoms())]
        ys = [conf.GetAtomPosition(i).y for i in range(piece.GetNumAtoms())]
        min_x = min(xs)
        max_x = max(xs)
        mid_y = 0.5 * (min(ys) + max(ys))
        for index in range(piece.GetNumAtoms()):
            pos = conf.GetAtomPosition(index)
            conf.SetAtomPosition(
                index, (pos.x - min_x + cursor, pos.y - mid_y, pos.z)
            )
        cursor += (max_x - min_x) + gap
    combined = laid[0]
    for extra in laid[1:]:
        combined = Chem.CombineMols(combined, extra)
    return combined


def mol_from_term(term: Term, *, add_hs: bool | None = None) -> Chem.Mol:
    """RDKit mol for drawing every formula unit in ``term``.

    Inorganic fragments get explicit hydrogens so water and hydroxide render
    as H–O–H / H–O⁻ rather than a lone oxygen letter. Organic skeletons stay
    skeletal. Mapping/SMARTS still use :attr:`Term.structure_smiles`.
    """
    pieces: list[Chem.Mol] = []
    for smiles, count in term._parts():
        fragment = _with_explicit_hs(mol_from_smiles(smiles), add_hs)
        copies = max(1, int(count))
        pieces.extend(Chem.Mol(fragment) for _ in range(copies))
    if len(pieces) == 1:
        return pieces[0]
    return _place_fragments(pieces)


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
    min_source_span: float = 0.0,
    scale_span: float | None = None,
) -> np.ndarray:
    """Center at origin and scale so the largest XY span ≈ target_span.

    ``min_source_span`` is a floor on the pre-scale width so a two-atom ion
    does not get stretched to the same on-screen span as a full organic.
    ``scale_span`` overrides the bounding-box width (use the largest fragment
    of a salt so the pieces keep organic size instead of shrinking as a block).
    """
    if positions.size == 0:
        return positions
    centered = positions - positions.mean(axis=0)
    xy = centered[:, :2]
    span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
    if span < 1e-9 and not scale_span:
        return centered
    source = span if scale_span is None else scale_span
    return centered * (target_span / max(source, min_source_span, 1e-9))


@dataclass(frozen=True)
class StructureFacts:
    """Cached RDKit facts for one SMILES graph."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    atoms: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def structure_facts(smiles: str) -> StructureFacts:
    mol = mol_from_smiles(smiles)
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
        hydrogens = atom.GetTotalNumHs()
        if hydrogens:
            counts["H"] = counts.get("H", 0) + hydrogens
    return StructureFacts(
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


def _require_phase(phase: str) -> str:
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    return phase


def _require_role(role: str | None) -> str | None:
    if role is not None and role not in ROLES:
        raise ValueError(f"Unknown role {role!r}; use one of {ROLES}")
    return role


def _unit_parts(smiles: str, hydrate: float = 0.0) -> tuple[tuple[str, float], ...]:
    parts = [(piece, 1.0) for piece in smiles.split(".") if piece]
    if hydrate:
        parts.append(("O", float(hydrate)))
    return tuple(parts)


def _int_prop(atom: Chem.Atom, name: str) -> int | None:
    if not atom.HasProp(name):
        return None
    return int(atom.GetIntProp(name))


@dataclass(frozen=True)
class Term:
    """A formula unit as it appears in a mixture or equation."""

    key: str
    smiles: str
    _: KW_ONLY
    tex: str
    count: float = 1.0
    phase: str = "aq"
    role: str | None = None
    marker: str | None = None
    hydrate: float = 0.0
    graph: str | None = None

    def __post_init__(self) -> None:
        _require_phase(self.phase)
        _require_role(self.role)
        parts = _unit_parts(self.smiles, self.hydrate)
        if not parts:
            raise ValueError(f"Term {self.key!r} needs at least one SMILES part")
        for smiles, _count in parts:
            structure_facts(smiles)

    def _parts(self) -> tuple[tuple[str, float], ...]:
        return _unit_parts(self.smiles, self.hydrate)

    def _totals(self) -> tuple[dict[str, float], float, float]:
        atoms: dict[str, float] = {}
        charge = 0.0
        mass = 0.0
        for smiles, count in self._parts():
            facts = structure_facts(smiles)
            for symbol, n in facts.atoms:
                atoms[symbol] = atoms.get(symbol, 0.0) + n * count
            charge += facts.charge * count
            mass += facts.average_mass * count
        return atoms, charge, mass

    @property
    def atom_counts(self) -> dict[str, float]:
        return self._totals()[0]

    @property
    def charge(self) -> float:
        return self._totals()[1]

    @property
    def average_mass(self) -> float:
        return self._totals()[2]

    @property
    def formula(self) -> str:
        return hill_formula(self.atom_counts, self.charge)

    @property
    def part_formulas(self) -> tuple[str, ...]:
        return tuple(structure_facts(smiles).formula for smiles, _count in self._parts())

    @property
    def canonical_smiles(self) -> str:
        pieces: list[str] = []
        for smiles, count in self._parts():
            reps = int(count) if float(count).is_integer() else 1
            pieces.extend([structure_facts(smiles).canonical] * max(reps, 1))
        return ".".join(pieces)

    @property
    def structure_smiles(self) -> str:
        return self.graph or self._parts()[0][0]

    def scaled(self, count: float | None = None) -> tuple[dict[str, float], float]:
        """Atom counts and charge multiplied by a stoichiometric coefficient."""
        n = self.count if count is None else count
        atoms = {symbol: value * n for symbol, value in self.atom_counts.items()}
        return atoms, self.charge * n

    def as_role(self, role: str) -> Term:
        return replace(self, role=_require_role(role))

    def marked(self, marker: str) -> Term:
        return replace(self, marker=marker)

    def __mul__(self, count: float) -> Term:
        if not isinstance(count, (int, float)):
            return NotImplemented
        return replace(self, count=float(count))

    def __rmul__(self, count: float) -> Term:
        return self.__mul__(count)

    def as_tex(self, *, include_phase: bool = True) -> str:
        """mhchem fragment (coefficient, formula, optional phase)."""
        coefficient = "" if abs(self.count - 1.0) < BALANCE_TOL else f"{self.count:g}"
        body = " ".join(part for part in (coefficient, self.tex) if part)
        if include_phase and self.phase:
            body += f" ({self.phase})"
        if self.marker:
            body += f" {self.marker}"
        return body


def format_terms(terms: tuple[Term, ...], *, include_phase: bool = True) -> str:
    """Join terms as an mhchem sum, e.g. ``2 H2O (l) + OH-``."""
    return " + ".join(term.as_tex(include_phase=include_phase) for term in terms)


def formula_to_tex(formula: str) -> str:
    """Wrap a chemical formula or equation body for mhchem."""
    return rf"\ce{{{formula}}}"


def _term_totals(terms: tuple[Term, ...]) -> tuple[dict[str, float], float]:
    """Aggregate atom counts and charge for stoichiometric terms."""
    atoms: dict[str, float] = {}
    charge = 0.0
    for term in terms:
        part_atoms, part_charge = term.scaled()
        for symbol, n in part_atoms.items():
            atoms[symbol] = atoms.get(symbol, 0.0) + n
        charge += part_charge
    return atoms, charge


@dataclass(frozen=True)
class AtomMap:
    """One atom traced from a reactant graph into a product graph."""

    reactant_index: int
    product_index: int
    symbol: str
    map_number: int | None = None


@dataclass(frozen=True)
class AtomChange:
    """Charge or hydrogen-count change on a mapped atom."""

    atom: int
    charge_from: int
    charge_to: int
    hydrogens_from: int
    hydrogens_to: int
    map_number: int | None = None


@dataclass(frozen=True)
class BondChange:
    """A bond that forms, breaks, or changes order. Atom indices are reactant indices."""

    action: str
    begin: int
    end: int
    order_from: float
    order_to: float

    def __post_init__(self) -> None:
        if self.action not in BOND_ACTIONS:
            raise ValueError(f"Unknown bond action {self.action!r}; use one of {BOND_ACTIONS}")


@dataclass(frozen=True)
class ElectronPush:
    """Curved-arrow electron flow. A 1-tuple is an atom; a 2-tuple is a bond."""

    source: tuple[int, ...]
    target: tuple[int, ...]
    electrons: int = 2

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("ElectronPush needs a source and a target")
        if self.electrons not in (1, 2):
            raise ValueError("ElectronPush.electrons must be 1 or 2")


@dataclass(frozen=True)
class Conditions:
    """Structured reaction conditions. ``note`` is the mhchem arrow caption."""

    note: str | None = None
    solvent: str | None = None
    temperature: str | None = None
    catalyst: str | None = None
    light: bool = False


@dataclass(frozen=True)
class Step:
    """A transformation: reactants to products, with optional mapping and changes."""

    key: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    kind: str = "net"
    reversible: bool = False
    smarts: str | None = None
    mapping: tuple[AtomMap, ...] = ()
    atom_changes: tuple[AtomChange, ...] = ()
    bond_changes: tuple[BondChange, ...] = ()
    pushes: tuple[ElectronPush, ...] = ()
    conditions: Conditions | None = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("Step key cannot be empty")
        if not self.reactants or not self.products:
            raise ValueError(f"Step {self.key!r} needs reactants and products")
        if self.kind not in STEP_KINDS:
            raise ValueError(f"Unknown step kind {self.kind!r}; use one of {STEP_KINDS}")

    @property
    def product(self) -> Term:
        return self.products[0]

    @property
    def substrate(self) -> Term:
        """Primary reactant: the term marked ``substrate``, else ``reactants[0]``."""
        for term in self.reactants:
            if term.role == "substrate":
                return term
        return self.reactants[0]

    @property
    def arrow(self) -> str:
        return "<=>" if self.reversible else "->"

    @property
    def equation_arrow(self) -> str:
        note = self.conditions.note if self.conditions else None
        return f"{self.arrow}[{note}]" if note else self.arrow

    def equation_tex(self, *, include_phase: bool = False) -> str:
        reactants = format_terms(self.reactants, include_phase=include_phase)
        products = format_terms(self.products, include_phase=include_phase)
        return formula_to_tex(f"{reactants} {self.equation_arrow} {products}")

    def equation_parts(self, *, include_phase: bool = False) -> tuple[tuple[str, str], ...]:
        """Named mhchem fragments for a highlightable :class:`~chemanimate.drawing.equation.ChemicalEquation`."""
        parts: list[tuple[str, str]] = []
        for index, term in enumerate(self.reactants):
            if index:
                parts.append((f"plus_r{index}", formula_to_tex("+")))
            parts.append(
                (term.key, formula_to_tex(term.as_tex(include_phase=include_phase)))
            )
        parts.append(("arrow", formula_to_tex(self.equation_arrow)))
        for index, term in enumerate(self.products):
            if index:
                parts.append((f"plus_p{index}", formula_to_tex("+")))
            parts.append(
                (term.key, formula_to_tex(term.as_tex(include_phase=include_phase)))
            )
        return tuple(parts)

    def atom_balance(self) -> dict[str, float]:
        """Product minus reactant atom counts (all zero when balanced)."""
        reactant_atoms, _ = _term_totals(self.reactants)
        product_atoms, _ = _term_totals(self.products)
        symbols = reactant_atoms.keys() | product_atoms.keys()
        return {
            symbol: delta
            for symbol in symbols
            if abs(
                delta := product_atoms.get(symbol, 0.0)
                - reactant_atoms.get(symbol, 0.0)
            )
            > BALANCE_TOL
        }

    def charge_balance(self) -> float:
        """Product minus reactant net charge (zero when balanced)."""
        charge = _term_totals(self.products)[1] - _term_totals(self.reactants)[1]
        return 0.0 if abs(charge) < BALANCE_TOL else charge

    def warnings(self) -> list[str]:
        issues: list[str] = []
        delta = self.atom_balance()
        if delta:
            detail = ", ".join(f"{s}{n:+g}" for s, n in sorted(delta.items()))
            issues.append(f"{self.key}: atom imbalance ({detail})")
        charge = self.charge_balance()
        if charge:
            issues.append(f"{self.key}: charge imbalance ({charge:+g})")
        return issues

    def around(
        self,
        *,
        key: str | None = None,
        reagents: tuple[Term, ...] = (),
        coproducts: tuple[Term, ...] = (),
        reversible: bool | None = None,
        conditions: Conditions | None = None,
    ) -> Step:
        """Append stoichiometric spectators. Mapped partners already on the Step stay."""
        return replace(
            self,
            key=key or self.key,
            reactants=(*self.reactants, *reagents),
            products=(*self.products, *coproducts),
            reversible=self.reversible if reversible is None else reversible,
            conditions=self.conditions if conditions is None else conditions,
        )


def _reaction_from_smarts(smarts: str) -> rdChemReactions.ChemicalReaction:
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    return rxn


def _sanitize_product(mol: Chem.Mol) -> Chem.Mol | None:
    product = Chem.Mol(mol)
    try:
        Chem.SanitizeMol(product)
    except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
        return None
    return product


def _run_reaction(
    smarts: str, smiles: tuple[str, ...]
) -> dict[tuple[str, ...], tuple[tuple[Chem.Mol, ...], tuple[Chem.Mol, ...]]]:
    """Run SMARTS on reactant SMILES; map product-SMILES tuples to mols."""
    rxn = _reaction_from_smarts(smarts)
    needed = rxn.GetNumReactantTemplates()
    if len(smiles) != needed:
        raise ValueError(
            f"SMARTS {smarts!r} needs {needed} reactant(s); got {len(smiles)}"
        )
    reactants = tuple(mol_from_smiles(item) for item in smiles)
    unique: dict[tuple[str, ...], tuple[tuple[Chem.Mol, ...], tuple[Chem.Mol, ...]]] = {}
    for group in rxn.RunReactants(reactants):
        products: list[Chem.Mol] = []
        skipped = False
        for mol in group:
            product = _sanitize_product(mol)
            if product is None:
                skipped = True
                break
            products.append(product)
        if skipped:
            continue
        unique.setdefault(
            tuple(Chem.MolToSmiles(item) for item in products),
            (reactants, tuple(products)),
        )
    return unique


def _infer_changes(
    reactant: Chem.Mol, product: Chem.Mol
) -> tuple[tuple[AtomMap, ...], tuple[AtomChange, ...], tuple[BondChange, ...]]:
    mapping: list[AtomMap] = []
    product_of: dict[int, Chem.Atom] = {}
    for atom in product.GetAtoms():
        reactant_index = _int_prop(atom, "react_atom_idx")
        source = _int_prop(atom, "react_idx")
        if reactant_index is None or (source is not None and source != 0):
            continue
        product_of[reactant_index] = atom
        mapping.append(
            AtomMap(
                reactant_index=reactant_index,
                product_index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                map_number=_int_prop(atom, "old_mapno"),
            )
        )

    atom_changes: list[AtomChange] = []
    for reactant_index, product_atom in product_of.items():
        reactant_atom = reactant.GetAtomWithIdx(reactant_index)
        charge_from = int(reactant_atom.GetFormalCharge())
        charge_to = int(product_atom.GetFormalCharge())
        hydrogens_from = int(reactant_atom.GetTotalNumHs())
        hydrogens_to = int(product_atom.GetTotalNumHs())
        if charge_from == charge_to and hydrogens_from == hydrogens_to:
            continue
        atom_changes.append(
            AtomChange(
                atom=reactant_index,
                charge_from=charge_from,
                charge_to=charge_to,
                hydrogens_from=hydrogens_from,
                hydrogens_to=hydrogens_to,
                map_number=_int_prop(product_atom, "old_mapno"),
            )
        )

    before: dict[tuple[int, int], float] = {}
    for bond in reactant.GetBonds():
        pair = tuple(sorted((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())))
        before[pair] = float(bond.GetBondTypeAsDouble())
    after: dict[tuple[int, int], float] = {}
    for bond in product.GetBonds():
        begin = _int_prop(bond.GetBeginAtom(), "react_atom_idx")
        end = _int_prop(bond.GetEndAtom(), "react_atom_idx")
        if begin is None or end is None:
            continue
        after[tuple(sorted((begin, end)))] = float(bond.GetBondTypeAsDouble())

    bond_changes: list[BondChange] = []
    for pair in before.keys() | after.keys():
        order_from = before.get(pair)
        order_to = after.get(pair)
        if order_from is None:
            action, order_from, order_to = "form", 0.0, order_to or 0.0
        elif order_to is None:
            action, order_to = "break", 0.0
        elif abs(order_from - order_to) > BALANCE_TOL:
            action = "change"
        else:
            continue
        bond_changes.append(
            BondChange(
                action=action,
                begin=pair[0],
                end=pair[1],
                order_from=order_from,
                order_to=order_to,
            )
        )

    mapping.sort(key=lambda item: item.reactant_index)
    atom_changes.sort(key=lambda item: item.atom)
    bond_changes.sort(key=lambda item: (item.begin, item.end, item.action))
    return tuple(mapping), tuple(atom_changes), tuple(bond_changes)


def _tex_labels(tex: str | tuple[str, ...], count: int) -> tuple[str, ...]:
    labels = tex if isinstance(tex, tuple) else (tex,)
    if len(labels) != count:
        raise ValueError(f"SMARTS produced {count} product(s); tex has {len(labels)}")
    return labels


def _product_keys(
    *,
    key: str,
    product_key: str | None,
    product_keys: tuple[str, ...] | None,
    count: int,
) -> tuple[str, ...]:
    if product_keys is not None:
        if len(product_keys) != count:
            raise ValueError(
                f"SMARTS produced {count} product(s); product_keys has {len(product_keys)}"
            )
        return product_keys
    if count == 1:
        return (product_key or key,)
    raise ValueError("Multiple SMARTS products need product_keys=")


def transform(
    substrate: Term,
    smarts: str,
    *,
    key: str,
    product_key: str | None = None,
    product_keys: tuple[str, ...] | None = None,
    tex: str | tuple[str, ...],
    phase: str | None = None,
    reagents: tuple[Term, ...] = (),
    coproducts: tuple[Term, ...] = (),
    reversible: bool = False,
    conditions: Conditions | None = None,
    pushes: tuple[ElectronPush, ...] = (),
) -> Step:
    """Run ``smarts`` and record mapping plus atom/bond changes on the substrate.

    Extra reactant templates consume leading ``reagents``. Extra product
    templates become Step products. Mapping always describes substrate → the
    first product, so playback can morph one molecule. Curved arrows stay in
    ``pushes`` (skeletal implicit H cannot infer them).
    """
    rxn = _reaction_from_smarts(smarts)
    mapped_reagents = reagents[: rxn.GetNumReactantTemplates() - 1]
    spectators = reagents[rxn.GetNumReactantTemplates() - 1 :]
    outcomes = _run_reaction(
        smarts,
        (substrate.structure_smiles, *(item.structure_smiles for item in mapped_reagents)),
    )
    if not outcomes:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {substrate.key!r}")
    if len(outcomes) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {substrate.key!r} is ambiguous: {tuple(outcomes)}"
        )
    canonicals, (reactant_mols, product_mols) = next(iter(outcomes.items()))
    mapping, atom_changes, bond_changes = _infer_changes(
        reactant_mols[0], product_mols[0]
    )
    labels = _tex_labels(tex, len(product_mols))
    keys = _product_keys(
        key=key,
        product_key=product_key,
        product_keys=product_keys,
        count=len(product_mols),
    )
    origins = (substrate, *mapped_reagents)
    products = tuple(
        Term(
            key=item_key,
            smiles=smiles,
            tex=label,
            phase=(
                phase
                if index == 0 and phase is not None
                else origins[index].phase
                if index < len(origins)
                else substrate.phase
            ),
        )
        for index, (item_key, smiles, label) in enumerate(
            zip(keys, canonicals, labels)
        )
    )
    reactant = substrate if substrate.role else replace(substrate, role="substrate")
    partners = tuple(
        item if item.role else replace(item, role="reagent") for item in mapped_reagents
    )
    return Step(
        key=key,
        reactants=(reactant, *partners, *spectators),
        products=(*products, *coproducts),
        kind="elementary",
        reversible=reversible,
        smarts=smarts,
        mapping=mapping,
        atom_changes=atom_changes,
        bond_changes=bond_changes,
        pushes=pushes,
        conditions=conditions,
    )


__all__ = [
    "Atom",
    "AtomChange",
    "AtomMap",
    "Bond",
    "BondChange",
    "Conditions",
    "ElectronPush",
    "Step",
    "Term",
    "center_and_scale",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "format_terms",
    "formula_to_tex",
    "mol_from_smiles",
    "mol_from_term",
    "transform",
]
